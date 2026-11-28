import hashlib

from heightmap_png import read_heightmap, write_heightmap, write_heightmap_streamed
from terrain_generator import generate_heightmap, tile_rows


def test_tiles_match_full_generation_for_all_terrains():
    terrains = ("plains", "hills", "mountains", "valley", "island", "seabed",
                "coast", "cliffs", "desert", "snow", "volcano", "archipelago")
    for width, height in ((129, 129), (257, 129)):
        for terrain in terrains:
            full = generate_heightmap(width, height, 8, terrain)
            for tile_height in (1, 7, height):
                tiled = [row for block in tile_rows(width, height, 8, terrain, None, tile_height) for row in block]
                assert tiled == full


def test_streamed_png_round_trips(tmp_path):
    data = generate_heightmap(33, 25, 8, "mountains")
    normal = tmp_path / "normal.png"
    streamed = tmp_path / "streamed.png"
    write_heightmap(normal, data)
    write_heightmap_streamed(streamed, 33, 25, (data[start:start + 7] for start in range(0, 25, 7)))
    assert read_heightmap(normal)[0] == read_heightmap(streamed)[0] == data


def test_fixed_generation_hashes_are_unchanged():
    expected = {
        (65, 65, 8, "mountains"): "a72e8c725d30346c6622468ffc0412951858ced6bef7f9622e796fa657b6a0c8",
        (129, 129, 8, "plains"): "0111228c56a284006925294c69100e92c5de59af673ab0220f9f44e9cbaf05af",
        (257, 129, 8, "mountains"): "e6c361b2ff63a900007628df25de704c90076b6e2a468ac527aa56a4da6ca864",
    }
    for args, digest in expected.items():
        data = generate_heightmap(*args)
        actual = hashlib.sha256(b"".join(value.to_bytes(2, "big") for row in data for value in row)).hexdigest()
        assert actual == digest

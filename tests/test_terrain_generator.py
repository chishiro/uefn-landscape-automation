import hashlib
import json
import subprocess
import sys

import pytest

from heightmap_png import read_heightmap
from terrain_generator import generate_heightmap


def test_seed_and_range():
    first = generate_heightmap(20, 18, 4, "hills")
    assert first == generate_heightmap(20, 18, 4, "hills")
    assert first != generate_heightmap(20, 18, 5, "hills")
    assert all(0 <= value <= 65535 for row in first for value in row)


def test_mountains_fixed_samples_preserve_phase12_output():
    terrain = generate_heightmap(65, 65, 8, "mountains")
    assert [terrain[y][x] for y, x in ((0, 0), (0, 64), (32, 32), (64, 64), (17, 41))] == [37805, 42770, 41766, 14025, 32613]


def test_invalid_inputs():
    with pytest.raises(ValueError): generate_heightmap(1, 2, 1, "plains")
    with pytest.raises(ValueError): generate_heightmap(2, 2, 1, "unknown")


def test_mountains_more_relief_than_plains():
    mountain = generate_heightmap(40, 40, 8, "mountains")
    plain = generate_heightmap(40, 40, 8, "plains")
    assert max(max(row) for row in mountain) - min(min(row) for row in mountain) > max(max(row) for row in plain) - min(min(row) for row in plain)


def test_island_has_sea_corners_and_land_centre():
    island = generate_heightmap(41, 41, 8, "island")
    assert all(island[y][x] < 22000 for y, x in ((0, 0), (0, 40), (40, 0), (40, 40)))
    assert island[20][20] > 22000


def test_cli_writes_png_sidecar_and_refuses_overwrite(tmp_path):
    config = tmp_path / "terrain.json"
    output = tmp_path / "terrain.png"
    sidecar = tmp_path / "terrain.sidecar.json"
    config.write_text(json.dumps({"schema_version": 1, "name": "test", "width": 12, "height": 10,
                                  "seed": 3, "terrain": "hills"}))
    command = [sys.executable, "src/landscape_tool.py", "generate-terrain", "--terrain-config", str(config),
               "--output", str(output), "--sidecar-output", str(sidecar)]
    assert subprocess.run(command).returncode == 0
    assert read_heightmap(output)[0]
    assert json.loads(sidecar.read_text())["output_sha256"] == hashlib.sha256(output.read_bytes()).hexdigest()
    assert subprocess.run(command).returncode == 1


def test_phase_2c_terrains_are_reproducible_and_in_range():
    for terrain in ("seabed", "coast", "cliffs", "desert", "snow", "volcano", "archipelago"):
        first = generate_heightmap(20, 18, 8, terrain)
        assert first == generate_heightmap(20, 18, 8, terrain)
        assert len(first) == 18 and all(len(row) == 20 for row in first)
        assert all(0 <= value <= 65535 for row in first for value in row)


def _maximum_local_slope(heightmap):
    return max(
        [abs(heightmap[y][x] - heightmap[y][x + 1]) for y in range(len(heightmap)) for x in range(len(heightmap[0]) - 1)]
        + [abs(heightmap[y][x] - heightmap[y + 1][x]) for y in range(len(heightmap) - 1) for x in range(len(heightmap[0]))]
    )


def test_cliffs_and_mountains_have_steeper_local_slopes_than_plains():
    seed = 8
    plains_slope = _maximum_local_slope(generate_heightmap(40, 40, seed, "plains"))
    # Seed 8 measured maximum local slopes: plains=75, cliffs=3003, mountains=1357.
    assert _maximum_local_slope(generate_heightmap(40, 40, seed, "cliffs")) > plains_slope
    assert _maximum_local_slope(generate_heightmap(40, 40, seed, "mountains")) > plains_slope


def test_volcano_has_cone_and_crater():
    terrain = generate_heightmap(129, 129, 8, "volcano")
    centre = terrain[64][64]
    inner = terrain[64][64 + 21]
    outer = terrain[64][64 + 43]
    # Seed 8 measured volcano samples: centre=45000, radius-1/6=47951, radius-1/3=38472.
    assert centre > outer
    assert centre < inner


def test_coast_rises_toward_land_side():
    terrain = generate_heightmap(129, 129, 8, "coast")
    sea_side = sum(terrain[y][x] for y in range(129) for x in range(65)) / (129 * 65)
    land_side = sum(terrain[y][x] for y in range(129) for x in range(65, 129)) / (129 * 65)
    # Seed 8 measured means: sea side=27883.1, land side=41258.6.
    assert land_side > sea_side


def test_archipelago_has_separated_islands():
    terrain = generate_heightmap(129, 129, 8, "archipelago")
    sea_level = 22000
    seen = set()
    components = 0
    for y in range(129):
        for x in range(129):
            if terrain[y][x] <= sea_level or (x, y) in seen:
                continue
            components += 1
            stack = [(x, y)]
            seen.add((x, y))
            while stack:
                px, py = stack.pop()
                for nx, ny in ((px - 1, py), (px + 1, py), (px, py - 1), (px, py + 1)):
                    if 0 <= nx < 129 and 0 <= ny < 129 and terrain[ny][nx] > sea_level and (nx, ny) not in seen:
                        seen.add((nx, ny))
                        stack.append((nx, ny))
    # Seed 8 measured four connected components above sea_level=22000.
    assert components >= 2


def test_seabed_is_lower_than_plains():
    seed = 8
    seabed = generate_heightmap(129, 129, seed, "seabed")
    plains = generate_heightmap(129, 129, seed, "plains")
    seabed_mean = sum(value for row in seabed for value in row) / (129 * 129)
    plains_mean = sum(value for row in plains for value in row) / (129 * 129)
    # Seed 8 measured means: seabed=17592.1, plains=32802.9.
    assert seabed_mean < plains_mean

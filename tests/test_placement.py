import sys
sys.path.insert(0, "src")

from placement import place_objects
from surface_query import HeightmapGround
from world_model import Frame


def ground():
    frame = Frame((0, 0), 100)
    return HeightmapGround([[32768] * 9 for _ in range(9)], {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, frame)


def test_placement_is_seeded_and_spaced():
    spec = [{"kind": "tree", "count": 4, "footprint_half_extent_cm": [20, 20], "min_spacing_cm": 150, "min_water_margin_cm": 0}]
    a, _ = place_objects(ground(), spec, 5, (0, 0, 800, 800), 0, [])
    b, _ = place_objects(ground(), spec, 5, (0, 0, 800, 800), 0, [])
    c, _ = place_objects(ground(), spec, 6, (0, 0, 800, 800), 0, [])
    assert a == b and [r.position_cm for r in a] != [r.position_cm for r in c]
    for left in a:
        for right in a:
            if left.id != right.id:
                assert ((left.position_cm[0] - right.position_cm[0]) ** 2 + (left.position_cm[1] - right.position_cm[1]) ** 2) ** 0.5 >= 150

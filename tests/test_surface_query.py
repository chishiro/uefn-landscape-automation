import json

import pytest

from landscape_tool import load_config
from surface_query import HeightmapGround, Surface, SurfaceNotFound, SurfaceSet
from world_model import Frame, SurfaceKind


def test_multiple_surfaces_filter_and_outside_coverage():
    frame = Frame((100, 200), 10)
    surfaces = {(0, 0): [
        Surface(SurfaceKind.BRIDGE_DECK, 500, (0, 0, 1), "bridge", True),
        Surface(SurfaceKind.GROUND, 10, (0, 0, 1), None, True),
    ]}
    surface_set = SurfaceSet(surfaces, frame)
    result = surface_set.query_at(100, 200)
    assert [surface.height_cm for surface in result] == [10, 500]
    assert [surface.kind for surface in surface_set.filter(result, [SurfaceKind.BRIDGE_DECK])] == [SurfaceKind.BRIDGE_DECK]
    assert surface_set.filter(result, min_height_cm=100, max_height_cm=600) == [result[1]]
    assert surface_set.query_at(110, 210) == []


def test_nearest_standable_and_not_found():
    surface_set = SurfaceSet({(0, 0): [
        Surface(SurfaceKind.GROUND, 10, (0, 0, 1), None, True),
        Surface(SurfaceKind.BRIDGE_DECK, 500, (0, 0, 1), "bridge", True),
        Surface(SurfaceKind.WATER_SURFACE, 300, (0, 0, 1), "water", False),
    ]}, Frame((0, 0)))
    assert surface_set.nearest_standable(0, 0, reference_height_cm=480).height_cm == 500
    with pytest.raises(SurfaceNotFound):
        surface_set.nearest_standable(0, 0, kinds=[SurfaceKind.WATER_SURFACE])


def test_heightmap_ground_normals_and_formula():
    config = json.loads(open("examples/demo_config.json", encoding="utf-8").read())
    transform = config["landscape"]["transform"]
    frame = Frame(tuple(transform["origin_xy_cm"]), transform["scale_xyz_cm"][0])
    flat = HeightmapGround([[32768] * 3 for _ in range(3)], transform, frame)
    assert flat.query_at(-25100, -25100)[0].normal == (0.0, 0.0, 1.0)
    ramp = HeightmapGround([[32768 + column * 128 for column in range(3)] for _ in range(3)], transform, frame)
    assert ramp.query_at(-25100, -25100)[0].normal[0] < 0
    assert ramp.query_at(-25100, -25100)[0].height_cm == 100.0


def test_heightmap_ground_is_lazy_and_supports_max_row_orientation():
    samples = [[32768, 32768], [32768 + 128, 32768 + 128]]
    ground = HeightmapGround(samples, {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0},
                             Frame((0, 0), 100), "max")
    assert not hasattr(ground, "surface_set")
    assert ground.query_at(0, 0)[0].height_cm == pytest.approx(100)
    assert ground.query_at(0, 0)[0].normal[1] > 0


def test_world_model_version_optional(tmp_path):
    config = json.loads(open("examples/demo_config.json", encoding="utf-8").read())
    absent = tmp_path / "absent.json"
    absent.write_text(json.dumps(config), encoding="utf-8")
    assert "world_model_version" not in load_config(absent)
    versioned = tmp_path / "versioned.json"
    config["world_model_version"] = 1
    versioned.write_text(json.dumps(config), encoding="utf-8")
    assert load_config(versioned)["world_model_version"] == 1
    config["world_model_version"] = 2
    rejected = tmp_path / "rejected.json"
    rejected.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(ValueError, match="world_model_version must be 1"):
        load_config(rejected)

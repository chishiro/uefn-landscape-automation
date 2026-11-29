import json
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from agent_api import get_objects_in_bounds, load_world_cached
from batch_edit import execute_batch, redo_batch, undo_batch
from heightmap_png import read_heightmap, write_heightmap


def _request(*operations, **extra):
    return {"schema_version": 1, **extra, "operations": list(operations)}


def _object(object_id="box", *, z=0, fixed=False, protected=False, x=100, y=100):
    return {"id": object_id, "kind": "building", "position_cm": [x, y, z],
            "rotation_deg": [0, 0, 0], "scale": [1, 1, 1],
            "footprint_half_extent_cm": [0, 0], "height_cm": 50,
            "fixed": fixed, "protected": protected}


def _build(tmp_path, objects=None, features=None, protected=None, size=65):
    write_heightmap(tmp_path / "heightmap.png", [[32768] * size for _ in range(size)])
    (tmp_path / "objects.json").write_text(json.dumps({
        "version": 1, "frame": {"origin_xy_cm": [0, 0], "unit_cm": 100},
        "objects": objects or []}), encoding="utf-8")
    config = {"transform": {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0},
              "sea_level_sample": 0, "protected_regions": protected or []}
    (tmp_path / "sidecar.json").write_text(json.dumps({"config": config}), encoding="utf-8")
    if features is not None:
        (tmp_path / "features.json").write_text(json.dumps({"schema_version": 1, "features": features}), encoding="utf-8")
    return tmp_path


def test_terrain_raise_changes_expected_cells_and_samples(tmp_path):
    root = _build(tmp_path)
    result = execute_batch(root, _request({"op": "terrain_edit", "shape": "raise",
        "centre_xy": [3200, 3200], "radius_cm": 150, "amount_cm": 100}))
    samples, _ = read_heightmap(root / "heightmap.png")
    changed = [(r, c) for r, row in enumerate(samples) for c, value in enumerate(row) if value != 32768]
    assert result["status"] == "committed"
    assert result["changed_cells"] == len(changed) == 9
    assert all(samples[r][c] == 32896 for r, c in changed)


def test_lowering_moves_floating_building_to_ground(tmp_path):
    root = _build(tmp_path, [_object("house", z=0)])
    result = execute_batch(root, _request({"op": "terrain_edit", "shape": "lower",
        "centre_xy": [100, 100], "radius_cm": 100, "amount_cm": 100}))
    obj = json.loads((root / "objects.json").read_text())["objects"][0]
    assert result["repaired_objects"] == ["house"]
    assert obj["position_cm"][2] == -100


def test_terrain_repair_does_not_move_far_preexisting_float(tmp_path):
    root = _build(tmp_path, [_object("house", z=0),
                             {**_object("tree", z=5, x=2100), "kind": "tree"}])
    before = json.loads((root / "objects.json").read_text())["objects"][1]["position_cm"]

    result = execute_batch(root, _request({"op": "terrain_edit", "shape": "lower",
        "centre_xy": [100, 100], "radius_cm": 100, "amount_cm": 100}))

    after = json.loads((root / "objects.json").read_text())["objects"][1]
    assert after["position_cm"] == before
    assert "tree" not in result["repaired_objects"]


def test_terrain_repair_does_not_move_untouched_contact_object(tmp_path):
    root = _build(tmp_path, [_object("house", z=0),
                             {**_object("tree", z=0, x=2100), "kind": "tree"}])
    before = json.loads((root / "objects.json").read_text())["objects"][1]["position_cm"]

    result = execute_batch(root, _request({"op": "terrain_edit", "shape": "lower",
        "centre_xy": [100, 100], "radius_cm": 100, "amount_cm": 100}))

    after = json.loads((root / "objects.json").read_text())["objects"][1]
    assert after["position_cm"] == before
    assert "tree" not in result["repaired_objects"]


def test_fixed_floating_building_rejects_without_write(tmp_path):
    root = _build(tmp_path, [_object("fixed", fixed=True)])
    before = {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}
    result = execute_batch(root, _request({"op": "terrain_edit", "shape": "lower",
        "centre_xy": [100, 100], "radius_cm": 100, "amount_cm": 100}))
    assert result["error"]["code"] == "constraint_violation"
    assert {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()} == before


def test_repair_round_limits_and_dry_run(tmp_path):
    root = _build(tmp_path, [_object("house")])
    before = (root / "heightmap.png").read_bytes()
    result = execute_batch(root, _request({"op": "terrain_edit", "shape": "raise",
        "centre_xy": [100, 100], "radius_cm": 100, "amount_cm": 100,
        "max_repair_rounds": 0}), dry_run=True)
    assert result["status"] == "dry_run" and result["changed_cells"] > 0
    assert (root / "heightmap.png").read_bytes() == before
    assert execute_batch(root, _request({"op": "terrain_edit", "shape": "raise",
        "centre_xy": [100, 100], "radius_cm": 100, "amount_cm": 1},
        max_repair_rounds=21))["error"]["code"] == "invalid_argument"


def test_terrain_undo_redo_restores_png_bytes(tmp_path):
    root = _build(tmp_path)
    original = (root / "heightmap.png").read_bytes()
    execute_batch(root, _request({"op": "terrain_edit", "shape": "raise",
        "centre_xy": [100, 100], "radius_cm": 100, "amount_cm": 100}))
    edited = (root / "heightmap.png").read_bytes()
    assert undo_batch(root)["status"] == "undone" and (root / "heightmap.png").read_bytes() == original
    assert redo_batch(root)["status"] == "redone" and (root / "heightmap.png").read_bytes() == edited


def test_feature_move_resize_regenerates_and_undoes(tmp_path):
    feature = {"id": "lake", "kind": "lake", "center_cm": [100, 100], "radius_cm": 50,
               "amount_samples": 1, "seed": 1, "extra": {}}
    root = _build(tmp_path, features=[feature])
    write_heightmap(root / "base_terrain.png", [[32768] * 65 for _ in range(65)])
    original = (root / "features.json").read_bytes()
    result = execute_batch(root, _request({"op": "feature_move", "id": "lake", "centre_xy": [200, 200]},
        {"op": "feature_resize", "id": "lake", "radius_cm": 75}))
    assert result["terrain_effect"] == "applied"
    assert result["regeneration"] == "local"
    assert (root / "heightmap.png").read_bytes() != (root / "base_terrain.png").read_bytes()
    assert undo_batch(root)["status"] == "undone" and (root / "features.json").read_bytes() == original


def test_cache_and_spatial_grid_see_committed_objects(tmp_path):
    root = _build(tmp_path)
    execute_batch(root, _request({"op": "object_add", **_object("new", x=1200, y=1200)}))
    world = load_world_cached(root)
    assert "new" in [o.id for o in world.objects]
    for _ in range(200):
        x, y = random.uniform(-100, 6400), random.uniform(-100, 6400)
        bounds = [x, y, x + 300, y + 300]
        assert {o["id"] for o in get_objects_in_bounds(world, bounds)["objects"]} == {
            o.id for o in world.objects if o.bounds_xy()[0] <= bounds[2] and o.bounds_xy()[2] >= bounds[0]
            and o.bounds_xy()[1] <= bounds[3] and o.bounds_xy()[3] >= bounds[1]}

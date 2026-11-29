import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from batch_edit import execute_batch, undo_batch, redo_batch
from heightmap_png import read_heightmap, write_heightmap
from uefn_export import export_package


def _build(root, objects=None):
    grid = [[32768] * 65 for _ in range(65)]
    write_heightmap(root / "heightmap.png", grid)
    write_heightmap(root / "base_terrain.png", grid)
    (root / "sidecar.json").write_text(json.dumps({"config": {"transform": {"origin_xy_cm": [-3200, -3200], "unit_cm": 100, "scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, "sea_level_sample": 32768, "protected_regions": []}}))
    (root / "objects.json").write_text(json.dumps({"version": 1, "frame": {"origin_xy_cm": [-3200, -3200], "unit_cm": 100}, "objects": objects or []}))


def _building(object_id="house", z=0, fixed=False, x=0, y=0):
    return {"id": object_id, "kind": "building", "position_cm": [x, y, z], "rotation_deg": [0, 0, 0], "scale": [1, 1, 1], "footprint_half_extent_cm": [0, 0], "height_cm": 50, "fixed": fixed}


def _mountain():
    return {"id": "peak", "kind": "mountain", "center_cm": [0, 0], "radius_cm": 300, "amount_samples": 100, "seed": 0, "extra": {}}


def _request(*operations):
    return {"schema_version": 1, "operations": list(operations)}


def test_mountain_repositions_building_and_reports_repositioned(tmp_path):
    _build(tmp_path, [_building()])
    result = execute_batch(tmp_path, _request({"op": "feature_add", "feature": _mountain()}))
    assert result["status"] == "committed"
    assert "house" in result["repositioned_objects"]
    assert "house" in result["repaired_objects"]


def test_fixed_building_rejects_without_writing(tmp_path):
    _build(tmp_path, [_building(fixed=True)])
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    result = execute_batch(tmp_path, _request({"op": "feature_add", "feature": _mountain()}))
    assert result["error"]["code"] in {"constraint_violation", "unresolved_constraint"}
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()} == before


def test_undo_redo_regenerated_heightmap_exact(tmp_path):
    _build(tmp_path)
    before = (tmp_path / "heightmap.png").read_bytes()
    execute_batch(tmp_path, _request({"op": "feature_add", "feature": _mountain()}))
    after = (tmp_path / "heightmap.png").read_bytes()
    assert undo_batch(tmp_path)["status"] == "undone"
    assert (tmp_path / "heightmap.png").read_bytes() == before
    assert redo_batch(tmp_path)["status"] == "redone"
    assert (tmp_path / "heightmap.png").read_bytes() == after


def test_dry_run_reports_regeneration_and_reposition_without_writing(tmp_path):
    _build(tmp_path, [_building()])
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    result = execute_batch(tmp_path, _request({"op": "feature_add", "feature": _mountain()}), dry_run=True)
    assert result["regenerated_cells"] > 0 and "house" in result["repositioned_objects"]
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()} == before


def test_export_refuses_stale_terrain_without_creating_package(tmp_path):
    _build(tmp_path)
    (tmp_path / "terrain_state.json").write_text(json.dumps({"features_revision": 1, "generated_features_revision": 0}))
    package = tmp_path / "package"
    try:
        export_package(tmp_path, package)
    except ValueError as exc:
        assert str(exc) == "stale_terrain"
    else:
        raise AssertionError("stale export was accepted")
    assert not package.exists()

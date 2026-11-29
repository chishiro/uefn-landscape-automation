import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from batch_edit import execute_batch


def _request(*operations, **extra):
    return {"schema_version": 1, **extra, "operations": list(operations)}


def _add(object_id="box", z=0, **extra):
    return {"op": "object_add", "kind": "building", "id": object_id,
            "position_cm": [100, 100, z], "rotation_deg": [0, 0, 0],
            "scale": [1, 1, 1], "footprint_half_extent_cm": [0, 0],
            "height_cm": 50, **extra}


def _build(tmp_path, objects=None, protected=None, features=None):
    from heightmap_png import write_heightmap
    root = tmp_path
    write_heightmap(root / "heightmap.png", [[32768] * 3 for _ in range(3)])
    write_heightmap(root / "base_terrain.png", [[32768] * 3 for _ in range(3)])
    data = {"version": 1, "frame": {"origin_xy_cm": [0, 0], "unit_cm": 100}, "objects": objects or []}
    (root / "objects.json").write_text(json.dumps(data), encoding="utf-8")
    config = {"transform": {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, "sea_level_sample": 0,
              "protected_regions": protected or []}
    (root / "sidecar.json").write_text(json.dumps({"config": config}), encoding="utf-8")
    if features is not None:
        (root / "features.json").write_text(json.dumps({"schema_version": 1, "features": features}), encoding="utf-8")
    return root


def _snap(root):
    return {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}


def test_two_object_operations_commit_and_increment_revision(tmp_path):
    root = _build(tmp_path)
    result = execute_batch(root, _request(_add(), {"op": "object_move", "id": "box", "position_cm": [200, 100, 0]}))
    assert result["status"] == "committed" and result["revision"] == 1
    assert json.loads((root / "objects.json").read_text())["objects"][0]["position_cm"] == [200.0, 100.0, 0.0]


def test_invalid_second_operation_rolls_back_without_write(tmp_path):
    root = _build(tmp_path); before = _snap(root)
    result = execute_batch(root, _request(_add(), {"op": "object_move", "id": "missing", "position_cm": [0, 0, 0]}))
    assert result["error"]["code"] == "unknown_id" and result["error"]["operation_index"] == 1
    assert result["rollback"] == "not_needed" and _snap(root) == before


def test_ground_penetration_is_rejected(tmp_path):
    root = _build(tmp_path); before = _snap(root)
    result = execute_batch(root, _request(_add(z=-100)))
    assert result["error"]["code"] == "constraint_violation" and _snap(root) == before


def test_expected_revision_and_dry_run(tmp_path):
    root = _build(tmp_path); before = _snap(root)
    assert execute_batch(root, _request(_add(), expected_revision=2))["error"]["code"] == "revision_conflict"
    result = execute_batch(root, _request(_add("dry")), dry_run=True)
    assert result["status"] == "dry_run" and result["affected_objects"] == ["dry"] and _snap(root) == before


def test_fixed_and_protected_rejected(tmp_path):
    fixed = {"id": "fixed", "kind": "building", "position_cm": [100, 100, 100], "rotation_deg": [0, 0, 0], "scale": [1, 1, 1], "fixed": True, "height_cm": 50}
    root = _build(tmp_path, [fixed])
    assert execute_batch(root, _request({"op": "object_move", "id": "fixed", "position_cm": [200, 100, 100]}))["error"]["code"] == "fixed_object"
    root = _build(tmp_path, protected=[[80, 50, 120, 150]])
    assert execute_batch(root, _request(_add()))["error"]["code"] == "protected_region"


def test_invalid_json_unknown_op_and_duplicate_id(tmp_path):
    root = _build(tmp_path)
    assert execute_batch(root, "{")["error"]["code"] == "invalid_json"
    assert execute_batch(root, _request({"op": "nope"}))["error"]["code"] == "unknown_operation"
    assert execute_batch(root, _request(_add(), _add()))["error"]["code"] == "duplicate_id"


def test_features_and_compact_summary(tmp_path):
    feature = {"id": "f1", "kind": "lake", "center_cm": [1, 1], "radius_cm": 1, "amount_samples": 20000, "seed": 1, "extra": {}}
    existing = {"id": "existing", "kind": "building", "position_cm": [1, 1, 0], "rotation_deg": [0, 0, 0], "scale": [1, 1, 1], "footprint_half_extent_cm": [0, 0], "height_cm": 50}
    root = _build(tmp_path, objects=[existing], features=[feature])
    result = execute_batch(root, _request({"op": "feature_set_params", "id": "f1", "params": {"amount": 2}}, {"op": "feature_remove", "id": "f1"}, {"op": "feature_add", "feature": {**feature, "id": "f2"}}, {"op": "object_move", "id": "existing", "position_cm": [1, 1, -100]}))
    # Stage 2 repositioning is required for this regenerated-terrain case.
    assert result["status"] == "rejected" and result["error"]["code"] == "constraint_violation"
    assert len(json.dumps(result)) < 1024


def test_write_failure_restores_files(tmp_path, monkeypatch):
    root = _build(tmp_path); before = _snap(root)
    import batch_edit
    original = batch_edit.os.replace; calls = {"n": 0}
    def fail_second(*args):
        calls["n"] += 1
        if calls["n"] == 2: raise OSError("injected")
        return original(*args)
    monkeypatch.setattr(batch_edit.os, "replace", fail_second)
    result = execute_batch(root, _request(_add()))
    assert result["status"] == "rolled_back" and _snap(root) == before
    assert not list(root.glob(".batch-edit-*"))

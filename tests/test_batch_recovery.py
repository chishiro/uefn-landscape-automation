import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from batch_edit import execute_batch
from heightmap_png import write_heightmap
from test_batch_edit_core import _add, _build, _request


def _object(object_id, z=0):
    return {"id": object_id, "kind": "building", "position_cm": [100, 100, z],
            "rotation_deg": [0, 0, 0], "scale": [1, 1, 1],
            "footprint_half_extent_cm": [0, 0], "height_cm": 50}


def test_stale_journal_restores_before_bytes_and_reports_recovered(tmp_path):
    root = _build(tmp_path)
    before = (root / "objects.json").read_bytes()
    (root / "objects.json").write_bytes(b"corrupt")
    (root / ".batch-edit-journal").write_text(json.dumps({"files": {
        "objects.json": {"before": base64.b64encode(before).decode(), "after_tmp": ".batch-edit-objects.tmp"}
    }}))
    result = execute_batch(root, _request(_add("a")), dry_run=True)
    assert (root / "objects.json").read_bytes() == before
    assert not (root / ".batch-edit-journal").exists()
    assert result["recovered"] is True


def test_second_batch_recovers_after_replace_failure(tmp_path, monkeypatch):
    root = _build(tmp_path)
    import batch_edit
    original = batch_edit.os.replace
    calls = {"n": 0}

    def fail_second(source, target):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("injected")
        return original(source, target)

    monkeypatch.setattr(batch_edit.os, "replace", fail_second)
    result = execute_batch(root, _request(_add("a")))
    assert result["status"] == "rolled_back"
    monkeypatch.setattr(batch_edit.os, "replace", original)
    result = execute_batch(root, _request(_add("b")), dry_run=True)
    assert result["recovered"] is True
    assert not list(root.glob(".batch-edit-*.tmp"))


def test_neighbour_changed_rejects_without_writing(tmp_path, monkeypatch):
    root = _build(tmp_path, [_object("near", z=0)])
    before = {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}
    import batch_edit
    from world_model import ObjectRecord
    original = batch_edit.repair_after_terrain

    def move_neighbour(*args, **kwargs):
        records, repaired, unresolved = original(*args, **kwargs)
        records[0] = ObjectRecord(records[0].id, records[0].kind, (999, 999, 1), records[0].rotation_deg, records[0].scale, footprint_half_extent_cm=records[0].footprint_half_extent_cm, height_cm=records[0].height_cm)
        return records, repaired, unresolved

    monkeypatch.setattr(batch_edit, "repair_after_terrain", move_neighbour)
    result = execute_batch(root, _request({"op": "terrain_edit", "shape": "raise", "centre_xy": [100, 100], "radius_cm": 10, "amount_cm": 1}))
    assert result["error"]["code"] == "neighbour_changed"
    assert "near" in result["error"].get("unresolved_constraints", []) or "near" in result.get("unresolved_constraints", [])
    assert {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()} == before

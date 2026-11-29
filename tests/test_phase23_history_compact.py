import base64
import json
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from batch_edit import execute_batch, undo_batch, redo_batch
from test_batch_edit_core import _add, _build, _request


def test_history_compresses_changed_file(tmp_path):
    root = _build(tmp_path)
    assert execute_batch(root, _request(_add("a"))) ["status"] == "committed"
    history = json.loads((root / "history.json").read_text())
    entry = history["entries"][0]
    old_size = sum(len(base64.b64encode(zlib.decompress(base64.b64decode(v["after"]["data"]))).decode()) + (len(base64.b64encode(zlib.decompress(base64.b64decode(v["before"]["data"]))).decode()) if v["before"].get("exists") else 0) for v in entry["files"].values())
    assert sum(len(item["data"]) for v in entry["files"].values() for item in v.values()) < old_size
    assert all(item["after"].get("encoding") == "zlib+base64" for item in entry["files"].values())


def test_compressed_undo_redo_restores_objects_exactly(tmp_path):
    root = _build(tmp_path)
    original = (root / "objects.json").read_bytes()
    execute_batch(root, _request(_add("a")))
    changed = (root / "objects.json").read_bytes()
    assert undo_batch(root)["status"] == "undone"
    assert (root / "objects.json").read_bytes() == original
    assert redo_batch(root)["status"] == "redone"
    assert (root / "objects.json").read_bytes() == changed


def test_created_features_file_is_deleted_on_undo_and_recreated_on_redo(tmp_path):
    root = _build(tmp_path)
    feature = {"id": "f", "kind": "lake", "center_cm": [100, 100], "radius_cm": 1, "amount_samples": 20000, "seed": 1, "extra": {}}
    assert execute_batch(root, _request({"op": "feature_add", "feature": feature}))["status"] == "committed"
    created = (root / "features.json").read_bytes()
    assert undo_batch(root)["status"] == "undone" and not (root / "features.json").exists()
    assert redo_batch(root)["status"] == "redone" and (root / "features.json").read_bytes() == created


def test_existing_empty_file_is_restored_as_empty(tmp_path):
    root = _build(tmp_path)
    (root / "features.json").write_bytes(b"")
    before = (root / "features.json").read_bytes()
    feature = {"id": "f", "kind": "lake", "center_cm": [100, 100], "radius_cm": 1, "amount_samples": 20000, "seed": 1, "extra": {}}
    assert execute_batch(root, _request({"op": "feature_add", "feature": feature}))["status"] == "committed"
    assert undo_batch(root)["status"] == "undone" and (root / "features.json").read_bytes() == before


def test_old_plain_base64_history_remains_readable(tmp_path):
    root = _build(tmp_path)
    before = (root / "objects.json").read_bytes()
    after = json.dumps({"version": 1, "frame": {"origin_xy_cm": [0, 0], "unit_cm": 100}, "objects": []}, indent=2).encode()
    (root / "objects.json").write_bytes(after)
    entry = {"revision_before": 0, "revision_after": 1, "files": {"objects.json": {"before": base64.b64encode(before).decode(), "after": base64.b64encode(after).decode()}}}
    (root / "history.json").write_text(json.dumps({"schema_version": 1, "entries": [entry], "cursor": 1}))
    (root / "revision.json").write_text(json.dumps({"revision": 1}))
    assert undo_batch(root)["status"] == "undone" and (root / "objects.json").read_bytes() == before


def test_journal_is_not_recorded_in_history(tmp_path):
    root = _build(tmp_path)
    execute_batch(root, _request(_add("a")))
    history = json.loads((root / "history.json").read_text())
    assert ".batch-edit-journal" not in history["entries"][0]["files"]

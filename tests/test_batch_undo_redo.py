import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from batch_edit import execute_batch, undo_batch, redo_batch
from test_batch_edit_core import _add, _build, _request


def test_undo_redo_restores_exact_bytes_and_revisions(tmp_path):
    root = _build(tmp_path)
    original = (root / "objects.json").read_bytes()
    a = execute_batch(root, _request(_add("a"), request_id="a"))
    after_a = (root / "objects.json").read_bytes()
    b = execute_batch(root, _request({"op": "object_move", "id": "a", "position_cm": [200, 100, 0]}, request_id="b"))
    after_b = (root / "objects.json").read_bytes()
    assert a["status"] == b["status"] == "committed" and json.loads((root / "revision.json").read_text())["revision"] == 2
    assert undo_batch(root)["status"] == "undone" and (root / "objects.json").read_bytes() == after_a
    assert json.loads((root / "revision.json").read_text())["revision"] == 1
    assert undo_batch(root)["status"] == "undone" and (root / "objects.json").read_bytes() == original
    assert json.loads((root / "revision.json").read_text())["revision"] == 0
    assert redo_batch(root)["status"] == "redone"
    assert redo_batch(root)["status"] == "redone" and (root / "objects.json").read_bytes() == after_b
    assert json.loads((root / "revision.json").read_text())["revision"] == 2


def test_new_commit_truncates_redo_history(tmp_path):
    root = _build(tmp_path)
    execute_batch(root, _request(_add("a"), request_id="a"))
    execute_batch(root, _request({"op": "object_move", "id": "a", "position_cm": [200, 100, 0]}, request_id="b"))
    undo_batch(root)
    assert execute_batch(root, _request({"op": "object_move", "id": "a", "position_cm": [150, 100, 0]}, request_id="c"))["status"] == "committed"
    assert redo_batch(root)["status"] == "nothing_to_redo"
    assert len(json.loads((root / "history.json").read_text())["entries"]) == 2


def test_empty_undo_and_rejected_batch_do_not_change_history_or_files(tmp_path):
    root = _build(tmp_path)
    before = {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}
    assert undo_batch(root)["status"] == "nothing_to_undo"
    assert {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()} == before
    result = execute_batch(root, _request(_add("bad", z=-100)))
    assert result["status"] == "rejected" and not (root / "history.json").exists()


def test_request_id_duplicate_and_reapply_after_undo(tmp_path):
    root = _build(tmp_path)
    request = _request(_add("a"), request_id="r1")
    assert execute_batch(root, request)["status"] == "committed"
    objects = (root / "objects.json").read_bytes()
    assert execute_batch(root, request)["status"] == "duplicate_ignored"
    assert (root / "objects.json").read_bytes() == objects
    assert len(json.loads((root / "history.json").read_text())["entries"]) == 1
    assert undo_batch(root)["status"] == "undone"
    assert execute_batch(root, request)["status"] == "committed"


def test_history_persists_across_python_processes(tmp_path):
    root = _build(tmp_path)
    execute_batch(root, _request(_add("a"), request_id="r1"))
    after = (root / "objects.json").read_bytes()
    code = "import sys; sys.path.insert(0, sys.argv[2]); from batch_edit import undo_batch; print(undo_batch(sys.argv[1])['status'])"
    result = subprocess.run([sys.executable, "-c", code, str(root), str(Path(__file__).parents[1] / "src")], capture_output=True, text=True)
    assert result.returncode == 0 and result.stdout.strip() == "undone" and (root / "objects.json").read_bytes() != after

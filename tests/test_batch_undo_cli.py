import json
import subprocess
import sys

from test_batch_edit_core import _add, _build, _request


def test_batch_edit_undo_redo_cli_exit_codes(tmp_path):
    root = _build(tmp_path)
    request = tmp_path / "request.json"
    request.write_text(json.dumps(_request(_add("a"))), encoding="utf-8")
    base = [sys.executable, "src/landscape_tool.py"]
    assert subprocess.run(base + ["batch-edit", "--build-dir", str(root), "--request", str(request)], capture_output=True, text=True).returncode == 0
    undo = subprocess.run(base + ["batch-edit-undo", "--build-dir", str(root)], capture_output=True, text=True)
    assert undo.returncode == 0 and json.loads(undo.stdout)["status"] == "undone"
    redo = subprocess.run(base + ["batch-edit-redo", "--build-dir", str(root)], capture_output=True, text=True)
    assert redo.returncode == 0 and json.loads(redo.stdout)["status"] == "redone"
    again = subprocess.run(base + ["batch-edit-undo", "--build-dir", str(root)], capture_output=True, text=True)
    assert again.returncode == 0
    empty = subprocess.run(base + ["batch-edit-undo", "--build-dir", str(root)], capture_output=True, text=True)
    assert empty.returncode == 1 and json.loads(empty.stdout)["status"] == "nothing_to_undo"

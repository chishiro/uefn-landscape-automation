import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from test_batch_edit_core import _add, _build, _request


def test_batch_edit_cli_commit_and_dry_run(tmp_path):
    root = _build(tmp_path)
    request = tmp_path / "request.json"
    request.write_text(json.dumps(_request(_add("cli"))), encoding="utf-8")
    command = [sys.executable, "src/landscape_tool.py", "batch-edit", "--build-dir", str(root), "--request", str(request)]
    committed = subprocess.run(command, capture_output=True, text=True)
    assert committed.returncode == 0 and json.loads(committed.stdout)["status"] == "committed"
    request.write_text(json.dumps(_request({"op": "object_move", "id": "cli", "position_cm": [100, 100, 0]})), encoding="utf-8")
    before = {p.name: p.read_bytes() for p in root.iterdir() if p.is_file() and p.name != "request.json"}
    dry = subprocess.run(command + ["--dry-run"], capture_output=True, text=True)
    assert dry.returncode == 0 and json.loads(dry.stdout)["status"] == "dry_run"
    assert {p.name: p.read_bytes() for p in root.iterdir() if p.is_file() and p.name != "request.json"} == before


def test_batch_edit_cli_failure_returns_one(tmp_path):
    root = _build(tmp_path)
    request = tmp_path / "request.json"
    request.write_text(json.dumps(_request({"op": "object_move", "id": "missing", "position_cm": [0, 0, 0]})), encoding="utf-8")
    result = subprocess.run([sys.executable, "src/landscape_tool.py", "batch-edit", "--build-dir", str(root), "--request", str(request)], capture_output=True, text=True)
    assert result.returncode == 1 and json.loads(result.stdout)["status"] == "rejected"

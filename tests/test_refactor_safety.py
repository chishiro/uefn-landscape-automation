import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from agent_ops import run_operation
from batch_edit import execute_batch
from test_batch_edit_core import _add, _build, _request


@pytest.mark.parametrize("operation", ["undo", "redo"])
def test_agent_history_writes_require_current_revision(tmp_path, operation):
    root = _build(tmp_path)
    execute_batch(root, _request(_add("a"), request_id="a"))
    before = {path.name: path.read_bytes() for path in root.iterdir() if path.is_file()}
    with pytest.raises(ValueError, match="revision does not match current revision"):
        run_operation(operation, {"build_dir": root, "revision": 0}, dry_run=False)
    assert json.loads((root / "revision.json").read_text())["revision"] == 1
    assert {path.name: path.read_bytes() for path in root.iterdir() if path.is_file()} == before

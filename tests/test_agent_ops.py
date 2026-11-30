import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

import agent_ops
from batch_edit import execute_batch
from heightmap_png import write_heightmap


def _build(tmp_path):
    write_heightmap(tmp_path / "heightmap.png", [[32768] * 3 for _ in range(3)])
    (tmp_path / "objects.json").write_text(json.dumps({"version": 1, "frame": {"origin_xy_cm": [0, 0], "unit_cm": 100}, "objects": []}))
    (tmp_path / "sidecar.json").write_text(json.dumps({"config": {"transform": {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, "sea_level_sample": 0, "protected_regions": []}}))
    return tmp_path


def test_operation_table_is_callable():
    assert all(callable(operation) for operation in agent_ops.AGENT_OPERATIONS.values())


def test_unknown_and_missing_revision_rejected(tmp_path):
    with pytest.raises(ValueError):
        agent_ops.run_operation("missing", {})
    with pytest.raises(ValueError):
        agent_ops.run_operation("apply_batch", {"build_dir": tmp_path, "request": {}})


def test_dry_run_writes_nothing_and_results_are_compact(tmp_path):
    root = _build(tmp_path)
    before = {path.name: path.read_bytes() for path in root.iterdir()}
    request = {"schema_version": 1, "operations": []}
    result = agent_ops.run_operation("apply_batch", {"build_dir": root, "request": request, "revision": 0}, dry_run=True)
    after = {path.name: path.read_bytes() for path in root.iterdir()}
    assert result["status"] == "dry_run"
    assert before == after

    def assert_lists(value):
        if isinstance(value, dict):
            for item in value.values():
                assert_lists(item)
        elif isinstance(value, list):
            assert len(value) <= 100
            for item in value:
                assert_lists(item)

    for name in agent_ops.AGENT_OPERATIONS:
        if name in {"plan_edit", "apply_batch"}:
            payload = {"build_dir": root, "request": request, "revision": 0}
        else:
            payload = {"build_dir": root, "revision": 0} if name in {"undo", "redo"} else {"build_dir": root}
        result = agent_ops.run_operation(name, payload, dry_run=True)
        assert_lists(result)

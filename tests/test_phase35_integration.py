import json
import subprocess
import sys
from pathlib import Path

import agent_ops


ROOT = Path(__file__).parents[1]


def _bounded(value):
    encoded = json.dumps(value, separators=(",", ":")).encode()
    assert len(encoded) < 20_000
    if isinstance(value, dict):
        for item in value.values():
            _bounded(item)
    elif isinstance(value, list):
        assert len(value) <= 50
        for item in value:
            _bounded(item)


def _cli(tmp_path, action, request):
    path = tmp_path / f"{action}.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    args = [sys.executable, "src/landscape_tool.py"]
    if action in {"audit", "suitability", "seam", "seed-search"}:
        args += ["authoring", "--action", action, "--request", str(path)]
    elif action == "health":
        args += ["health", "--config", str(path)]
    else:
        args += [action, "--request", str(path)]
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True)


def test_phase35_all_stages_cli_and_agent_are_compact(tmp_path):
    requests = {
        "audit": {"diff": {"add": {"a": {"owner": "GENERATED"}}}},
        "suitability": {"height_cm": [[0, 0], [0, 0]], "slope_deg": [[0, 0], [0, 0]], "water_mask": [[False, False], [False, False]], "road_mask_or_none": None, "cell_x_cm": 100, "cell_y_cm": 100, "window_cells": 1, "max_slope_deg": 1, "max_relief_cm": 1, "top_n": 1},
        "seam": {"tile_a_edge": [1, 2], "tile_b_edge": [1, 2], "offset_xy_cm": [0, 0], "tolerance_cm": 0},
        "seed-search": {"seeds": [1, 2], "max_evaluations": 1, "max_seconds": 10, "top_n": 1, "generator": {"width": 2, "height": 2, "terrain": "plains"}},
        "health": {"assets": {}, "terrain_state": {}, "placements": [], "budget": {}},
        "replace-asset": {"placements": [], "old_asset_id": "old", "new_asset_id": "new", "catalog": {"new": {}}, "revision": 1, "expected_revision": 1},
        "incremental-pcg": {"changed_region": {"min_x_cm": 0, "min_y_cm": 0, "max_x_cm": 10, "max_y_cm": 10}, "dependency_regions": [], "placements": [], "revision": 1, "expected_revision": 1},
    }
    operations = {"audit": "phase35_audit", "suitability": "phase35_suitability", "seam": "phase35_seam", "seed-search": "phase35_seed_search", "health": "phase35_health", "replace-asset": "phase35_replace_asset", "incremental-pcg": "phase35_incremental_pcg"}
    for stage, request in requests.items():
        result = _cli(tmp_path, stage, request)
        assert result.returncode == 0, result.stderr + result.stdout
        cli_value = json.loads(result.stdout)
        _bounded(cli_value)
        agent_value = agent_ops.run_operation(operations[stage], {"request": request, "revision": request.get("revision", 0)}, dry_run=True)
        _bounded(agent_value)
        if stage in {"audit", "suitability", "seam", "seed-search", "health"}:
            if stage == "seed-search":
                cli_value.pop("elapsed_seconds", None)
                agent_value.pop("elapsed_seconds", None)
            assert agent_value == cli_value


def test_phase35_apply_operations_require_matching_revision():
    for operation in ("phase35_replace_asset", "phase35_incremental_pcg"):
        try:
            agent_ops.run_operation(operation, {"request": {}, "revision": 1, "expected_revision": 2}, dry_run=False)
        except ValueError as error:
            assert str(error) == "phase35 apply is CLI-only; run the CLI with --apply"
        else:
            raise AssertionError("phase35 apply was accepted by agent_ops")


def test_phase35_operations_are_dry_run_by_default():
    requests = {
        "phase35_replace_asset": {"placements": [], "old_asset_id": "old", "new_asset_id": "new", "catalog": {}, "revision": 1, "expected_revision": 1},
        "phase35_incremental_pcg": {"changed_region": None, "dependency_regions": [], "placements": [], "revision": 1, "expected_revision": 1},
    }
    for operation, request in requests.items():
        result = agent_ops.run_operation(operation, {"request": request, "revision": 1}, dry_run=True)
        assert result["dry_run"] is True


def test_phase35_apply_is_cli_only_and_dry_run_writes_no_file(tmp_path):
    requests = {
        "phase35_replace_asset": {"placements": [], "old_asset_id": "old", "new_asset_id": "new", "catalog": {}, "revision": 1, "expected_revision": 1},
        "phase35_incremental_pcg": {"changed_region": None, "dependency_regions": [], "placements": [], "revision": 1, "expected_revision": 1},
    }
    for operation, request in requests.items():
        payload = {"request": request, "revision": 1}
        before = set(tmp_path.iterdir())
        try:
            agent_ops.run_operation(operation, payload, dry_run=False)
        except ValueError as error:
            assert str(error) == "phase35 apply is CLI-only; run the CLI with --apply"
        else:
            raise AssertionError("phase35 apply was accepted by agent_ops")
        result = agent_ops.run_operation(operation, payload, dry_run=True)
        assert result["dry_run"] is True
        assert set(tmp_path.iterdir()) == before

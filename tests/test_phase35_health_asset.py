import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from asset_replacement import plan_replacement
from landscape_tool import main
from world_health import world_health_check


def _health_request(**overrides):
    request = {
        "assets": {"tree": {"asset_id": "tree"}},
        "terrain_state": {},
        "placements": [{"asset_id": "tree", "stable_id": "p1", "x_cm": 0, "y_cm": 0}],
        "budget": {"objects": [], "max_objects_per_chunk": 10, "max_memory_bytes_estimate": 1000},
    }
    request.update(overrides)
    return request


def _assert_compact_bounded(value):
    encoded = json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode()
    assert len(encoded) < 20000
    if isinstance(value, dict):
        for item in value.values():
            _assert_compact_bounded(item)
    elif isinstance(value, list):
        assert len(value) <= 50
        for item in value:
            _assert_compact_bounded(item)


def test_health_reports_missing_asset_reference_as_fail():
    result = world_health_check({}, {"assets": {}}, [{"asset_id": "missing", "x_cm": 0, "y_cm": 0}], {})
    assert result["status"] == "fail" and result["sections"]["references"]["status"] == "fail"


def test_health_reports_derived_stale_as_fail():
    result = world_health_check({"derived_stale": ["objects"]}, {"assets": {}}, [], {})
    assert result["status"] == "fail" and result["sections"]["derived_data"]["status"] == "fail"


def test_health_reports_budget_over_limit_as_fail():
    budget = {"objects": [{"x_cm": 0, "y_cm": 0, "bytes_per_instance": 20}],
              "max_memory_bytes_estimate": 10}
    result = world_health_check({}, {"assets": {}}, [], budget)
    assert result["status"] == "fail" and result["sections"]["performance_budget"]["status"] == "fail"


def test_plan_replacement_keeps_grounding_and_ownership():
    placements = [{"stable_id": "p1", "asset_id": "old", "x_cm": 3, "y_cm": 4,
                   "managed_by": "pcg", "ownership": "pcg_generated"}]
    catalog = {"new": {"pivot_cm": [1, 2, 3], "dimensions_cm": [4, 5, 6], "collision": "query"}}
    result = plan_replacement(placements, "old", "new", catalog, lambda x, y: x + y, 2, 2)
    change = result["changes"][0]
    assert change["z_cm"] == 7 and change["ownership"] == "pcg_generated"


def test_user_manual_placement_is_conflict_and_unchanged():
    placement = {"stable_id": "manual", "asset_id": "old", "x_cm": 0, "y_cm": 0}
    result = plan_replacement([placement], "old", "new", {"new": {}}, lambda x, y: 9, 0, 0)
    assert result["conflicts"] and not result["changes"] and placement == {"stable_id": "manual", "asset_id": "old", "x_cm": 0, "y_cm": 0}


def test_revision_mismatch_raises_value_error():
    with pytest.raises(ValueError, match="revision"):
        plan_replacement([], "old", "new", {"new": {}}, lambda x, y: 0, 1, 0)


def test_cli_health_and_replace_asset_contracts(tmp_path, capsys):
    health = tmp_path / "health.json"
    health.write_text(json.dumps(_health_request()), encoding="utf-8")
    assert main(["health", "--config", str(health), "--output-dir", str(tmp_path / "out")]) == 0
    health_output = json.loads(capsys.readouterr().out)
    _assert_compact_bounded(health_output)

    replacement = tmp_path / "replacement.json"
    replacement.write_text(json.dumps({"placements": [], "old_asset_id": "old", "new_asset_id": "new",
                                       "catalog": {"new": {}}, "revision": 1, "expected_revision": 1}), encoding="utf-8")
    assert main(["replace-asset", "--request", str(replacement)]) == 0
    _assert_compact_bounded(json.loads(capsys.readouterr().out))

    replacement.write_text(json.dumps({"placements": [], "old_asset_id": "old", "new_asset_id": "new",
                                       "catalog": {"new": {}}, "revision": 1, "expected_revision": 0}), encoding="utf-8")
    assert main(["replace-asset", "--request", str(replacement)]) != 0
    error = json.loads(capsys.readouterr().out)
    assert "revision" in error["error"]

"""Reproductions from review of main(7).zip. Expected to fail before fixes.
Copy to tests/ and run with the repository's usual pytest command.
"""
import copy

import pytest

from infra_plan import apply_diff
from mcp_sim import apply_sync, plan_sync
from world_audit import audit_diff
from incremental_pcg import plan_incremental_regeneration
from pcg_bridge import BridgeRegion


def test_remove_cannot_disguise_manual_owner():
    state = {"manual": {"owner": "USER_MANUAL"}}
    before = copy.deepcopy(state)
    with pytest.raises(ValueError):
        apply_diff(state, {"remove": {"manual": {"owner": "TOOL_MANAGED"}}}, False)
    assert state == before


def test_failed_transaction_leaves_every_record_unchanged():
    state = {"x": {"owner": "TOOL_MANAGED"}, "y": {"owner": "TOOL_MANAGED"}}
    before = copy.deepcopy(state)
    # Accept the supported managed_by representation or reject before mutation.
    try:
        apply_diff(state, {"remove": {"x": state["x"]},
                           "update": {"y": {"managed_by": "landscape_tool", "value": 2}}}, False)
    except ValueError:
        assert state == before
    else:
        assert "x" not in state and state["y"]["value"] == 2


def test_mcp_unknown_remote_owner_cannot_be_updated():
    try:
        result = plan_sync([{"stable_id": "a", "owner": "TOOL_MANAGED", "v": 2}],
                           [{"stable_id": "a", "owner": "bogus", "v": 1}])
    except ValueError:
        return
    assert result["conflicts"] and not result["update"]


def test_mcp_apply_rejects_manual_delete():
    with pytest.raises(ValueError):
        apply_sync({"remove": [{"stable_id": "a", "owner": "USER_MANUAL"}]}, False)


def test_audit_conflicts_cannot_pass():
    assert audit_diff({"conflicts": {"a": {"reason": "manual"}}})["verdict"] == "fail"


def test_audit_missing_current_revision_cannot_pass_when_expected_given():
    result = audit_diff({"add": {"a": {"owner": "PCG_GENERATED", "x_cm": 1, "y_cm": 1}}},
                        expected_revision=1)
    assert result["verdict"] == "fail"


def test_incremental_pcg_rejects_unknown_explicit_owner():
    try:
        result = plan_incremental_regeneration(BridgeRegion(0, 0, 100, 100),
                    [{"stable_id": "a", "x_cm": 1, "y_cm": 1, "owner": "bogus", "managed_by": "pcg"}], [], 1, 1)
    except ValueError:
        return
    assert result["conflict_count"] == 1 and result["regenerated_count"] == 0

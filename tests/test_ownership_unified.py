import pytest

from infra_plan import apply_diff
from mcp_sim import plan_sync


@pytest.mark.parametrize("record, allowed", [
    ({"managed_by": "landscape_tool"}, True),
    ({"owner": "TOOL_MANAGED", "managed_by": "user"}, False),
    ({"managed_by": "user"}, False),
    ({"managed_by": "landscape_tool", "fixed": True}, False),
    ({"managed_by": "landscape_tool", "protected": True}, False),
])
def test_routes_share_ownership_decision(record, allowed):
    diff = {"add": {"x": record}, "update": {}, "remove": {}}
    infra = True
    try:
        apply_diff({}, diff)
    except ValueError:
        infra = False
    mcp = True
    try:
        plan_sync([], [{"stable_id": "x", **record}])
    except ValueError:
        mcp = False
    assert infra == allowed and mcp == allowed


def test_contradictory_owner_is_protected_on_every_route():
    record = {"owner": "TOOL_MANAGED", "managed_by": "user"}
    with pytest.raises(ValueError):
        apply_diff({}, {"add": {"x": record}, "update": {}, "remove": {}})
    with pytest.raises(ValueError):
        plan_sync([], [{"stable_id": "x", **record}])

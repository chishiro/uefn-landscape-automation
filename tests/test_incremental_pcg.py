import pytest

from incremental_pcg import plan_incremental_regeneration
from pcg_bridge import BridgeRegion


def region(x1, y1, x2, y2):
    return BridgeRegion(x1, y1, x2, y2)


def placements():
    return [
        {"stable_id": "outside", "x_cm": 100, "y_cm": 100, "managed_by": "pcg"},
        {"stable_id": "inside", "x_cm": 5, "y_cm": 5, "managed_by": "pcg"},
        {"stable_id": "dependency", "x_cm": 55, "y_cm": 55, "managed_by": "pcg"},
        {"stable_id": "manual", "x_cm": 6, "y_cm": 6, "managed_by": "user"},
    ]


def test_incremental_selection_and_stable_ids():
    result = plan_incremental_regeneration(region(0, 0, 10, 10), placements(), [region(50, 50, 60, 60)], 3, 3)
    assert result["retained_count"] == 1
    assert result["regenerated_count"] == 2
    assert [x["stable_id"] for x in result["regenerate"]] == ["dependency", "inside"]
    assert result["conflicts"] == [{"stable_id": "manual", "reason": "manual_or_protected_ownership"}]


def test_revision_and_empty_region():
    with pytest.raises(ValueError):
        plan_incremental_regeneration(None, placements(), [], 2, 1)
    result = plan_incremental_regeneration(None, placements(), [], 1, 1)
    assert result["regenerated_count"] == 0
    assert result["conflicted_count"] == 0
    assert result["retained_count"] == 4


def test_output_is_deterministic_and_bounded():
    items = [{"stable_id": f"{i:02d}", "x_cm": 1, "y_cm": 1, "managed_by": "pcg"} for i in range(25)]
    a = plan_incremental_regeneration(region(0, 0, 2, 2), items, [], 0, 0)
    b = plan_incremental_regeneration(region(0, 0, 2, 2), list(reversed(items)), [], 0, 0)
    assert a == b
    assert len(a["regenerate"]) == 20

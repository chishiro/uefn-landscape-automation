from foundations import foundation_plan
from world_model import ObjectRecord


def building():
    return ObjectRecord("b", "building", (0, 0, 0), (0, 0, 0), (1, 1, 1), footprint_half_extent_cm=(100, 100))


def test_flat_ground_needs_no_foundation():
    assert foundation_plan(building(), lambda x, y: 10, 50, 10).kind == "none"


def test_steep_ground_gets_foundation_and_walls():
    plan = foundation_plan(building(), lambda x, y: y * 0.4, 50, 10)
    assert plan.kind == "foundation"
    assert plan.top_height_cm == 40
    assert any(height > 0 for _, _, height in plan.walls)

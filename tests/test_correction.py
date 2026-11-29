from correction import correct_object, correct_world, flatten_footprint, snap_to_ground
from constraints import Tolerance
from surface_query import HeightmapGround
from world_model import Frame, ObjectRecord


TRANSFORM = {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}


def ground(value=32768, size=5):
    return HeightmapGround([[value] * size for _ in range(size)], TRANSFORM, Frame((0, 0)))


def obj(object_id="a", kind="building", z=0, **kwargs):
    return ObjectRecord(object_id, kind, (200, 200, z), (0, 0, 0), (1, 1, 1),
                        footprint_half_extent_cm=kwargs.pop("extent", (50, 50)), **kwargs)


def test_building_float_is_moved_to_ground():
    result = snap_to_ground(obj(z=100), ground(), Tolerance())
    assert result.action == "moved"
    assert result.after_violations == ()
    assert abs(result.record.position_cm[2]) <= 1


def test_penetration_moves_and_fixed_is_unresolved():
    moved = snap_to_ground(obj(z=-50), ground(), Tolerance())
    assert moved.action == "moved" and moved.after_violations == ()
    fixed = snap_to_ground(obj(z=-50, fixed=True), ground(), Tolerance())
    assert fixed.action == "unresolved" and fixed.record == obj(z=-50, fixed=True)
    assert "fixed" in fixed.detail


def test_steep_tree_is_unresolved_not_moved():
    ramp = HeightmapGround([[32768 + column * 1000 for column in range(5)] for _ in range(5)], TRANSFORM, Frame((0, 0)))
    result = correct_object(obj(kind="tree", extent=(50, 50)), ramp, Tolerance(max_slope_deg=10), 0, [], False)
    assert result.action == "unresolved"
    assert any(v.kind == "slope" for v in result.after_violations)


def test_flatten_copies_and_does_not_raise_tree_samples():
    samples = [[32768, 33000, 32768], [32768, 33000, 32768], [32768, 32768, 32768]]
    original = [row[:] for row in samples]
    result = flatten_footprint(samples, (100, 100), (100, 100), (50, 50), 100, 0, TRANSFORM, kind="tree")
    assert result[0][0] == original[0][0]
    assert result[1][1] <= original[1][1]
    assert samples == original


def test_correct_world_passes_clean_and_lists_fixed_failure():
    clean = correct_world([obj(z=0)], [[32768] * 5 for _ in range(5)], TRANSFORM, Frame((0, 0)), -1000, {}, [])
    assert clean["passed"] is True
    bad = correct_world([obj("fixed", z=-50, fixed=True)], [[32768] * 5 for _ in range(5)], TRANSFORM, Frame((0, 0)), 0, {}, [])
    assert bad["passed"] is False and bad["unresolved"] == ["fixed"]

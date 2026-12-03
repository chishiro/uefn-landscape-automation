import pytest

from constraints import (Tolerance, check_collisions, check_object_on_ground,
                         check_object_on_registry, check_protected, validate_terrain_min_z_cm, validate_world)
from surface_registry import RegisteredSurface, SurfaceRegistry
from surface_query import HeightmapGround
from world_model import Bounds, Frame, ObjectRecord, SurfaceKind


TRANSFORM = {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}


def ground(value=32768, size=5):
    return HeightmapGround([[value] * size for _ in range(size)], TRANSFORM, Frame((0, 0)))


def obj(object_id="a", kind="building", z=100, x=200, y=200, **kwargs):
    return ObjectRecord(object_id, kind, (x, y, z), kwargs.pop("rotation_deg", (0, 0, 0)), kwargs.pop("scale", (1, 1, 1)),
                        footprint_half_extent_cm=kwargs.pop("extent", (50, 50)), **kwargs)


def test_flat_ground_zero_penetration_passes():
    assert check_object_on_ground(obj(z=0), ground(), Tolerance(), 0) == []


def test_penetration_limit_can_be_raised():
    violations = check_object_on_ground(obj(z=-50), ground(), Tolerance(), 0)
    assert next(v for v in violations if v.kind == "penetration").measured == pytest.approx(50)
    assert not check_object_on_ground(obj(z=-50), ground(), Tolerance(max_penetration_cm=60), 0)


def test_float_violation():
    assert any(v.kind == "float" for v in check_object_on_ground(obj(z=100), ground(), Tolerance(), 0))


def test_slope_violation_and_flat_pass():
    ramp = HeightmapGround([[32768 + column * 1000 for column in range(5)] for _ in range(5)], TRANSFORM, Frame((0, 0)))
    assert any(v.kind == "slope" for v in check_object_on_ground(obj(z=0), ramp, Tolerance(), 0))
    assert not any(v.kind == "slope" for v in check_object_on_ground(obj(z=0), ground(), Tolerance(), 0))


def test_collisions():
    assert any(v.kind == "collision" and v.measured > 0 for v in check_collisions([obj(), obj("b", x=250)]))
    assert check_collisions([obj(), obj("b", x=400)]) == []


def test_collision_bounds_include_rotation_scale_and_pivot():
    first = obj(extent=(40, 100), rotation_deg=(0, 0, 45), scale=(2, 1, 1))
    second = obj("b", x=150, extent=(20, 20))
    assert any(v.kind == "collision" for v in check_collisions([first, second]))
    shifted = obj(extent=(20, 20), pivot_offset_cm=(100, 0, 0))
    assert shifted.bounds_xy()[0] == pytest.approx(280)


def test_protected_intrusion():
    region = Bounds((150, 150, -1), (250, 250, 1))
    assert check_protected(obj(), [region])[0].kind == "protected_intrusion"
    assert check_protected(obj(protected=True), [region]) == []


def test_submersion_policy():
    underwater = ground(32000)
    assert any(v.kind == "submersion" for v in check_object_on_ground(obj(kind="rock", z=-100), underwater, Tolerance(), 0))
    assert not any(v.kind == "submersion" for v in check_object_on_ground(obj(kind="bridge", z=-100), underwater, Tolerance(allow_submersion=True, allow_float=True), 0))


def test_validate_world_summary():
    report = validate_world([obj(z=200)], ground(), 0, [])
    assert report["total_objects_checked"] == 1 and report["passed"] is False
    clean = validate_world([obj(z=0)], ground(), -1000, [])
    assert clean["passed"] is True


def test_registry_check_uses_ground_kind_nearest_to_base_not_surface_zero():
    def surfaces(kind, height, name):
        return type("Source", (), {"name": name, "surfaces_at":
            lambda self, x, y: [RegisteredSurface(kind, height, (0, 0, 1), None, True, name)]})()

    registry = SurfaceRegistry([
        surfaces(SurfaceKind.BRIDGE_DECK, 200, "bridges"),
        surfaces(SurfaceKind.GROUND, 0, "heightmap_ground"),
    ])
    ground_object = obj("grounded", z=0)
    deck_object = obj("decked", z=200)
    assert check_object_on_registry(ground_object, registry, Tolerance(), 0, 100) == []
    assert check_object_on_registry(deck_object, registry, Tolerance(), 0, 100) == []


def test_registry_check_does_not_use_building_roof_as_ground():
    def surfaces(kind, height, name):
        return type("Source", (), {"name": name, "surfaces_at":
            lambda self, x, y: [RegisteredSurface(kind, height, (0, 0, 1), None, True, name)]})()

    registry = SurfaceRegistry([
        surfaces(SurfaceKind.BUILDING_ROOF, 300, "objects"),
        surfaces(SurfaceKind.GROUND, 0, "heightmap_ground"),
    ])
    assert check_object_on_registry(obj("below-roof", z=0), registry, Tolerance(), 0, 100) == []


def _single_surface_registry(kind, height):
    source = type("Source", (), {"name": "test", "surfaces_at":
        lambda self, x, y: [RegisteredSurface(kind, height, (0, 0, 1), None, True, "test")]})()
    return SurfaceRegistry([source])


def test_terrain_min_z_unset_keeps_existing_registry_result():
    registry = _single_surface_registry(SurfaceKind.GROUND, -100)
    assert check_object_on_registry(obj("grounded", z=-100), registry, Tolerance(), -1000, 100) == []


def test_ground_surface_below_terrain_min_z_is_ignored():
    registry = _single_surface_registry(SurfaceKind.GROUND, -100)
    assert any(v.kind == "float" for v in check_object_on_registry(
        obj("grounded", z=-100), registry, Tolerance(), -1000, 100, terrain_min_z_cm=0))


def test_ground_surface_at_or_above_terrain_min_z_is_used():
    registry = _single_surface_registry(SurfaceKind.GROUND, 0)
    assert check_object_on_registry(obj("grounded", z=0), registry, Tolerance(), 0, 100,
                                    terrain_min_z_cm=0) == []


@pytest.mark.parametrize("value", ["0", float("nan"), float("inf"), float("-inf"), True])
def test_invalid_terrain_min_z_raises_value_error(value):
    with pytest.raises(ValueError, match="terrain_min_z_cm.*finite number"):
        validate_terrain_min_z_cm(value)

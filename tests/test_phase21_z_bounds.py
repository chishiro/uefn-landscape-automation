import json
import math

import agent_api
from constraints import check_collisions
from placement import place_objects
from surface_query import HeightmapGround
from world_model import Frame, ObjectRecord, WorldRecord


def test_scaled_height_is_used_for_collision_z_bounds():
    building_a = ObjectRecord(
        "building-a", "building", (0, 0, 0), (0, 0, 0), (1, 1, 2),
        footprint_half_extent_cm=(10, 10), height_cm=100,
    )
    building_b = ObjectRecord(
        "building-b", "building", (0, 0, 150), (0, 0, 0), (1, 1, 1),
        footprint_half_extent_cm=(10, 10), height_cm=100,
    )

    violations = check_collisions([building_a, building_b])

    assert {violation.object_id for violation in violations} == {"building-a", "building-b"}


def test_placement_preserves_requested_height_cm():
    ground = HeightmapGround(
        [[32768] * 3 for _ in range(3)],
        {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0},
        Frame((0, 0)),
    )
    records, _ = place_objects(
        ground,
        [{"kind": "building", "count": 1, "height_cm": 500}],
        seed=1,
        bounds_xy=(0, 0, 200, 200),
        sea_level_cm=-100,
        protected_regions=[],
    )

    assert len(records) == 1
    assert records[0].height_cm == 500


def test_row_zero_world_y_max_reverses_bilinear_direction_and_normal_is_upward():
    ground = HeightmapGround(
        [[32768, 32768], [32868, 32868]],
        {"scale_xyz_cm": [100, 100, 128], "location_z_cm": 0},
        Frame((0, 0), 100),
        row_zero_world_y="max",
    )

    center = ground.query_at(50, 50)[0]
    corner = ground.query_at(0, 0)[0]

    assert center.height_cm == 50
    assert corner.height_cm == 100
    assert all(math.isfinite(value) for value in corner.normal)
    assert corner.normal[2] > 0


def test_row_zero_world_y_min_keeps_existing_bilinear_direction():
    ground = HeightmapGround(
        [[32768, 32768], [32868, 32868]],
        {"scale_xyz_cm": [100, 100, 128], "location_z_cm": 0},
        Frame((0, 0), 100),
        row_zero_world_y="min",
    )

    assert ground.query_at(50, 50)[0].height_cm == 50


def test_get_bounds_serializes_non_finite_values_as_null():
    world = WorldRecord(Frame((0, 0)), [])
    world._samples = [[32768]]

    result = agent_api.get_bounds(world)
    encoded = json.dumps(result)
    parsed = json.loads(encoded, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))

    assert parsed["heightmap_bounds"]["min"][2] is None
    assert parsed["heightmap_bounds"]["max"][2] is None
    assert parsed["object_bounds"] is None


def test_get_bounds_keeps_finite_object_values_unchanged():
    world = WorldRecord(
        Frame((0, 0)),
        [ObjectRecord("building-1", "building", (50, 60, 70), (0, 0, 0), (1, 1, 1),
                       footprint_half_extent_cm=(10, 20), height_cm=30)],
    )
    world._samples = [[32768]]

    result = agent_api.get_bounds(world)

    assert result["object_bounds"] == {"min": [40.0, 40.0, None], "max": [60.0, 80.0, None]}

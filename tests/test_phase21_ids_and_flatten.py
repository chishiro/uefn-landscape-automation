from constraints import Tolerance
from correction import correct_object, correct_world, flatten_footprint
from placement import place_objects
from surface_query import HeightmapGround
from world_model import Frame, ObjectRecord, WorldRecord


TRANSFORM = {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}


def test_placement_ids_are_unique_across_specs_of_the_same_kind():
    ground = HeightmapGround([[32768] * 9 for _ in range(9)], TRANSFORM, Frame((0, 0)))
    records, _ = place_objects(
        ground,
        [
            {"kind": "building", "count": 1},
            {"kind": "building", "count": 1},
            {"kind": "tree", "count": 2},
        ],
        seed=7,
        bounds_xy=(0, 0, 800, 800),
        sea_level_cm=-100,
        protected_regions=[],
    )

    assert len(records) == 4
    assert len({record.id for record in records}) == 4
    WorldRecord(Frame((0, 0)), records)


def _ramp_ground():
    return HeightmapGround(
        [[32768 + column * 1000 for column in range(5)] for _ in range(5)],
        TRANSFORM,
        Frame((0, 0)),
    )


def test_correct_object_auto_flatten_writes_heightmap_ground_samples():
    ground = _ramp_ground()
    result = correct_object(
        ObjectRecord("building-1", "building", (200, 200, 0), (0, 0, 0), (1, 1, 1),
                     footprint_half_extent_cm=(100, 100)),
        ground, Tolerance(max_slope_deg=10), 0, [], True,
    )

    assert result.action == "flattened"
    assert ground.query_at(200, 200)[0].normal == (0.0, 0.0, 1.0)


def test_auto_flatten_revalidates_objects_outside_flattened_area():
    records = [
        ObjectRecord("building-1", "building", (200, 200, 0), (0, 0, 0), (1, 1, 1),
                     footprint_half_extent_cm=(100, 100)),
        ObjectRecord("building-2", "building", (0, 0, 100), (0, 0, 0), (1, 1, 1),
                     footprint_half_extent_cm=(0, 0)),
    ]

    result = correct_world(records, _ramp_ground()._samples, TRANSFORM, Frame((0, 0)),
                            0, {record.id: Tolerance(max_slope_deg=10) for record in records},
                            [], allow_flatten=True)

    assert "building-2" in result["after"]["violations"]


def test_flatten_footprint_uses_position_and_radius_in_frame_units():
    samples = [[100] * 5 for _ in range(5)]
    result = flatten_footprint(samples, (0, 0), (200, 200), (100, 100), 100, 0, TRANSFORM,
                               kind="building", allow_flatten=True)

    changed = {(row, column) for row in range(5) for column in range(5)
               if result[row][column] != samples[row][column]}
    assert changed == {(1, 1), (1, 2), (1, 3), (2, 1), (2, 2), (2, 3),
                       (3, 1), (3, 2), (3, 3)}

import math
from dataclasses import replace

import pytest

from constraints import (Tolerance, check_object_on_registry, footprint_samples,
                         validate_world)
from surface_registry import build_surface_registry
from surface_query import Surface
from world_model import Frame, SurfaceKind
from world_model import ObjectRecord, footprint_world_geometry


class MeasuredTerrain:
    """Small read-only stub from the measured TraceWorld samples."""

    def query_at(self, x, y):
        measured = {
            (-750, 4000): -76,
            (-1000, 3510): -36,
            (-750, 3510): -36,
            (-1700, 3490): -36,
        }
        key = (round(x), round(y))
        # The measured -36 terrain is outside the sand's lower edge; the
        # remainder of the synthetic stub is the explicitly stated -76
        # assumption.
        height = measured.get(key, -36 if -2304 <= x <= -768 and y < 3524 else -76)
        return [Surface(SurfaceKind.GROUND, height, (0, 0, 1), None, True)]


def _records():
    sand = ObjectRecord("sand", "building", (-2304, 4292, -448), (0, 0, -90),
                        (3, 3, 93), (768, 0, 0), (256, 256), height_cm=4)
    ground18 = ObjectRecord("ground18", "tree", (-1539, 4229, -112), (0, 0, 19),
                            (1, 1, 1), (66, 8, 0), (586, 591), height_cm=0,
                            contact_bottom_offset_cm=36)
    return sand, ground18


def _inside_rotated_rectangle(record, x, y):
    geometry = footprint_world_geometry(record.position_cm, record.rotation_deg,
                                        record.scale, record.pivot_offset_cm,
                                        record.footprint_half_extent_cm)
    cx, cy = geometry["center_cm"][:2]
    angle = math.radians(-record.rotation_deg[2])
    local_x = (x - cx) * math.cos(angle) - (y - cy) * math.sin(angle)
    local_y = (x - cx) * math.sin(angle) + (y - cy) * math.cos(angle)
    hx, hy = (record.footprint_half_extent_cm[i] * record.scale[i] for i in range(2))
    return abs(local_x) <= hx and abs(local_y) <= hy


def test_measured_terrain_values_and_ground18_contact_are_reported():
    sand, ground18 = _records()
    terrain = MeasuredTerrain()
    assert [terrain.query_at(*point)[0].height_cm for point in
            [(-750, 4000), (-1000, 3510), (-750, 3510), (-1700, 3490)]] == [-76, -36, -36, -36]

    samples = footprint_samples(ground18, 100)
    inside_sand = [point for point in samples if _inside_rotated_rectangle(sand, *point)]
    assert inside_sand
    contact_base = ground18.position_cm[2] + ground18.contact_bottom_offset_cm
    inside_heights = [terrain.query_at(*point)[0].height_cm for point in inside_sand]
    contact_ratio = sum(abs(height - contact_base) <= 50 for height in inside_heights) / len(inside_heights)
    assert contact_ratio == pytest.approx(1.0)

    outside_points = [(-1000, 3510), (-750, 3510), (-1700, 3490)]
    # Positive 40 cm is the measured terrain/base separation at z=-36; in
    # the constraint convention this is penetration because the terrain is
    # above the measured tree base.
    max_float = max(terrain.query_at(*point)[0].height_cm - contact_base for point in outside_points)
    # The measured 40 cm penetration is within the 48 cm unclassified default.
    assert max_float == pytest.approx(40)
    assert Tolerance().max_penetration_cm == pytest.approx(48)
    registry = build_surface_registry(
        terrain, Frame((-3000, 3000), unit_cm=100), objects=[sand, ground18]
    )
    # The terrain source name is heightmap_ground; it is a registry source name,
    # not an asset name.
    report = validate_world([sand, ground18], terrain, 0, [], registry=registry,
                            submersion_exceptions=[{"object_id": ground18.id}])
    # The sand violations are known and out of scope for this test; sand is a floor,
    # and its pivot-based contact is not meaningful yet.
    assert not report["violations"][ground18.id]

    without_exception = validate_world([sand, ground18], terrain, 0, [], registry=registry)
    assert any(v["kind"] == "submersion" for v in without_exception["violations"][ground18.id])

    contact_checks = []
    for x, y in inside_sand:
        point_record = replace(ground18, position_cm=(x, y, ground18.position_cm[2]),
                               footprint_half_extent_cm=(0, 0))
        contact_checks.append(
            check_object_on_registry(point_record, registry, Tolerance(), -100, step_cm=100)
        )
    contact_ratio = sum(not violations for violations in contact_checks) / len(contact_checks)
    assert contact_ratio >= 0.8

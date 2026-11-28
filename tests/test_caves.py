import pytest

from caves import Capsule, Cave, cave_surfaces, contains, merge_surfaces, vertical_extent_at
from surface_query import Surface, SurfaceSet
from world_model import Frame, SurfaceKind


def tunnel():
    return Cave("cave_1", (Capsule((0, 0, 0), (300, 0, 0), 100),))


def test_contains_inside_outside_and_end_caps():
    cave = tunnel()
    assert contains(cave, 150, 90, 0)
    assert contains(cave, -50, 0, 0)
    assert not contains(cave, 150, 101, 0)


def test_horizontal_tunnel_extent():
    intervals = vertical_extent_at(tunnel(), 150, 0)
    assert len(intervals) == 1
    floor, ceiling = intervals[0]
    assert floor < ceiling
    assert abs((ceiling - floor) - 200) <= 50


def test_outside_has_no_interval():
    assert vertical_extent_at(tunnel(), 150, 500) == []


def test_cave_surfaces():
    surfaces = cave_surfaces([tunnel()], Frame((0, 0)), [(1, 0)])[(1, 0)]
    floor = next(surface for surface in surfaces if surface.kind is SurfaceKind.CAVE_FLOOR)
    ceiling = next(surface for surface in surfaces if surface.kind is SurfaceKind.CAVE_CEILING)
    assert floor.standable and not ceiling.standable
    assert floor.object_id == ceiling.object_id == "cave_1"


def test_merge_keeps_ground():
    ground = {(1, 0): [Surface(SurfaceKind.GROUND, 300, (0, 0, 1), None, True)]}
    caves = cave_surfaces([tunnel()], Frame((0, 0)), [(1, 0)])
    merged = merge_surfaces(ground, caves)
    assert any(surface.kind is SurfaceKind.GROUND for surface in merged[(1, 0)])


def test_invalid_radius_and_empty_cave():
    with pytest.raises(ValueError):
        Capsule((0, 0, 0), (1, 0, 0), 0)
    with pytest.raises(ValueError):
        Capsule((0, 0, 0), (1, 0, 0), -1)
    with pytest.raises(ValueError):
        Cave("empty", ())


def test_surface_set_query_and_filter_merged_sorted():
    ground = {(1, 0): [Surface(SurfaceKind.GROUND, 300, (0, 0, 1), None, True)]}
    merged = merge_surfaces(ground, cave_surfaces([tunnel()], Frame((0, 0)), [(1, 0)]))
    surface_set = SurfaceSet(merged, Frame((0, 0)))
    queried = surface_set.query_at(100, 0)
    assert [surface.height_cm for surface in queried] == sorted(surface.height_cm for surface in queried)
    assert {surface.kind for surface in surface_set.filter(queried)} >= {SurfaceKind.GROUND, SurfaceKind.CAVE_FLOOR}

import caves as caves_module

from caves import Capsule, Cave, cave_surfaces
from world_model import Frame


def full_cave_surfaces(caves, frame, xy_grid):
    """Reference implementation copied from the pre-Phase-23 full scan."""
    result = {}
    for u, v in xy_grid:
        x, y = frame.local_to_world(u, v)
        surfaces = []
        for cave in caves:
            for floor, ceiling in caves_module.vertical_extent_at(cave, x, y):
                surfaces.extend((caves_module.Surface(caves_module.SurfaceKind.CAVE_FLOOR, floor, (0, 0, 1), cave.id, True),
                                 caves_module.Surface(caves_module.SurfaceKind.CAVE_CEILING, ceiling, (0, 0, -1), cave.id, False)))
        if surfaces:
            result[(int(u), int(v))] = surfaces
    return result


def three_caves():
    return [
        Cave("cave_a", (Capsule((300, 300, -200), (700, 300, -200), 120),)),
        Cave("cave_b", (Capsule((12000, 9000, -300), (12400, 9000, -300), 140),)),
        Cave("cave_c", (Capsule((21000, 18000, -100), (21400, 18400, -100), 100),)),
    ]


def test_each_cave_local_surfaces_equal_full_reference():
    frame = Frame((0, 0), 100)
    grid = [(u, v) for v in range(257) for u in range(257)]
    assert cave_surfaces(three_caves(), frame, grid) == full_cave_surfaces(three_caves(), frame, grid)


def test_local_counter_is_below_quarter_of_full_grid():
    frame = Frame((0, 0), 100)
    stats = {"evaluated_cells": 0}
    cave_surfaces(three_caves(), frame, ((u, v) for v in range(257) for u in range(257)), stats=stats)
    assert stats["evaluated_cells"] < 0.25 * 257 * 257


def test_overlapping_caves_match_full_reference():
    caves = [
        Cave("left", (Capsule((400, 400, -200), (900, 400, -200), 250),)),
        Cave("right", (Capsule((700, 400, -250), (1200, 400, -250), 250),)),
    ]
    frame = Frame((0, 0), 100)
    grid = [(u, v) for v in range(30) for u in range(30)]
    assert cave_surfaces(caves, frame, grid) == full_cave_surfaces(caves, frame, grid)


def test_cave_outside_grid_contributes_nothing():
    frame = Frame((0, 0), 100)
    stats = {"evaluated_cells": 0}
    assert cave_surfaces([Cave("far", (Capsule((100000, 100000, 0), (101000, 100000, 0), 50),))],
                         frame, [(u, v) for v in range(257) for u in range(257)], stats=stats) == {}
    assert stats["evaluated_cells"] == 0

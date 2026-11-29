import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from caves import Capsule, Cave, cave_surfaces
from surface_query import Surface
from world_model import Frame, SurfaceKind
import caves as caves_module


SIZE = 1025
FRAME = Frame((0, 0), 100)
GRID = [(u, v) for v in range(SIZE) for u in range(SIZE)]


def full_cave_surfaces(caves, frame, xy_grid):
    result = {}
    for u, v in xy_grid:
        x, y = frame.local_to_world(u, v)
        surfaces = []
        for cave in caves:
            for floor, ceiling in caves_module.vertical_extent_at(cave, x, y):
                surfaces.extend((Surface(SurfaceKind.CAVE_FLOOR, floor, (0, 0, 1), cave.id, True),
                                 Surface(SurfaceKind.CAVE_CEILING, ceiling, (0, 0, -1), cave.id, False)))
        if surfaces:
            result[(u, v)] = surfaces
    return result


def make_caves(count):
    return [Cave(f"bench_{index}", (Capsule((100 + index * 2400, 100 + (index % 4) * 1800, -200),
                                             (400 + index * 2400, 100 + (index % 4) * 1800, -200), 1),))
            for index in range(count)]


def measure(function, caves):
    times = []
    value = None
    count = None
    for _ in range(5):
        started = time.perf_counter()
        if function is cave_surfaces:
            stats = {"evaluated_cells": 0}
            value = function(caves, FRAME, GRID, stats=stats)
            count = stats["evaluated_cells"]
        else:
            value = function(caves, FRAME, GRID)
            count = SIZE * SIZE * len(caves)
        times.append(time.perf_counter() - started)
    return statistics.median(times), min(times), count, value


for count in (1, 5, 20):
    caves = make_caves(count)
    old_median, old_best, old_cells, old_value = measure(full_cave_surfaces, caves)
    new_median, new_best, new_cells, new_value = measure(cave_surfaces, caves)
    print(f"caves={count}")
    print(f"old_full_median_seconds={old_median}")
    print(f"old_full_best_seconds={old_best}")
    print(f"old_full_evaluated_cells={old_cells}")
    print(f"bounded_median_seconds={new_median}")
    print(f"bounded_best_seconds={new_best}")
    print(f"bounded_evaluated_cells={new_cells}")
    print(f"surface_lists_equal={old_value == new_value}")

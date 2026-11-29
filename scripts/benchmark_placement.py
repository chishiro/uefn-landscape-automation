"""Measure linear versus grid-backed placement spacing."""
import platform
import statistics
import sys
import time
from types import SimpleNamespace

sys.path.insert(0, "src")

import placement
from world_model import Frame


class LinearGrid:
    def __init__(self, cell_cm):
        self.cell_cm = cell_cm
        self.records = []

    def add(self, record):
        self.records.append(record)

    def spacing_reject(self, x, y, spacing):
        return placement._linear_spacing_reject(self.records, x, y, spacing)


def measure(count, grid_path):
    ground = SimpleNamespace(frame=Frame((0, 0), 1),
                             query_at=lambda x, y: (SimpleNamespace(height_cm=0, normal=(0, 0, 1)),))
    spec = [{"kind": "tree", "count": count, "min_spacing_cm": 1}]
    original = placement._PlacementGrid
    if not grid_path:
        placement._PlacementGrid = LinearGrid
    try:
        started = time.perf_counter()
        records, _ = placement.place_objects(ground, spec, 2301, (0, 0, 4096, 4096), 0, [])
        elapsed = time.perf_counter() - started
    finally:
        placement._PlacementGrid = original
    return elapsed, len(records)


def main():
    print("machine: " + platform.platform())
    print("python: " + platform.python_version())
    print("seed: 2301; area: 4096 x 4096; repeats: 5; min_spacing_cm: 1")
    for count in (500, 2000, 5000):
        linear = [measure(count, False) for _ in range(5)]
        grid = [measure(count, True) for _ in range(5)]
        assert {n for _, n in linear} == {n for _, n in grid}
        print(f"requested={count} accepted={grid[0][1]}")
        print("linear_median_seconds=" + repr(statistics.median(t for t, _ in linear)))
        print("linear_best_seconds=" + repr(min(t for t, _ in linear)))
        print("grid_median_seconds=" + repr(statistics.median(t for t, _ in grid)))
        print("grid_best_seconds=" + repr(min(t for t, _ in grid)))


if __name__ == "__main__":
    main()

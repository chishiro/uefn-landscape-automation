import random
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from spatial_grid import ObjectGrid
from world_model import ObjectRecord


def _records(count, seed):
    rng = random.Random(seed)
    return [ObjectRecord(f"o{i}", "ground", (rng.uniform(-2048, 2048), rng.uniform(-2048, 2048), 0),
                         (0, 0, rng.uniform(0, 360)), (1, 1, 1), footprint_half_extent_cm=(rng.uniform(0, 600), rng.uniform(0, 600)))
            for i in range(count)]


def test_grid_matches_linear_queries_and_nearest():
    rng = random.Random(20)
    for count in (50, 500, 3000):
        records = _records(count, count)
        grid = ObjectGrid(records)
        for _ in range(200):
            x, y = (rng.uniform(-2500, 2500) for _ in range(2))
            bounds = (x, y, x + rng.uniform(0, 900), y + rng.uniform(0, 900))
            expected = [o for o in records if _intersects(o.bounds_xy(), bounds)]
            assert grid.query_bounds(*bounds) == expected
            point = (rng.uniform(-2500, 2500), rng.uniform(-2500, 2500))
            expected_nearest = min(records, key=lambda o: ((o.position_cm[0]-point[0])**2 + (o.position_cm[1]-point[1])**2)**0.5)
            assert grid.nearest(*point) == expected_nearest
    assert ObjectGrid([]).query_bounds(0, 0, 1, 1) == []


def _intersects(a, b):
    return a[0] <= b[2] and a[2] >= b[0] and a[1] <= b[3] and a[3] >= b[1]

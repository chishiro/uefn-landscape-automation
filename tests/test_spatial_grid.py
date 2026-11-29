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


def test_indexed_nearest_matches_linear_for_random_points_and_kinds():
    rng = random.Random(20261129)
    for count in (50, 500, 3000):
        records = _records(count, count)
        grid = ObjectGrid(records)
        for kind in (None, "ground", "missing"):
            for _ in range(300):
                point = (rng.uniform(-5000, 5000), rng.uniform(-5000, 5000))
                candidates = (record for record in records
                              if kind is None or record.kind == kind)
                expected = min(candidates,
                               key=lambda record: ((record.position_cm[0] - point[0]) ** 2 +
                                                   (record.position_cm[1] - point[1]) ** 2) ** 0.5,
                               default=None)
                actual = grid.nearest(*point, kind=kind)
                assert actual is expected


def test_nearest_tie_returns_earlier_record():
    records = [ObjectRecord("first", "ground", (-100, 0, 0), (0, 0, 0), (1, 1, 1)),
               ObjectRecord("second", "ground", (100, 0, 0), (0, 0, 0), (1, 1, 1))]
    assert ObjectGrid(records).nearest(0, 0) is records[0]


def _intersects(a, b):
    return a[0] <= b[2] and a[2] >= b[0] and a[1] <= b[3] and a[3] >= b[1]

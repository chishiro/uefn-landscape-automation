import math
import sys
from types import SimpleNamespace

sys.path.insert(0, "src")

import placement
from surface_query import HeightmapGround
from world_model import Frame


def old_linear(points, spacing):
    accepted = []
    for point in points:
        if not any(math.hypot(point[0] - old[0], point[1] - old[1]) < spacing for old in accepted):
            accepted.append(point)
    return accepted


def grid(points, spacing):
    cells = {}
    accepted = []
    for point in points:
        cell = (math.floor(point[0] / spacing), math.floor(point[1] / spacing))
        close = any(math.hypot(point[0] - old[0], point[1] - old[1]) < spacing
                    for gx in range(cell[0] - 1, cell[0] + 2)
                    for gy in range(cell[1] - 1, cell[1] + 2)
                    for old in cells.get((gx, gy), ()))
        if not close:
            accepted.append(point)
            cells.setdefault(cell, []).append(point)
    return accepted


def points(seed, count=2000):
    state = seed
    result = []
    for _ in range(count):
        state = (state * 1103515245 + 12345) & 0x7fffffff
        x = state % 4096
        state = (state * 1103515245 + 12345) & 0x7fffffff
        result.append((x, state % 4096))
    return result


def test_grid_matches_old_linear_for_five_seeds():
    for seed in range(1, 6):
        assert grid(points(seed), 150) == old_linear(points(seed), 150)


def test_grid_path_does_not_make_linear_comparisons_after_200(monkeypatch):
    calls = 0
    original = placement._linear_spacing_reject

    def counted(*args):
        nonlocal calls
        calls += 1
        return original(*args)

    monkeypatch.setattr(placement, "_linear_spacing_reject", counted)
    records = [SimpleNamespace(position_cm=(i * 200.0, 0.0)) for i in range(200)]
    index = placement._PlacementGrid(150)
    for record in records:
        index.add(record)
    for i in range(2000):
        index.spacing_reject(i * 2.0, 1000.0, 150)
    assert calls == 0


def test_spacing_is_euclidean_and_strictly_less_than():
    record = SimpleNamespace(position_cm=(0.0, 0.0))
    assert placement._linear_spacing_reject([record], 3.0, 4.0, 5.0) is False
    assert placement._linear_spacing_reject([record], 2.9, 4.0, 5.0) is True


def test_grid_and_linear_world_outputs_match(monkeypatch):
    ground = HeightmapGround([[32768] * 43 for _ in range(43)],
                             {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, Frame((0, 0), 100))
    spec = [{"kind": "tree", "count": 260, "min_spacing_cm": 150}]
    expected = placement.place_objects(ground, spec, 17, (0, 0, 4200, 4200), 0, [])
    original_grid = placement._PlacementGrid

    class LinearGrid:
        def __init__(self, cell_cm):
            self.cell_cm = cell_cm
            self.records = []

        def add(self, record):
            self.records.append(record)

        def spacing_reject(self, x, y, spacing):
            return placement._linear_spacing_reject(self.records, x, y, spacing)

    monkeypatch.setattr(placement, "_PlacementGrid", LinearGrid)
    linear = placement.place_objects(ground, spec, 17, (0, 0, 4200, 4200), 0, [])
    monkeypatch.setattr(placement, "_PlacementGrid", original_grid)
    assert expected == linear

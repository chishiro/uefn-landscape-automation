"""Uniform spatial index for object XY bounds."""

from collections import defaultdict
import math


class ObjectGrid:
    def __init__(self, records, cell_cm=500):
        self.records = records
        self.cell_cm = cell_cm
        self._cells = defaultdict(list)
        for index, record in enumerate(records):
            min_x, min_y, max_x, max_y = record.bounds_xy()
            for gx in range(math.floor(min_x / cell_cm), math.floor(max_x / cell_cm) + 1):
                for gy in range(math.floor(min_y / cell_cm), math.floor(max_y / cell_cm) + 1):
                    self._cells[(gx, gy)].append(index)

    def _indices(self, min_x, min_y, max_x, max_y):
        result = set()
        for gx in range(math.floor(min_x / self.cell_cm), math.floor(max_x / self.cell_cm) + 1):
            for gy in range(math.floor(min_y / self.cell_cm), math.floor(max_y / self.cell_cm) + 1):
                result.update(self._cells.get((gx, gy), ()))
        return sorted(result)

    def query_bounds(self, min_x, min_y, max_x, max_y):
        return [self.records[i] for i in self._indices(min_x, min_y, max_x, max_y)
                if _overlaps(self.records[i].bounds_xy(), (min_x, min_y, max_x, max_y))]

    def nearest(self, x, y, kind=None):
        candidates = (record for record in self.records if kind is None or record.kind == kind)
        return min(candidates, key=lambda record: math.hypot(record.position_cm[0] - x,
                                                              record.position_cm[1] - y),
                   default=None)


def _overlaps(a, b):
    return a[0] <= b[2] and a[2] >= b[0] and a[1] <= b[3] and a[3] >= b[1]

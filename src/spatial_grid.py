"""Uniform spatial index for object XY bounds."""

from collections import defaultdict
import math


class ObjectGrid:
    def __init__(self, records, cell_cm=500):
        self.records = records
        self.cell_cm = cell_cm
        self._cells = defaultdict(list)
        self._position_cells = defaultdict(list)
        for index, record in enumerate(records):
            position = record.position_cm
            position_cell = (math.floor(position[0] / cell_cm), math.floor(position[1] / cell_cm))
            self._position_cells[position_cell].append(index)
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
        cell_x, cell_y = math.floor(x / self.cell_cm), math.floor(y / self.cell_cm)
        max_radius = max((max(abs(gx - cell_x), abs(gy - cell_y))
                          for gx, gy in self._position_cells), default=-1)
        best_index = None
        best_distance = math.inf
        for radius in range(max_radius + 1):
            for gx, gy in _ring(cell_x, cell_y, radius):
                for index in self._position_cells.get((gx, gy), ()):
                    record = self.records[index]
                    if kind is not None and record.kind != kind:
                        continue
                    distance = math.hypot(record.position_cm[0] - x,
                                         record.position_cm[1] - y)
                    if distance < best_distance or (distance == best_distance and
                                                    (best_index is None or index < best_index)):
                        best_index, best_distance = index, distance
            if _ring_min_distance(x, y, cell_x, cell_y, radius + 1, self.cell_cm) > best_distance:
                break
        return self.records[best_index] if best_index is not None else None


def _ring(cell_x, cell_y, radius):
    if radius == 0:
        return ((cell_x, cell_y),)
    return tuple((gx, gy) for gx in range(cell_x - radius, cell_x + radius + 1)
                 for gy in range(cell_y - radius, cell_y + radius + 1)
                 if max(abs(gx - cell_x), abs(gy - cell_y)) == radius)


def _ring_min_distance(x, y, cell_x, cell_y, radius, cell_cm):
    distances = []
    for gx, gy in _ring(cell_x, cell_y, radius):
        min_x, max_x = gx * cell_cm, (gx + 1) * cell_cm
        min_y, max_y = gy * cell_cm, (gy + 1) * cell_cm
        dx = max(min_x - x, 0, x - max_x)
        dy = max(min_y - y, 0, y - max_y)
        distances.append(math.hypot(dx, dy))
    return min(distances)


def _overlaps(a, b):
    return a[0] <= b[2] and a[2] >= b[0] and a[1] <= b[3] and a[3] >= b[1]


def candidate_objects(records, changed_bounds_xy, margin_cm):
    records = list(records)
    min_x, min_y, max_x, max_y = changed_bounds_xy
    margin_cm = float(margin_cm)
    query = (min_x - margin_cm, min_y - margin_cm,
             max_x + margin_cm, max_y + margin_cm)
    if len(records) > 200:
        selected = {id(record) for record in ObjectGrid(records).query_bounds(*query)}
        candidates = [record for record in records if id(record) in selected]
    else:
        candidates = [record for record in records if _overlaps(record.bounds_xy(), query)]
    candidate_ids = {record.id for record in candidates}
    candidate_ids.update(record.id for record in records
                         if any(dependency in candidate_ids for dependency in record.depends_on))
    return [record for record in records if record.id in candidate_ids]

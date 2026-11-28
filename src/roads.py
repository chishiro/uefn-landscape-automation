"""Offline terrain road routing and bridge span detection."""
from dataclasses import dataclass
import heapq
import math
import re

_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_NEIGHBOURS = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))


@dataclass(frozen=True)
class RoadSpec:
    id: str
    start_xy: tuple[int, int]
    end_xy: tuple[int, int]
    max_grade_deg: float = 12
    width_cells: int = 1

    def __post_init__(self):
        if not isinstance(self.id, str) or not self.id or not _ID_RE.fullmatch(self.id):
            raise ValueError("road id must be a non-empty string containing only letters, digits, dash, or underscore")
        for name, value in (("start_xy", self.start_xy), ("end_xy", self.end_xy)):
            if len(value) != 2 or any(not isinstance(item, int) for item in value):
                raise ValueError(f"{name} must be a grid cell (u, v)")
        if self.max_grade_deg < 0:
            raise ValueError("max_grade_deg must be non-negative")
        if self.width_cells < 1:
            raise ValueError("width_cells must be positive")


def _height(heights, cell):
    u, v = cell
    return float(heights[v][u])


def _step(a, b, heights, cell_size_cm):
    horizontal = cell_size_cm * math.hypot(b[0] - a[0], b[1] - a[1])
    grade = abs(_height(heights, b) - _height(heights, a)) / horizontal
    return horizontal, grade


def route_road(heights, cell_size_cm, start, end, max_grade_deg, water_mask=None):
    rows, cols = len(heights), len(heights[0])
    water = set(water_mask or ())
    limit = math.tan(math.radians(max_grade_deg))
    def valid(cell):
        u, v = cell
        return 0 <= u < cols and 0 <= v < rows and cell not in water
    if not valid(start) or not valid(end):
        raise ValueError("no route exists: start or end is outside the grid or on water")
    if start == end:
        return [start]
    def heuristic(cell):
        return cell_size_cm * math.hypot(cell[0] - end[0], cell[1] - end[1])
    queue = [(heuristic(start), 0.0, start)]
    came_from, costs = {}, {start: 0.0}
    while queue:
        _, cost, current = heapq.heappop(queue)
        if cost != costs.get(current):
            continue
        if current == end:
            path = [current]
            while path[-1] != start:
                path.append(came_from[path[-1]])
            return list(reversed(path))
        for du, dv in _NEIGHBOURS:
            nxt = (current[0] + du, current[1] + dv)
            if not valid(nxt):
                continue
            horizontal, grade = _step(current, nxt, heights, cell_size_cm)
            if grade > limit + 1e-12:
                continue
            new_cost = cost + horizontal * (1.0 + grade)
            if new_cost < costs.get(nxt, math.inf):
                costs[nxt] = new_cost
                came_from[nxt] = current
                heapq.heappush(queue, (new_cost + heuristic(nxt), new_cost, nxt))
    raise ValueError("no route exists within the maximum grade and water constraints")


def road_gradient_report(path, heights, cell_size_cm):
    length = 0.0
    maximum = 0.0
    for a, b in zip(path, path[1:]):
        horizontal, grade = _step(a, b, heights, cell_size_cm)
        length += horizontal
        maximum = max(maximum, grade)
    return {"max_grade_deg": math.degrees(math.atan(maximum)), "length_cm": length, "cell_count": len(path)}


def bridge_segments(path, heights, cell_size_cm, max_grade_deg, water_mask):
    del max_grade_deg  # The route already enforces the grade limit.
    water = set(water_mask or ())
    bridges, unresolved = [], []
    index = 0
    while index < len(path):
        if path[index] not in water:
            index += 1
            continue
        start = index
        while index + 1 < len(path) and path[index + 1] in water:
            index += 1
        end = index
        left, right = start - 1, end + 1
        if left < 0 or right >= len(path) or path[left] in water or path[right] in water:
            unresolved.append({"start_index": start, "end_index": end, "reason": "water span must have land at both ends"})
        elif end - start + 1 > 60:
            unresolved.append({"start_index": start, "end_index": end, "reason": "water span exceeds 60 cells"})
        else:
            bridges.append({"start_index": start, "end_index": end, "kind": "bridge_deck",
                            "start_ground_height": _height(heights, path[left]),
                            "end_ground_height": _height(heights, path[right])})
        index += 1
    return {"bridges": bridges, "unresolved": unresolved}


def build_roads(heights, roads, cell_size_cm, water_mask):
    results = []
    for item in roads:
        spec = item if isinstance(item, RoadSpec) else RoadSpec(item["id"], tuple(item["start_xy"]), tuple(item["end_xy"]), item.get("max_grade_deg", 12), item.get("width_cells", 1))
        try:
            path = route_road(heights, cell_size_cm, spec.start_xy, spec.end_xy, spec.max_grade_deg, water_mask)
        except ValueError as error:
            results.append({"id": spec.id, "cells": [], "length_cm": 0.0, "max_grade_deg_measured": None,
                            "max_grade_deg_limit": spec.max_grade_deg, "width_cells": spec.width_cells,
                            "bridges": [], "unresolved": [{"reason": str(error)}], "passed": False})
            continue
        measured = road_gradient_report(path, heights, cell_size_cm)
        spans = bridge_segments(path, heights, cell_size_cm, spec.max_grade_deg, water_mask)
        unresolved = list(spans["unresolved"])
        if measured["max_grade_deg"] > spec.max_grade_deg + 1e-9:
            unresolved.append({"reason": "measured maximum grade exceeds the road limit"})
        results.append({"id": spec.id, "cells": [list(cell) for cell in path], "length_cm": measured["length_cm"],
                        "max_grade_deg_measured": measured["max_grade_deg"], "max_grade_deg_limit": spec.max_grade_deg,
                        "width_cells": spec.width_cells, "bridges": spans["bridges"], "unresolved": unresolved,
                        "passed": not unresolved and measured["max_grade_deg"] <= spec.max_grade_deg + 1e-9})
    return results

"""Deterministic, standard-library gameplay feasibility checks."""
from __future__ import annotations

from collections import deque
import math


def _point(value, name):
    if isinstance(value, (str, bytes)) or not hasattr(value, "__len__") or len(value) != 2:
        raise ValueError(f"{name} must be a length-2 sequence")
    try: result = (float(value[0]), float(value[1]))
    except (TypeError, ValueError, IndexError) as exc: raise ValueError(f"{name} must contain numbers") from exc
    if not all(math.isfinite(x) for x in result): raise ValueError(f"{name} must contain finite numbers")
    return result


def _grid(values, name):
    if not values or not values[0] or any(len(row) != len(values[0]) for row in values):
        raise ValueError(f"{name} must be a non-empty rectangular grid")
    for row in values:
        for value in row:
            if isinstance(value, (int, float)) and not math.isfinite(float(value)):
                raise ValueError(f"{name} must contain finite values")


def _spacing(cell_x_cm, cell_y_cm):
    sx, sy = float(cell_x_cm), float(cell_y_cm)
    if not math.isfinite(sx) or not math.isfinite(sy) or sx <= 0 or sy <= 0:
        raise ValueError("cell spacing must be finite and positive")
    return sx, sy


def _shape(heights, water=None):
    _grid(heights, "heights_cm")
    if water is not None:
        _grid(water, "water_mask")
        if (len(water), len(water[0])) != (len(heights), len(heights[0])):
            raise ValueError("water_mask must match heights_cm")


def slope_grid_deg(heights_cm, cell_x_cm, cell_y_cm):
    _shape(heights_cm); sx, sy = _spacing(cell_x_cm, cell_y_cm)
    rows, cols = len(heights_cm), len(heights_cm[0])
    return [[math.degrees(math.atan(math.hypot(
        (heights_cm[r][min(cols - 1, c + 1)] - heights_cm[r][max(0, c - 1)]) / (2 * sx),
        (heights_cm[min(rows - 1, r + 1)][c] - heights_cm[max(0, r - 1)][c]) / (2 * sy))))
             for c in range(cols)] for r in range(rows)]


def walkable_mask(heights_cm, water_mask, cell_x_cm, cell_y_cm, max_slope_deg):
    _shape(heights_cm, water_mask); _spacing(cell_x_cm, cell_y_cm)
    limit = float(max_slope_deg)
    if not math.isfinite(limit): raise ValueError("max_slope_deg must be finite")
    slopes = slope_grid_deg(heights_cm, cell_x_cm, cell_y_cm)
    return [[not bool(water_mask[r][c]) and slopes[r][c] <= limit
             for c in range(len(heights_cm[0]))] for r in range(len(heights_cm))]


def check_reachable(walkable, start, goal):
    _grid(walkable, "walkable")
    rows, cols = len(walkable), len(walkable[0])
    start, goal = _point(start, "start"), _point(goal, "goal")
    def valid(p): return all(float(x).is_integer() for x in p) and 0 <= p[0] < rows and 0 <= p[1] < cols
    start, goal = tuple(map(int, start)), tuple(map(int, goal))
    if not valid(start) or not valid(goal) or not walkable[start[0]][start[1]] or not walkable[goal[0]][goal[1]]: return False
    queue, seen = deque([start]), {start}
    while queue:
        r, c = queue.popleft()
        if (r, c) == tuple(goal): return True
        for nr, nc in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
            if 0 <= nr < rows and 0 <= nc < cols and walkable[nr][nc] and (nr, nc) not in seen:
                seen.add((nr, nc)); queue.append((nr, nc))
    return False


def check_spawn_points(walkable, points):
    results, anchor = [], None
    rows, cols = len(walkable), len(walkable[0])
    for point in points:
        coords = _point(point, "spawn point")
        valid = all(x.is_integer() for x in coords) and 0 <= coords[0] < rows and 0 <= coords[1] < cols
        point = tuple(map(int, coords))
        is_walkable = valid and bool(walkable[point[0]][point[1]])
        if is_walkable and anchor is None: anchor = tuple(point)
        results.append({"point": tuple(point) if isinstance(point, (tuple, list)) else point, "walkable": is_walkable, "reachable": False})
    if anchor is not None:
        for result in results:
            if result["walkable"]: result["reachable"] = check_reachable(walkable, anchor, result["point"])
    return results


def connected_components_summary(walkable):
    _grid(walkable, "walkable"); rows, cols = len(walkable), len(walkable[0]); seen = set(); sizes = []
    for r in range(rows):
        for c in range(cols):
            if walkable[r][c] and (r, c) not in seen:
                q, seen_count = deque([(r,c)]), 0; seen.add((r,c))
                while q:
                    rr, cc = q.popleft(); seen_count += 1
                    for nr, nc in ((rr-1,cc),(rr+1,cc),(rr,cc-1),(rr,cc+1)):
                        if 0 <= nr < rows and 0 <= nc < cols and walkable[nr][nc] and (nr,nc) not in seen: seen.add((nr,nc)); q.append((nr,nc))
                sizes.append(seen_count)
    return {"count": len(sizes), "largest_component_size": max(sizes, default=0)}


def line_of_sight(heights_cm, cell_x_cm, cell_y_cm, a, b, eye_height_cm):
    _shape(heights_cm); sx, sy = _spacing(cell_x_cm, cell_y_cm)
    a, b = _point(a, "a"), _point(b, "b")
    distance = math.hypot((b[0]-a[0]) * sy, (b[1]-a[1]) * sx); steps = max(1, math.ceil(distance / min(sx, sy) * 2))
    def sample(t):
        r, c = a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t
        rr, cc = round(r), round(c)
        if not (0 <= rr < len(heights_cm) and 0 <= cc < len(heights_cm[0])): return None
        return heights_cm[rr][cc]
    start, end = sample(0), sample(1)
    sight_start, sight_end = start + eye_height_cm, end + eye_height_cm
    for i in range(1, steps):
        t = i / steps; height = sample(t)
        if height is not None and height > sight_start + (sight_end - sight_start) * t: return False
    return True


def check_building_entrance(walkable, footprint_cells, entrance_cell):
    _grid(walkable, "walkable"); rows, cols = len(walkable), len(walkable[0]); footprint = {tuple(p) for p in footprint_cells}
    r, c = entrance_cell
    return (0 <= r < rows and 0 <= c < cols and walkable[r][c] and any((nr,nc) not in footprint and 0 <= nr < rows and 0 <= nc < cols and walkable[nr][nc] for nr,nc in ((r-1,c),(r+1,c),(r,c-1),(r,c+1))))

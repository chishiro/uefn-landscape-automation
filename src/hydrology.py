"""Small, standard-library hydrology helpers for heightmap water features."""

from heapq import heappop, heappush
from collections import deque
from surface_query import Surface
from world_model import SurfaceKind

_NEIGHBOURS = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))


def fill_depressions(heights, cell_size_cm):
    """Return a priority-flood-filled copy in which every cell drains to an edge."""
    del cell_size_cm
    rows, cols = len(heights), len(heights[0])
    result = [[float(value) for value in row] for row in heights]
    heap, seen = [], set()
    for r in range(rows):
        for c in (0, cols - 1):
            if (r, c) not in seen:
                seen.add((r, c)); heappush(heap, (result[r][c], r, c))
    for c in range(cols):
        for r in (0, rows - 1):
            if (r, c) not in seen:
                seen.add((r, c)); heappush(heap, (result[r][c], r, c))
    while heap:
        level, r, c = heappop(heap)
        for dc, dr in _NEIGHBOURS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in seen:
                seen.add((nr, nc)); result[nr][nc] = max(result[nr][nc], level)
                heappush(heap, (result[nr][nc], nr, nc))
    return result


def flow_direction(filled):
    """Return fixed-order D8 downhill indices, or -1 for border/outlet cells."""
    rows, cols = len(filled), len(filled[0]); output = [[-1] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            if r in (0, rows - 1) or c in (0, cols - 1): continue
            choices = [(filled[r + dr][c + dc], i) for i, (dc, dr) in enumerate(_NEIGHBOURS)
                       if filled[r + dr][c + dc] < filled[r][c]]
            if choices: output[r][c] = min(choices)[1]
    return output


def flow_accumulation(filled, directions):
    """Count each cell and all upstream cells using height order."""
    rows, cols = len(filled), len(filled[0]); result = [[1] * cols for _ in range(rows)]
    for r, c in sorted(((r, c) for r in range(rows) for c in range(cols)), key=lambda p: filled[p[0]][p[1]], reverse=True):
        direction = directions[r][c]
        if direction >= 0:
            dc, dr = _NEIGHBOURS[direction]; result[r + dr][c + dc] += result[r][c]
    return result


def extract_rivers(accumulation, threshold_cells):
    return {(r, c) for r, row in enumerate(accumulation) for c, value in enumerate(row) if value >= threshold_cells}


def lake_mask(heights_original, filled, sea_level_cm, cell_size):
    """Approximate lakes by flood filling connected raised-by-filling regions."""
    del cell_size
    rows, cols = len(filled), len(filled[0]); raised = {(r, c) for r in range(rows) for c in range(cols)
        if filled[r][c] > heights_original[r][c] and filled[r][c] < sea_level_cm}
    mask, levels = set(), []
    while raised:
        start = raised.pop(); region = {start}; queue = deque([start])
        while queue:
            r, c = queue.popleft()
            for dc, dr in _NEIGHBOURS:
                pos = (r + dr, c + dc)
                if pos in raised: raised.remove(pos); region.add(pos); queue.append(pos)
        mask |= region; levels.append(min(filled[r][c] for r, c in region))
    return mask, levels


def carve_rivers(samples, river_cells, depth_samples):
    """Copy samples and lower only river cells; never raise or go below zero."""
    result = [row[:] for row in samples]
    for r, c in river_cells:
        result[r][c] = max(0, min(result[r][c], result[r][c] - depth_samples))
    return result


def water_surfaces(lake_mask, lake_levels, sea_level_cm, frame, sea_cells=None):
    """Return a SurfaceSet-compatible mapping for lakes and optional connected sea cells."""
    del lake_levels
    cells = set(lake_mask) | set(sea_cells or ())
    return {(c, r): [Surface(SurfaceKind.WATER_SURFACE, float(sea_level_cm), (0, 0, 1), None, False)]
            for r, c in cells}

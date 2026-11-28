"""Waterfall detection: a single-step heightmap drop, not a UEFN water feature."""
from hydrology import _NEIGHBOURS

def find_waterfalls(river_cells, heights_m, flow_directions, cell_size_m, min_drop_m, grid_width):
    del cell_size_m, grid_width
    result = []
    for r, c in river_cells:
        direction = flow_directions[r][c]
        if direction < 0: continue
        dc, dr = _NEIGHBOURS[direction]
        nr, nc = r + dr, c + dc
        if 0 <= nr < len(heights_m) and 0 <= nc < len(heights_m[0]):
            drop = heights_m[r][c] - heights_m[nr][nc]
            if drop >= min_drop_m: result.append({"position": [r, c], "drop_m": drop})
    return sorted(result, key=lambda item: tuple(item["position"]))

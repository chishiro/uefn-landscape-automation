"""Deterministic compact terrain-candidate ranking."""
from gameplay_checks import slope_grid_deg, walkable_mask

def rank_regions(height_cm, slope_deg, water_mask, road_mask_or_none, cell_x_cm, cell_y_cm, window_cells, max_slope_deg, max_relief_cm, top_n):
    rows, cols = len(height_cm), len(height_cm[0])
    if len(slope_deg) != rows: raise ValueError("slope_deg shape mismatch")
    w = int(window_cells); n = max(0, int(top_n))
    if w < 1 or w > rows or w > cols: raise ValueError("window_cells out of range")
    walk = walkable_mask(height_cm, water_mask, cell_x_cm, cell_y_cm, max_slope_deg)
    candidates = []
    for r in range(rows-w+1):
        for c in range(cols-w+1):
            vals = [height_cm[y][x] for y in range(r,r+w) for x in range(c,c+w)]
            slopes = [slope_deg[y][x] for y in range(r,r+w) for x in range(c,c+w)]
            free = sum(walk[y][x] for y in range(r,r+w) for x in range(c,c+w))
            relief = max(vals)-min(vals); mean_slope = sum(slopes)/len(slopes)
            if relief > max_relief_cm or free != w*w or any(s > max_slope_deg for s in slopes): continue
            road_cells = sum(bool(road_mask_or_none[y][x]) for y in range(r,r+w) for x in range(c,c+w)) if road_mask_or_none is not None else 0
            score = round((free/(w*w))*100 - mean_slope - relief/max(1.0, float(max_relief_cm))*10 + road_cells/(w*w)*5, 6)
            candidates.append({"region_id": f"r{r}c{c}w{w}", "score": score,
                "centre": [round((c+(w-1)/2)*cell_x_cm, 6), round((r+(w-1)/2)*cell_y_cm, 6)],
                "metrics": {"mean_slope_deg": round(mean_slope,6), "relief_cm": relief, "free_cells": free,
                            "water_cells": sum(bool(water_mask[y][x]) for y in range(r,r+w) for x in range(c,c+w))}})
    return sorted(candidates, key=lambda x: (-x["score"], x["region_id"]))[:n]

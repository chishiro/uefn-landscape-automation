"""Deterministic, offline biome classification helpers."""
from __future__ import annotations

import math

BIOMES = ("water", "beach", "grassland", "forest", "rock", "snow", "wetland", "desert")
_COLOURS = {"water": (35, 105, 190), "beach": (224, 198, 125), "grassland": (120, 180, 75),
            "forest": (35, 115, 55), "rock": (110, 105, 100), "snow": (240, 245, 250),
            "wetland": (75, 145, 115), "desert": (205, 155, 65)}


def _grid(values, name):
    if not values or not values[0] or any(len(row) != len(values[0]) for row in values):
        raise ValueError(f"{name} must be a non-empty rectangular grid")


def _one_d_transform(values, spacing=1.0):
    """Felzenszwalb's exact squared-distance lower-envelope transform."""
    n = len(values)
    result = [0.0] * n
    finite = [i for i, value in enumerate(values) if value < float("inf")]
    if not finite: return [float("inf")] * n
    v, z, k = [0] * n, [float("-inf")] * (n + 1), 0
    v[0] = finite[0]
    for q in finite[1:]:
        s = ((values[q] + (q * spacing) ** 2) - (values[v[k]] + (v[k] * spacing) ** 2)) / (2 * spacing * spacing * (q - v[k]))
        while k and s <= z[k]:
            k -= 1
            s = ((values[q] + (q * spacing) ** 2) - (values[v[k]] + (v[k] * spacing) ** 2)) / (2 * spacing * spacing * (q - v[k]))
        k += 1; v[k] = q; z[k] = s; z[k + 1] = float("inf")
    k = 0
    for q in range(n):
        while z[k + 1] < q: k += 1
        result[q] = min(((q - v[i]) * spacing) ** 2 + values[v[i]] for i in range(k + 1))
    return result


def water_distance_m(water_mask, cell_size_m):
    """Exact centre-to-centre Euclidean distance; no water returns 1e9 everywhere."""
    _grid(water_mask, "water_mask")
    rows, cols = len(water_mask), len(water_mask[0])
    if isinstance(cell_size_m, (int, float)): sx = sy = float(cell_size_m)
    else: sx, sy = map(float, cell_size_m)
    inf = 1e18
    row_pass = []
    for row in water_mask:
        row_pass.append(_one_d_transform([0.0 if cell else inf for cell in row], sx))
    result = [[0.0] * cols for _ in range(rows)]
    for col in range(cols):
        values = _one_d_transform([row_pass[row][col] for row in range(rows)], sy)
        for row in range(rows): result[row][col] = math.sqrt(values[row])
    if not any(any(row) for row in water_mask): return [[1e9] * cols for _ in range(rows)]
    return result


def slope_deg(heights_m, cell_size_m):
    """Central-difference slope matching HeightmapGround's surface normal convention."""
    _grid(heights_m, "heights_m")
    sx, sy = (float(cell_size_m), float(cell_size_m)) if isinstance(cell_size_m, (int, float)) else map(float, cell_size_m)
    rows, cols = len(heights_m), len(heights_m[0])
    out = []
    for r in range(rows):
        line = []
        for c in range(cols):
            dx = (heights_m[r][min(cols - 1, c + 1)] - heights_m[r][max(0, c - 1)]) / (2 * sx)
            dy = (heights_m[min(rows - 1, r + 1)][c] - heights_m[max(0, r - 1)][c]) / (2 * sy)
            line.append(math.degrees(math.atan(math.hypot(dx, dy))))
        out.append(line)
    return out


def classify_cells(heights_m, slope_deg_values, water_distance_m_values, sea_level_m, elevation_bands, moisture=None):
    """Apply ordered rules and return ``(labels, counts, thresholds)``."""
    _grid(heights_m, "heights_m"); _grid(slope_deg_values, "slope_deg"); _grid(water_distance_m_values, "water_distance_m")
    bands = {"beach_height_m": 15.0, "beach_distance_m": 10.0, "snow_line_m": 1500.0,
             "rock_slope_deg": 35.0, "wetland_distance_m": 30.0, "wetland_slope_deg": 3.0,
             "forest_slope_deg": 20.0, "forest_max_elevation_m": 800.0, "forest_moisture": 0.5,
             "desert_moisture": 0.2, "desert_max_elevation_m": 800.0}
    if isinstance(elevation_bands, dict): bands.update(elevation_bands)
    moisture = moisture or [[0.5] * len(heights_m[0]) for _ in heights_m]
    labels, counts = [], {name: 0 for name in BIOMES}
    for r, row in enumerate(heights_m):
        output = []
        for c, elevation in enumerate(row):
            wet = moisture[r][c]; slope = slope_deg_values[r][c]; distance = water_distance_m_values[r][c]
            if elevation <= sea_level_m: label = "water"
            elif elevation <= sea_level_m + bands["beach_height_m"] and distance <= bands["beach_distance_m"]: label = "beach"
            elif elevation > bands["snow_line_m"]: label = "snow"
            elif slope >= bands["rock_slope_deg"]: label = "rock"
            elif distance <= bands["wetland_distance_m"] and slope <= bands["wetland_slope_deg"]: label = "wetland"
            elif slope <= bands["forest_slope_deg"] and elevation <= bands["forest_max_elevation_m"] and wet >= bands["forest_moisture"]: label = "forest"
            elif wet < bands["desert_moisture"] and elevation <= bands["desert_max_elevation_m"]: label = "desert"
            else: label = "grassland"
            output.append(label); counts[label] += 1
        labels.append(output)
    return labels, counts

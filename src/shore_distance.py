"""Exact Euclidean distance to land pixels, in metres, in O(width*height).

The separable squared distance transform uses lower envelopes of parabolas,
with independent pixel spacings on X and Y. A shoreline is defined as the
nearest *land pixel centre*, not as the contour between land and water.
"""
from __future__ import annotations

import math

INF = float("inf")


def select_backend(requested: str) -> str:
    if requested not in {"auto", "python", "scipy"}:
        raise ValueError("backend must be one of: auto, python, scipy")
    if requested == "python":
        return "python"
    try:
        import scipy  # noqa: F401
    except ImportError:
        if requested == "scipy":
            raise RuntimeError("SciPy backend requested, but scipy is not installed")
        return "python"
    return "scipy"


def euclidean_distance_to_land_scipy(land: list[list[bool]], cell_spacing_x: float,
                                     cell_spacing_y: float) -> list[list[float]]:
    """SciPy distance transform with the same pixel-centre semantics as reference."""
    if (not math.isfinite(cell_spacing_x) or cell_spacing_x <= 0 or
            not math.isfinite(cell_spacing_y) or cell_spacing_y <= 0):
        raise ValueError("Pixel spacing must be a positive finite number")
    height = len(land)
    width = len(land[0]) if height else 0
    if width < 2 or height < 2 or any(len(row) != width for row in land):
        raise ValueError("Land mask must be rectangular and at least 2x2")
    if not any(any(row) for row in land):
        raise ValueError("No land pixels found above configured water cutoff")
    import numpy
    from scipy.ndimage import distance_transform_edt
    water = numpy.asarray(land, dtype=bool)
    return distance_transform_edt(~water, sampling=(cell_spacing_y, cell_spacing_x)).tolist()


def squared_distance_1d(costs: list[float], spacing_m: float) -> list[float]:
    """Compute min_j(costs[j] + ((i-j)*spacing_m)^2)."""
    if spacing_m <= 0 or not math.isfinite(spacing_m):
        raise ValueError("Pixel spacing must be a positive finite number")
    n = len(costs)
    isfinite = math.isfinite
    sites = [i for i, cost in enumerate(costs) if isfinite(cost)]
    if not sites:
        return [INF] * n
    a = spacing_m * spacing_m
    costs_get = costs.__getitem__
    v = [0] * len(sites)
    z = [0.0] * (len(sites) + 1)
    k = 0
    v[0] = sites[0]
    z[0] = -INF
    z[1] = INF
    for q in sites[1:]:
        vk = v[k]
        s = ((costs_get(q) + a*q*q) - (costs_get(vk) + a*vk*vk)) / (2*a*(q-vk))
        while s <= z[k]:
            k -= 1
            vk = v[k]
            s = ((costs_get(q) + a*q*q) - (costs_get(vk) + a*vk*vk)) / (2*a*(q-vk))
        k += 1
        v[k] = q
        z[k] = s
        z[k+1] = INF
    out = [0.0] * n
    k = 0
    for i in range(n):
        while z[k+1] < i:
            k += 1
        out[i] = a*(i-v[k])**2 + costs_get(v[k])
    return out


def euclidean_distance_to_land(land: list[list[bool]], step_x_m: float,
                               step_y_m: float) -> list[list[float]]:
    """Return true Euclidean distance to nearest True pixel, in metres."""
    height = len(land)
    width = len(land[0]) if height else 0
    if width < 2 or height < 2 or any(len(row) != width for row in land):
        raise ValueError("Land mask must be rectangular and at least 2x2")
    if not any(any(row) for row in land):
        raise ValueError("No land pixels found above configured water cutoff")
    horizontal = []
    for row in land:
        costs = [0.0 if cell else INF for cell in row]
        horizontal.append(squared_distance_1d(costs, step_x_m))
    squared = [[0.0] * width for _ in range(height)]
    for u in range(width):
        column = squared_distance_1d([horizontal[v][u] for v in range(height)], step_y_m)
        for v in range(height):
            squared[v][u] = math.sqrt(column[v])
    return squared


def euclidean_distance_to_land_fast(land: list[list[bool]], step_x_m: float,
                                    step_y_m: float) -> list[list[float]]:
    """Flattened two-pass transform, retaining the reference's arithmetic."""
    height = len(land)
    width = len(land[0]) if height else 0
    if width < 2 or height < 2 or any(len(row) != width for row in land):
        raise ValueError("Land mask must be rectangular and at least 2x2")
    if not any(any(row) for row in land):
        raise ValueError("No land pixels found above configured water cutoff")
    horizontal = [0.0] * (height * width)
    for r, row in enumerate(land):
        start = r * width
        horizontal[start:start + width] = squared_distance_1d(
            [0.0 if cell else INF for cell in row], step_x_m)
    out = [[0.0] * width for _ in range(height)]
    for c in range(width):
        column = squared_distance_1d([horizontal[r * width + c] for r in range(height)], step_y_m)
        for r, value in enumerate(column):
            out[r][c] = math.sqrt(value)
    return out

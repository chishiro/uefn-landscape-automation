"""Optional NumPy implementation of sequential feature processing."""
from __future__ import annotations

import math

from backend import select_backend
from terrain_generator import _hash_lattice


def apply_features_vector(samples_2d, features, frame, unit_cm, window=None):
    """Apply features with array operations while preserving feature order."""
    if select_backend("numpy") != "numpy":  # pragma: no cover - select_backend raises
        raise RuntimeError("NumPy backend requested, but numpy is not installed")
    try:
        import numpy as np
    except ImportError as exc:  # select_backend normally reports this first
        raise RuntimeError("NumPy backend requested, but numpy is not installed") from exc

    result = np.asarray([row[:] for row in samples_2d], dtype=np.int64).copy()
    rows, columns = result.shape
    row_min, row_max, col_min, col_max = (0, rows - 1, 0, columns - 1) if window is None else window
    row_min, row_max = max(0, row_min), min(rows - 1, row_max)
    col_min, col_max = max(0, col_min), min(columns - 1, col_max)
    rr, cc = np.indices((row_max - row_min + 1, col_max - col_min + 1))
    rr = rr + row_min
    cc = cc + col_min
    x = frame.origin_xy_cm[0] + cc * unit_cm
    y = frame.origin_xy_cm[1] + rr * unit_cm

    for feature in features:
        previous = result.copy()
        center_column = round(frame.world_to_local(*feature.center_cm)[0] * frame.unit_cm / unit_cm)
        center_row = round(frame.world_to_local(*feature.center_cm)[1] * frame.unit_cm / unit_cm)
        center_column = min(max(int(center_column), 0), columns - 1)
        center_row = min(max(int(center_row), 0), rows - 1)
        extra = feature.extra
        has_endpoints = feature.kind == "ridge" and {"ridge_start_cm", "ridge_end_cm"} <= extra.keys()
        linear = False
        if has_endpoints:
            sx, sy = extra["ridge_start_cm"]
            ex, ey = extra["ridge_end_cm"]
            dx, dy = ex - sx, ey - sy
            length2 = dx * dx + dy * dy
            linear = length2 != 0
            if linear:
                projection = np.clip(((x - sx) * dx + (y - sy) * dy) / length2, 0.0, 1.0)
                distance = np.hypot(x - (sx + projection * dx), y - (sy + projection * dy))
            else:
                distance = np.hypot(x - sx, y - sy)
        else:
            distance = np.hypot(x - feature.center_cm[0], y - feature.center_cm[1])
        mask = distance <= feature.radius_cm
        if not np.any(mask):
            continue
        t = np.minimum(1.0, distance / feature.radius_cm)
        falloff = (1.0 - t) ** 2 if linear else 1.0 - (t * t * (3.0 - 2.0 * t))
        delta = feature.amount_samples * falloff
        noise_amount = extra.get("noise_amount_samples", 0.0)
        if noise_amount:
            noise_scale = extra.get("noise_scale", 0.05)
            noise_fn = np.frompyfunc(lambda a, b: _hash_lattice(math.floor(a), math.floor(b), feature.seed), 2, 1)
            delta = delta + noise_amount * noise_fn(
                (x - feature.center_cm[0]) * noise_scale,
                (y - feature.center_cm[1]) * noise_scale).astype(float) * falloff
        if feature.kind == "lake":
            values = np.minimum(previous[rr, cc], previous[center_row, center_column] - feature.amount_samples)
        elif feature.kind in {"mountain", "ridge"}:
            values = previous[rr, cc] + delta
        else:
            raise ValueError(f"unknown feature kind: {feature.kind}")
        updated = np.rint(np.clip(values, 0, 65535)).astype(np.int64)
        result[rr[mask], cc[mask]] = updated[mask]
    return result.tolist()

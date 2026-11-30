"""Deterministic offline terrain material weight generation."""
from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class LayerRule:
    name: str
    height_low_cm: float
    height_high_cm: float
    height_feather_cm: float = 0.0
    slope_low_deg: float = 0.0
    slope_high_deg: float = 180.0
    slope_feather_deg: float = 0.0
    allowed_biomes: frozenset[str] | None = None
    excluded_water: bool = False


def _band_weight(value: float, low: float, high: float, feather: float) -> float:
    value, low, high, feather = map(float, (value, low, high, feather))
    if not all(math.isfinite(x) for x in (value, low, high, feather)):
        raise ValueError("band values must be finite")
    if feather < 0 or low > high:
        raise ValueError("feather must be non-negative and low must not exceed high")
    if low <= value <= high:
        return 1.0
    if feather == 0.0:
        return 0.0
    if value < low:
        return max(0.0, min(1.0, (value - (low - feather)) / feather))
    return max(0.0, min(1.0, ((high + feather) - value) / feather))


def height_band_weight(height_cm, low_cm, high_cm, feather_cm) -> float:
    return _band_weight(height_cm, low_cm, high_cm, feather_cm)


def slope_band_weight(slope_deg, low_deg, high_deg, feather_deg) -> float:
    return _band_weight(slope_deg, low_deg, high_deg, feather_deg)


def biome_weight(label, target_label) -> float:
    return 1.0 if label == target_label else 0.0


def _shape(grid, name):
    if not grid or not grid[0] or any(len(row) != len(grid[0]) for row in grid):
        raise ValueError(f"{name} must be a non-empty rectangular grid")
    return len(grid), len(grid[0])


def layer_weights(height_cm, slope_deg, biome_labels, water_mask, layers):
    grids = ((height_cm, "height_cm"), (slope_deg, "slope_deg"),
             (biome_labels, "biome_labels"), (water_mask, "water_mask"))
    shapes = [_shape(grid, name) for grid, name in grids]
    if len(set(shapes)) != 1:
        raise ValueError("all grids must have the same shape")
    if not layers:
        raise ValueError("layers must not be empty")
    base = next((i for i, layer in enumerate(layers) if layer.name == "base"), None)
    if base is None:
        raise ValueError('layers must include a "base" fallback layer')
    for layer in layers:
        _band_weight(0.0, layer.height_low_cm, layer.height_high_cm, layer.height_feather_cm)
        _band_weight(0.0, layer.slope_low_deg, layer.slope_high_deg, layer.slope_feather_deg)
    rows, cols = shapes[0]
    result = {layer.name: [[0.0] * cols for _ in range(rows)] for layer in layers}
    for r in range(rows):
        for c in range(cols):
            values = []
            for layer in layers:
                weight = height_band_weight(height_cm[r][c], layer.height_low_cm, layer.height_high_cm, layer.height_feather_cm)
                weight *= slope_band_weight(slope_deg[r][c], layer.slope_low_deg, layer.slope_high_deg, layer.slope_feather_deg)
                if layer.allowed_biomes is not None and biome_labels[r][c] not in layer.allowed_biomes:
                    weight = 0.0
                if layer.excluded_water and bool(water_mask[r][c]):
                    weight = 0.0
                values.append(weight)
            total = sum(values)
            if total == 0.0:
                values = [1.0 if i == base else 0.0 for i in range(len(layers))]
            else:
                values = [value / total for value in values]
            for layer, value in zip(layers, values):
                result[layer.name][r][c] = value
    return result

"""Stable-ID, non-destructive radial terrain features.

Mountains and ridges add positive height. Lakes lower terrain to a flat water
level based on the surrounding level at the feature centre.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from typing import Any, Iterable

from terrain_generator import _hash_lattice

FEATURE_SCHEMA_VERSION = 1
_KINDS = {"mountain", "lake", "ridge"}


def _finite(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be finite")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be finite") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


@dataclass(frozen=True)
class Feature:
    id: str
    kind: str
    center_cm: tuple[float, float]
    radius_cm: float
    amount_samples: float
    seed: int = 0
    extra: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id or any(ch not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-" for ch in self.id):
            raise ValueError("id must be a non-empty world ID containing only letters, digits, dash, or underscore")
        if self.kind not in _KINDS:
            raise ValueError(f"unknown feature kind: {self.kind}")
        center = tuple(_finite(value, "center_cm") for value in self.center_cm)
        if len(center) != 2:
            raise ValueError("center_cm must contain two values")
        object.__setattr__(self, "center_cm", center)
        radius = _finite(self.radius_cm, "radius_cm")
        if radius <= 0:
            raise ValueError("radius_cm must be positive")
        object.__setattr__(self, "radius_cm", radius)
        amount = _finite(self.amount_samples, "amount_samples")
        if amount <= 0:
            raise ValueError("amount_samples must be positive")
        object.__setattr__(self, "amount_samples", amount)
        if isinstance(self.seed, bool) or not isinstance(self.seed, int):
            raise ValueError("seed must be an integer")
        values = {} if self.extra is None else dict(self.extra)
        if any(not isinstance(key, str) for key in values):
            raise ValueError("extra keys must be strings")
        normalized = {}
        for key, value in values.items():
            if key in {"ridge_start_cm", "ridge_end_cm"}:
                if not isinstance(value, (list, tuple)) or len(value) != 2:
                    raise ValueError(f"extra.{key} must contain two finite values")
                normalized[key] = [_finite(item, f"extra.{key}") for item in value]
            else:
                normalized[key] = _finite(value, f"extra.{key}")
        object.__setattr__(self, "extra", normalized)


class FeatureSet:
    def __init__(self, features: Iterable[Feature] = ()):
        self._features = tuple(features)
        if any(not isinstance(item, Feature) for item in self._features):
            raise ValueError("features must contain Feature values")
        ids = [item.id for item in self._features]
        if len(ids) != len(set(ids)):
            raise ValueError("feature IDs must be unique")

    @property
    def features(self) -> tuple[Feature, ...]:
        return self._features

    def __iter__(self): return iter(self._features)
    def __len__(self): return len(self._features)

    def _replace(self, feature: Feature) -> "FeatureSet":
        if any(item.id == feature.id for item in self._features):
            raise ValueError(f"duplicate feature ID: {feature.id}")
        return FeatureSet((*self._features, feature))

    def add(self, feature: Feature) -> "FeatureSet": return self._replace(feature)
    def remove(self, feature_id: str) -> "FeatureSet":
        if not any(item.id == feature_id for item in self._features): raise ValueError(f"unknown feature ID: {feature_id}")
        return FeatureSet(item for item in self._features if item.id != feature_id)

    def _update(self, feature_id: str, **changes: Any) -> "FeatureSet":
        if not any(item.id == feature_id for item in self._features): raise ValueError(f"unknown feature ID: {feature_id}")
        return FeatureSet(replace(item, **changes) if item.id == feature_id else item for item in self._features)

    def move(self, feature_id: str, center_cm: tuple[float, float]) -> "FeatureSet":
        feature = next((item for item in self._features if item.id == feature_id), None)
        if feature is None:
            raise ValueError(f"unknown feature ID: {feature_id}")
        center = tuple(_finite(value, "center_cm") for value in center_cm)
        extra = dict(feature.extra)
        dx, dy = center[0] - feature.center_cm[0], center[1] - feature.center_cm[1]
        for key in ("ridge_start_cm", "ridge_end_cm"):
            if key in extra:
                extra[key] = [extra[key][0] + dx, extra[key][1] + dy]
        return self._update(feature_id, center_cm=center, extra=extra)
    def resize(self, feature_id: str, radius_cm: float) -> "FeatureSet": return self._update(feature_id, radius_cm=radius_cm)
    def modify(self, feature_id: str, amount_samples: float | None = None, extra: dict[str, float] | None = None) -> "FeatureSet":
        changes = {}
        if amount_samples is not None: changes["amount_samples"] = amount_samples
        if extra is not None: changes["extra"] = extra
        return self._update(feature_id, **changes)

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": FEATURE_SCHEMA_VERSION, "features": [
            {"id": item.id, "kind": item.kind, "center_cm": list(item.center_cm), "radius_cm": item.radius_cm,
             "amount_samples": item.amount_samples, "seed": item.seed, "extra": dict(item.extra)} for item in self._features]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FeatureSet":
        if data.get("schema_version") != FEATURE_SCHEMA_VERSION: raise ValueError(f"Unknown feature schema version: {data.get('schema_version')}")
        return cls(Feature(**item) for item in data.get("features", []))


def apply_features(samples, features: FeatureSet, frame, unit_cm: float, window=None, stats=None, backend="python"):
    if backend != "python":
        from backend import select_backend
        selected = select_backend(backend)
        if selected == "numpy":
            from feature_vector import apply_features_vector
            return apply_features_vector(samples, features, frame, unit_cm, window=window)
    unit = _finite(unit_cm, "unit_cm")
    if unit <= 0: raise ValueError("unit_cm must be positive")
    result = [row[:] for row in samples]
    rows, columns = len(samples), len(samples[0])
    row_min, row_max, col_min, col_max = (0, rows - 1, 0, columns - 1) if window is None else window
    row_min, row_max = max(0, row_min), min(rows - 1, row_max)
    col_min, col_max = max(0, col_min), min(columns - 1, col_max)
    if stats is not None:
        stats.setdefault("visited_cells", 0)
        stats.setdefault("evaluated_cells", 0)
        stats.setdefault("written_cells", 0)
        stats.setdefault("evaluated_by_feature", {})
    for feature in features:
        previous = result
        result = [row[:] for row in previous]
        noise_amount = feature.extra.get("noise_amount_samples", 0.0)
        noise_scale = feature.extra.get("noise_scale", 0.05)
        if feature.kind not in _KINDS:
            raise ValueError(f"unknown feature kind: {feature.kind}")
        center_column, center_row = frame.world_to_local(*feature.center_cm)
        center_column = min(max(int(round(center_column * frame.unit_cm / unit)), 0), len(previous[0]) - 1)
        center_row = min(max(int(round(center_row * frame.unit_cm / unit)), 0), len(previous) - 1)
        lake_level = previous[center_row][center_column] - feature.amount_samples if feature.kind == "lake" else None
        has_ridge_endpoints = feature.kind == "ridge" and {"ridge_start_cm", "ridge_end_cm"} <= feature.extra.keys()
        linear_ridge = False
        if has_ridge_endpoints:
            start_x, start_y = feature.extra["ridge_start_cm"]
            end_x, end_y = feature.extra["ridge_end_cm"]
            linear_ridge = (end_x - start_x) ** 2 + (end_y - start_y) ** 2 != 0
        feature_evaluated = 0
        for row in range(row_min, row_max + 1):
            for column in range(col_min, col_max + 1):
                if stats is not None: stats["visited_cells"] += 1
                x, y = frame.local_to_world(column * unit / frame.unit_cm, row * unit / frame.unit_cm)
                if has_ridge_endpoints:
                    start_x, start_y = feature.extra["ridge_start_cm"]
                    end_x, end_y = feature.extra["ridge_end_cm"]
                    segment_x, segment_y = end_x - start_x, end_y - start_y
                    segment_length_squared = segment_x * segment_x + segment_y * segment_y
                    if segment_length_squared == 0:
                        distance = math.hypot(x - start_x, y - start_y)
                    else:
                        projection = ((x - start_x) * segment_x + (y - start_y) * segment_y) / segment_length_squared
                        projection = min(1.0, max(0.0, projection))
                        closest_x = start_x + projection * segment_x
                        closest_y = start_y + projection * segment_y
                        distance = math.hypot(x - closest_x, y - closest_y)
                else:
                    distance = math.hypot(x - feature.center_cm[0], y - feature.center_cm[1])
                if distance > feature.radius_cm: continue
                feature_evaluated += 1
                t = min(1.0, distance / feature.radius_cm)
                if linear_ridge:
                    falloff = (1.0 - t) ** 2
                else:
                    falloff = 1.0 - (t * t * (3.0 - 2.0 * t))
                delta = feature.amount_samples * falloff
                if noise_amount:
                    delta += noise_amount * _hash_lattice(math.floor((x - feature.center_cm[0]) * noise_scale), math.floor((y - feature.center_cm[1]) * noise_scale), feature.seed) * falloff
                if feature.kind == "lake":
                    value = min(previous[row][column], lake_level)
                elif feature.kind in {"mountain", "ridge"}:
                    value = previous[row][column] + delta
                else:
                    raise ValueError(f"unknown feature kind: {feature.kind}")
                written = max(0, min(65535, int(round(value))))
                result[row][column] = written
                if stats is not None and written != previous[row][column]: stats["written_cells"] += 1
        if stats is not None:
            stats["evaluated_cells"] += feature_evaluated
            stats["evaluated_by_feature"][feature.id] = stats["evaluated_by_feature"].get(feature.id, 0) + feature_evaluated
    return result

"""Deterministic offline world-object chunk, LOD, and budget estimates."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping, Sequence


@dataclass(frozen=True)
class ChunkSpec:
    chunk_size_cm: float
    origin_x_cm: float = 0.0
    origin_y_cm: float = 0.0

    def __post_init__(self):
        if not math.isfinite(self.chunk_size_cm) or self.chunk_size_cm <= 0:
            raise ValueError("chunk_size_cm must be finite and > 0")


@dataclass(frozen=True)
class LodTier:
    name: str
    max_distance_cm: float
    instance_multiplier: float

    def __post_init__(self):
        if not math.isfinite(self.max_distance_cm) or self.max_distance_cm <= 0:
            raise ValueError("max_distance_cm must be finite and > 0")
        if not math.isfinite(self.instance_multiplier) or not 0 < self.instance_multiplier <= 1:
            raise ValueError("instance_multiplier must be in (0, 1]")


class LodAssignments(list):
    """Tier names with parallel ``culled`` flags for out-of-range objects."""
    def __init__(self, names, culled):
        super().__init__(names)
        self.culled = tuple(culled)


def _value(obj, name):
    if isinstance(obj, Mapping):
        return obj[name]
    return getattr(obj, name)


def assign_chunks(objects, chunk: ChunkSpec):
    result = {}
    for index, obj in enumerate(objects):
        key = (math.floor((_value(obj, "x_cm") - chunk.origin_x_cm) / chunk.chunk_size_cm),
               math.floor((_value(obj, "y_cm") - chunk.origin_y_cm) / chunk.chunk_size_cm))
        result.setdefault(key, []).append(index)
    return {key: result[key] for key in sorted(result)}


def _validate_tiers(tiers):
    tiers = tuple(tiers)
    if not tiers:
        raise ValueError("tiers must not be empty")
    if any(a.max_distance_cm > b.max_distance_cm for a, b in zip(tiers, tiers[1:])):
        raise ValueError("tiers must be sorted by max_distance_cm")
    return tiers


def assign_lod(objects, viewpoint_xy, tiers):
    tiers = _validate_tiers(tiers)
    vx, vy = viewpoint_xy
    names, culled = [], []
    for obj in objects:
        distance = math.hypot(_value(obj, "x_cm") - vx, _value(obj, "y_cm") - vy)
        tier = next((tier for tier in tiers if tier.max_distance_cm >= distance), tiers[-1])
        names.append(tier.name)
        culled.append(distance > tiers[-1].max_distance_cm)
    return LodAssignments(names, culled)


def estimate_memory_bytes(objects, lod_names, tier_multipliers):
    if len(objects) != len(lod_names):
        raise ValueError("objects and lod_names must have equal length")
    total = 0
    for obj, name in zip(objects, lod_names):
        bytes_per_instance = _value(obj, "bytes_per_instance")
        if isinstance(bytes_per_instance, float) and not math.isfinite(bytes_per_instance):
            raise ValueError("bytes_per_instance must be finite and non-negative")
        if bytes_per_instance < 0:
            raise ValueError("bytes_per_instance must be non-negative")
        multiplier = tier_multipliers[name]
        total += int(bytes_per_instance * multiplier)
    return total


def check_budget(objects, chunk, viewpoint_xy, tiers, max_objects_per_chunk, max_memory_bytes_estimate):
    tiers = _validate_tiers(tiers)
    lod = assign_lod(objects, viewpoint_xy, tiers)
    counts = {tier.name: 0 for tier in tiers}
    for name in lod:
        counts[name] += 1
    estimate = estimate_memory_bytes(objects, lod, {tier.name: tier.instance_multiplier for tier in tiers})
    reasons = []
    for key, indices in assign_chunks(objects, chunk).items():
        if len(indices) > max_objects_per_chunk:
            reasons.append(f"chunk {key} count {len(indices)} exceeds {max_objects_per_chunk}")
    if estimate > max_memory_bytes_estimate:
        reasons.append(f"memory estimate {estimate} exceeds {max_memory_bytes_estimate}")
    return {"verdict": "fail" if reasons else "pass", "reasons": reasons,
            "counts_per_lod": counts, "estimate": estimate, "culled": sum(lod.culled)}

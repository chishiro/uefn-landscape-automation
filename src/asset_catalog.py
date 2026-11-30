"""Offline asset catalog data structures and placement eligibility rules."""

from dataclasses import dataclass
from enum import Enum
import math


class CollisionShape(Enum):
    BOX = "box"
    CAPSULE = "capsule"
    SPHERE = "sphere"
    NONE = "none"


def _number(value: object, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be finite")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be finite") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _vector(value: object, name: str, *, positive: bool) -> tuple[float, float, float]:
    if not isinstance(value, (tuple, list)) or len(value) != 3:
        raise ValueError(f"{name} must contain exactly three values")
    result = tuple(_number(item, f"{name}[{index}]") for index, item in enumerate(value))
    if positive and any(item <= 0 for item in result):
        raise ValueError(f"{name} values must be positive")
    return result


@dataclass(frozen=True)
class PlacementRule:
    min_slope_deg: float
    max_slope_deg: float
    allowed_biomes: frozenset[str]
    min_water_distance_cm: float

    def __post_init__(self) -> None:
        minimum = _number(self.min_slope_deg, "min_slope_deg")
        maximum = _number(self.max_slope_deg, "max_slope_deg")
        if not 0 <= minimum <= maximum <= 90:
            raise ValueError("slope range must satisfy 0 <= min_slope_deg <= max_slope_deg <= 90")
        if not isinstance(self.allowed_biomes, frozenset) or any(
            not isinstance(biome, str) or not biome for biome in self.allowed_biomes
        ):
            raise ValueError("allowed_biomes must be a frozenset of non-empty strings")
        distance = _number(self.min_water_distance_cm, "min_water_distance_cm")
        if distance < 0:
            raise ValueError("min_water_distance_cm must be >= 0")
        object.__setattr__(self, "min_slope_deg", minimum)
        object.__setattr__(self, "max_slope_deg", maximum)
        object.__setattr__(self, "min_water_distance_cm", distance)

    def allows(self, biome: str, slope_deg: float, water_distance_cm: float) -> bool:
        slope = _number(slope_deg, "slope_deg")
        distance = _number(water_distance_cm, "water_distance_cm")
        return biome in self.allowed_biomes and self.min_slope_deg <= slope <= self.max_slope_deg and distance >= self.min_water_distance_cm


@dataclass(frozen=True)
class AssetEntry:
    asset_id: str
    category: str
    reference_path: str
    dimensions_cm: tuple[float, float, float]
    pivot_cm: tuple[float, float, float]
    collision: CollisionShape
    placement: PlacementRule
    available: bool = True
    half_extents_cm: tuple[float, float, float] | None = None

    def __post_init__(self) -> None:
        validate_entry(self)


def validate_entry(entry: AssetEntry) -> None:
    for field in ("asset_id", "category", "reference_path"):
        value = getattr(entry, field, None)
        if not isinstance(value, str) or not value:
            raise ValueError(f"{field} must be a non-empty string")
    _vector(entry.dimensions_cm, "dimensions_cm", positive=True)
    _vector(entry.pivot_cm, "pivot_cm", positive=False)
    if not isinstance(entry.collision, CollisionShape):
        raise ValueError("collision must be a CollisionShape")
    if not isinstance(entry.placement, PlacementRule):
        raise ValueError("placement must be a PlacementRule")
    if not isinstance(entry.available, bool):
        raise ValueError("available must be a bool")
    if entry.collision is CollisionShape.BOX:
        if entry.half_extents_cm is None:
            raise ValueError("half_extents_cm is required when collision is BOX")
        _vector(entry.half_extents_cm, "half_extents_cm", positive=True)
    elif entry.half_extents_cm is not None:
        _vector(entry.half_extents_cm, "half_extents_cm", positive=True)


class AssetCatalog:
    def __init__(self) -> None:
        self._entries: dict[str, AssetEntry] = {}

    def add(self, entry: AssetEntry) -> None:
        validate_entry(entry)
        if entry.asset_id in self._entries:
            raise ValueError(f"duplicate asset_id: {entry.asset_id}")
        self._entries[entry.asset_id] = entry

    def get(self, asset_id: str) -> AssetEntry:
        return self._entries[asset_id]

    def by_category(self, category: str) -> list[str]:
        return sorted(entry.asset_id for entry in self._entries.values() if entry.category == category)

    def eligible(self, biome: str, slope_deg: float, water_distance_cm: float) -> list[str]:
        return sorted(
            entry.asset_id
            for entry in self._entries.values()
            if entry.available and entry.placement.allows(biome, slope_deg, water_distance_cm)
        )

"""Offline data-only PCG placement presets."""

from dataclasses import dataclass
from enum import Enum
import math


class SeedPolicy(Enum):
    FIXED = "fixed"
    PER_REGION = "per_region"


def _finite(value: object, field: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be finite") from exc
    if not math.isfinite(result):
        raise ValueError(f"{field} must be finite")
    return result


@dataclass(frozen=True)
class Preset:
    preset_id: str
    name: str
    description: str
    biomes: frozenset[str]
    slope_range_deg: tuple[float, float]
    min_water_distance_cm: float
    density_per_km2: float
    asset_categories: tuple[str, ...]
    spacing_cm: float
    seed_policy: SeedPolicy
    revision: int

    def __post_init__(self) -> None:
        validate_preset(self)


def validate_preset(preset: Preset) -> None:
    if not isinstance(preset.preset_id, str) or not preset.preset_id.strip():
        raise ValueError("preset_id must be a non-empty string")
    if not isinstance(preset.name, str) or not preset.name.strip():
        raise ValueError("name must be a non-empty string")
    if not isinstance(preset.description, str):
        raise ValueError("description must be a string")
    if not isinstance(preset.biomes, frozenset) or not preset.biomes or any(
        not isinstance(value, str) or not value.strip() for value in preset.biomes
    ):
        raise ValueError("biomes must be a non-empty frozenset of non-empty strings")
    if not isinstance(preset.slope_range_deg, tuple) or len(preset.slope_range_deg) != 2:
        raise ValueError("slope_range_deg must be a (min, max) tuple")
    slope_min = _finite(preset.slope_range_deg[0], "slope minimum")
    slope_max = _finite(preset.slope_range_deg[1], "slope maximum")
    if not 0 <= slope_min <= slope_max <= 90:
        raise ValueError("slope_range_deg must satisfy 0 <= min <= max <= 90")
    water = _finite(preset.min_water_distance_cm, "min_water_distance_cm")
    if water < 0:
        raise ValueError("min_water_distance_cm must be >= 0")
    density = _finite(preset.density_per_km2, "density_per_km2")
    if density <= 0:
        raise ValueError("density_per_km2 must be positive")
    if not isinstance(preset.asset_categories, tuple) or not preset.asset_categories or any(
        not isinstance(value, str) or not value.strip() for value in preset.asset_categories
    ):
        raise ValueError("asset_categories must be a non-empty tuple of non-empty strings")
    spacing = _finite(preset.spacing_cm, "spacing_cm")
    if spacing <= 0:
        raise ValueError("spacing_cm must be positive")
    if not isinstance(preset.seed_policy, SeedPolicy):
        raise ValueError("seed_policy must be FIXED or PER_REGION")
    if isinstance(preset.revision, bool) or not isinstance(preset.revision, int) or preset.revision < 0:
        raise ValueError("revision must be an integer >= 0")


def _example(description: str) -> str:
    return f"{description} These values are examples to tune, not measured UEFN results."


BUILTIN_PRESETS = (
    Preset("forest", "Forest", _example("Mixed woodland vegetation."), frozenset({"forest"}), (0, 35), 500, 900, ("vegetation", "prop"), 350, SeedPolicy.PER_REGION, 1),
    Preset("grassland", "Grassland", _example("Open grass and light vegetation."), frozenset({"grassland"}), (0, 20), 300, 1200, ("vegetation",), 250, SeedPolicy.PER_REGION, 1),
    Preset("rocky", "Rocky", _example("Rock outcrops on uneven ground."), frozenset({"rocky"}), (15, 70), 700, 500, ("rock",), 500, SeedPolicy.FIXED, 1),
    Preset("snowfield", "Snowfield", _example("Sparse cold-climate features."), frozenset({"snowfield"}), (0, 45), 800, 350, ("rock", "prop"), 700, SeedPolicy.PER_REGION, 1),
    Preset("city", "City", _example("Dense urban building and road categories."), frozenset({"city"}), (0, 12), 1000, 1800, ("building", "road", "prop"), 600, SeedPolicy.FIXED, 1),
    Preset("village", "Village", _example("Low-density settlement features."), frozenset({"village"}), (0, 18), 600, 700, ("building", "road", "prop"), 900, SeedPolicy.PER_REGION, 1),
    Preset("road-side", "Road Side", _example("Road-adjacent vegetation and props."), frozenset({"road-side"}), (0, 25), 250, 1000, ("vegetation", "prop"), 300, SeedPolicy.FIXED, 1),
)


class PresetLibrary:
    def __init__(self) -> None:
        self._presets: dict[str, Preset] = {}

    def add(self, preset: Preset) -> None:
        validate_preset(preset)
        if preset.preset_id in self._presets:
            raise ValueError(f"duplicate preset id: {preset.preset_id}")
        self._presets[preset.preset_id] = preset

    def get(self, preset_id: str) -> Preset:
        return self._presets[preset_id]

    def matching(self, biome: str, slope_deg: float, water_distance_cm: float) -> list[str]:
        slope = _finite(slope_deg, "slope_deg")
        water = _finite(water_distance_cm, "water_distance_cm")
        return sorted(
            preset.preset_id
            for preset in self._presets.values()
            if biome in preset.biomes
            and preset.slope_range_deg[0] <= slope <= preset.slope_range_deg[1]
            and water >= preset.min_water_distance_cm
        )


def builtin_library() -> PresetLibrary:
    library = PresetLibrary()
    for preset in BUILTIN_PRESETS:
        library.add(preset)
    return library

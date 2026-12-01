"""Deterministic, ownership-safe offline PCG placement planning."""

from dataclasses import dataclass
import hashlib
import math
import random
from typing import Any

from pcg_bridge import BridgeRegion, BridgeSnapshot, OwnershipTag, classify_ownership
from ownership import normalize_ownership


def stable_id(preset_id: str, asset_id: str, x_cm: float, y_cm: float, revision: int) -> str:
    value = "|".join(map(str, (preset_id, asset_id, x_cm, y_cm)))
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class Placement:
    stable_id: str
    x_cm: float
    y_cm: float
    asset_id: str
    preset_id: str
    min_spacing_cm: float = 0.0


@dataclass
class PlanRequest:
    snapshot: BridgeSnapshot
    preset_library: Any
    asset_catalog: Any
    seed: int
    revision: int
    density_per_km2: float | None = None
    min_spacing_cm: float = 0.0
    protected_regions: list[BridgeRegion] | None = None
    existing: list[dict] | None = None

    def __post_init__(self) -> None:
        if self.min_spacing_cm < 0:
            raise ValueError("min_spacing_cm must be >= 0")
        if self.density_per_km2 is not None and self.density_per_km2 < 0:
            raise ValueError("density_per_km2 must be >= 0")
        self.protected_regions = list(self.protected_regions or [])
        self.existing = list(self.existing or [])


def _distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _inside(region: BridgeRegion, x: float, y: float) -> bool:
    return region.min_x_cm <= x <= region.max_x_cm and region.min_y_cm <= y <= region.max_y_cm


def _owner(record: dict) -> OwnershipTag:
    try: return normalize_ownership(record)
    except ValueError: return OwnershipTag.USER_MANUAL


def plan(request: PlanRequest) -> list[Placement]:
    if request.revision != request.snapshot.revision:
        raise ValueError("request revision does not match snapshot revision")
    region = request.snapshot.region
    cell = request.snapshot.cell_size_cm
    if cell is None or cell <= 0:
        raise ValueError("snapshot must provide a positive cell_size_cm")
    area_km2 = ((region.max_x_cm - region.min_x_cm) * (region.max_y_cm - region.min_y_cm)) / 10_000_000_000
    density = request.density_per_km2
    if density is None:
        density = max((p.density_per_km2 for p in request.preset_library._presets.values()), default=0)
    attempts = min(10000, max(0, math.ceil(density * area_km2)))
    cells = [(row, col) for row in range(len(request.snapshot.layers["biome"]))
             for col in range(len(request.snapshot.layers["biome"][0]))]
    rng = random.Random(request.seed)
    rng.shuffle(cells)
    existing = request.existing
    kept: list[Placement] = []
    for row, col in cells[:attempts]:
        x = min(region.max_x_cm, region.min_x_cm + (col + 0.5) * cell)
        y = min(region.max_y_cm, region.min_y_cm + (row + 0.5) * cell)
        biome = request.snapshot.layers["biome"][row][col]
        slope = request.snapshot.layers["slope_deg"][row][col]
        water = request.snapshot.layers["water_distance_cm"][row][col]
        for preset_id in request.preset_library.matching(biome, slope, water):
            preset = request.preset_library.get(preset_id)
            spacing = max(request.min_spacing_cm, preset.spacing_cm)
            for asset_id in request.asset_catalog.eligible(biome, slope, water):
                if asset_id not in {a for a in request.asset_catalog._entries if request.asset_catalog.get(a).category in preset.asset_categories}:
                    continue
                if any(_inside(blocked, x, y) for blocked in request.protected_regions):
                    continue
                sid = stable_id(preset_id, asset_id, x, y, request.revision)
                same_id = any(e.get("stable_id") == sid for e in existing)
                if same_id or any(_distance((x, y), (float(e["x_cm"]), float(e["y_cm"]))) < spacing for e in existing):
                    continue
                if any(_distance((x, y), (p.x_cm, p.y_cm)) < spacing for p in kept):
                    continue
                manual_collision = any(_owner(e) is OwnershipTag.USER_MANUAL and _distance((x, y), (float(e["x_cm"]), float(e["y_cm"]))) < spacing for e in existing)
                if manual_collision:
                    continue
                kept = [p for p in kept if p.stable_id != sid]
                kept.append(Placement(sid, x, y, asset_id, preset_id, spacing))
                break
            else:
                continue
            break
    return sorted(kept, key=lambda p: p.stable_id)


def validate_plan_safety(items: list[Placement], existing: list[dict]) -> bool:
    if len({p.stable_id for p in items}) != len(items):
        return False
    spacing = max((p.min_spacing_cm for p in items), default=0.0)
    if len({(p.x_cm, p.y_cm) for p in items}) != len(items): return False
    for p in items:
        for record in existing:
            explicit_manual = record.get('owner') in ('USER_MANUAL', 'user_manual')
            if explicit_manual and _distance((p.x_cm, p.y_cm), (float(record["x_cm"]), float(record["y_cm"]))) <= spacing:
                return False
    return True

"""Offline PCG bridge data contract and ownership rules."""

from dataclasses import dataclass
from enum import Enum
import math


def _finite(value: object, name: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be finite") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


@dataclass(frozen=True)
class BridgeRegion:
    min_x_cm: float
    min_y_cm: float
    max_x_cm: float
    max_y_cm: float

    def __post_init__(self) -> None:
        values = {name: _finite(getattr(self, name), name) for name in (
            "min_x_cm", "min_y_cm", "max_x_cm", "max_y_cm")}
        if values["min_x_cm"] > values["max_x_cm"]:
            raise ValueError("min_x_cm must be <= max_x_cm")
        if values["min_y_cm"] > values["max_y_cm"]:
            raise ValueError("min_y_cm must be <= max_y_cm")


@dataclass
class BridgeSnapshot:
    revision: int
    seed: int
    region: BridgeRegion
    layers: dict[str, list[list[object]]]
    units: dict[str, str]
    cell_size_cm: float | None = None

    def __post_init__(self) -> None:
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 0:
            raise ValueError("revision must be an integer >= 0")
        if not isinstance(self.seed, int) or isinstance(self.seed, bool):
            raise ValueError("seed must be an integer")
        if self.cell_size_cm is not None and _finite(self.cell_size_cm, "cell_size_cm") <= 0:
            raise ValueError("cell_size_cm must be positive")
        required = {"height_cm", "slope_deg", "biome", "water_distance_cm"}
        if set(self.layers) != required:
            raise ValueError(f"layers must contain exactly {sorted(required)}")
        rows = None
        columns = None
        for name, layer in self.layers.items():
            if not isinstance(layer, list) or not layer or any(not isinstance(row, list) or not row for row in layer):
                raise ValueError(f"{name} must be a non-empty 2-D list")
            width = len(layer[0])
            if any(len(row) != width for row in layer):
                raise ValueError(f"{name} must be rectangular")
            if rows is None:
                rows, columns = len(layer), width
            elif (len(layer), width) != (rows, columns):
                raise ValueError("all layers must have the same shape")
            if name == "slope_deg":
                for row in layer:
                    for value in row:
                        slope = _finite(value, "slope_deg")
                        if not 0 <= slope <= 90:
                            raise ValueError("slope_deg values must be within 0..90")


class OwnershipTag(Enum):
    PCG_GENERATED = "pcg_generated"
    TOOL_MANAGED = "tool_managed"
    USER_MANUAL = "user_manual"


def classify_ownership(record: dict) -> OwnershipTag:
    marker = record.get("managed_by") if isinstance(record, dict) else None
    if marker == "pcg":
        return OwnershipTag.PCG_GENERATED
    if marker == "landscape_tool":
        return OwnershipTag.TOOL_MANAGED
    return OwnershipTag.USER_MANUAL


def plan_overwrite_allowed(tag: OwnershipTag) -> bool:
    return tag in (OwnershipTag.PCG_GENERATED, OwnershipTag.TOOL_MANAGED)


def snapshot_from_grids(
    revision: int,
    seed: int,
    region: BridgeRegion,
    height_cm: list[list[object]],
    slope_deg: list[list[object]],
    biome: list[list[object]],
    water_distance_cm: list[list[object]],
    cell_size_cm: float,
) -> BridgeSnapshot:
    layers = {
        "height_cm": height_cm,
        "slope_deg": slope_deg,
        "biome": biome,
        "water_distance_cm": water_distance_cm,
    }
    if _finite(cell_size_cm, "cell_size_cm") <= 0:
        raise ValueError("cell_size_cm must be positive")
    return BridgeSnapshot(revision, seed, region, layers, {}, cell_size_cm)


@dataclass(frozen=True)
class PlacementCandidate:
    x_cm: float
    y_cm: float
    asset_id: str
    preset_id: str
    existing_owner: OwnershipTag | None = None


def plan_placements(snapshot, candidates, preset_library, asset_catalog) -> list[tuple[float, float, str]]:
    cell_size = snapshot.cell_size_cm
    if cell_size is None or _finite(cell_size, "cell_size_cm") <= 0:
        raise ValueError("snapshot must provide a positive cell_size_cm")
    rows = len(snapshot.layers["biome"])
    columns = len(snapshot.layers["biome"][0])
    accepted = []
    for candidate in candidates:
        x = _finite(candidate.x_cm, "x_cm")
        y = _finite(candidate.y_cm, "y_cm")
        if not (snapshot.region.min_x_cm <= x <= snapshot.region.max_x_cm and
                snapshot.region.min_y_cm <= y <= snapshot.region.max_y_cm):
            continue
        column = math.floor((x - snapshot.region.min_x_cm) / cell_size)
        row = math.floor((y - snapshot.region.min_y_cm) / cell_size)
        if not (0 <= row < rows and 0 <= column < columns):
            continue
        biome = snapshot.layers["biome"][row][column]
        slope = snapshot.layers["slope_deg"][row][column]
        water = snapshot.layers["water_distance_cm"][row][column]
        if candidate.preset_id not in preset_library.matching(biome, slope, water):
            continue
        if candidate.asset_id not in asset_catalog.eligible(biome, slope, water):
            continue
        if candidate.existing_owner is not None and not plan_overwrite_allowed(candidate.existing_owner):
            continue
        accepted.append((x, y, candidate.asset_id))
    return sorted(accepted, key=lambda item: (item[0], item[1], item[2]))

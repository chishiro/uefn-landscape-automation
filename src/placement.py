"""Deterministic procedural object placement for the offline world MVP."""
from __future__ import annotations

import math
from typing import Iterable, Mapping

from constraints import Tolerance, check_object_on_ground, check_object_on_registry, check_protected, resolve_tolerance
from world_model import Bounds, Frame, ObjectRecord


def _linear_spacing_reject(placed, x, y, spacing):
    return any(math.hypot(x - old.position_cm[0], y - old.position_cm[1]) < spacing
               for old in placed)


class _PlacementGrid:
    def __init__(self, cell_cm):
        self.cell_cm = cell_cm
        self.cells = {}

    def _cell(self, x, y):
        return math.floor(x / self.cell_cm), math.floor(y / self.cell_cm)

    def add(self, record):
        self.cells.setdefault(self._cell(record.position_cm[0], record.position_cm[1]), []).append(record)

    def spacing_reject(self, x, y, spacing):
        gx, gy = self._cell(x, y)
        return any(math.hypot(x - old.position_cm[0], y - old.position_cm[1]) < spacing
                   for nx in range(gx - 1, gx + 2)
                   for ny in range(gy - 1, gy + 2)
                   for old in self.cells.get((nx, ny), ()))


def _hash_value(index: int, seed: int) -> int:
    value = (index * 0x9E3779B1 + seed * 0xC2B2AE3D) & 0xFFFFFFFF
    value ^= value >> 16
    value = (value * 0x7FEB352D) & 0xFFFFFFFF
    value ^= value >> 15
    value = (value * 0x846CA68B) & 0xFFFFFFFF
    return (value ^ (value >> 16)) & 0xFFFFFFFF


def _tolerance(kind: str, spec: Mapping[str, object]) -> Tolerance:
    return resolve_tolerance(kind, spec.get("tolerance", spec))


def place_objects(ground, specs: Iterable[Mapping[str, object]], seed: int,
                  bounds_xy: tuple[float, float, float, float], sea_level_cm: float,
                  protected_regions: Iterable[Bounds], *, frame: Frame | None = None, registry=None) -> tuple[list[ObjectRecord], dict]:
    """Place objects with deterministic dart throwing and return records plus summary."""
    min_x, min_y, max_x, max_y = map(float, bounds_xy)
    placed: list[ObjectRecord] = []
    requested, by_kind, entries = 0, {}, []
    next_id_by_kind: dict[str, int] = {}
    placement_grid = None
    protected_regions = tuple(protected_regions)
    if frame is None:
        frame = ground.frame if hasattr(ground, "frame") else ground.surface_set.frame
    for spec_index, spec in enumerate(specs):
        kind = str(spec["kind"])
        count = int(spec.get("count", 0))
        hx, hy = spec.get("footprint_half_extent_cm", (0.0, 0.0))
        if isinstance(spec.get("footprint_half_extent_cm"), (int, float)):
            hx = hy = float(spec["footprint_half_extent_cm"])
        hx, hy = float(hx), float(hy)
        spacing = float(spec.get("min_spacing_cm", 0.0))
        if count >= 200 and spacing > 0 and (placement_grid is None or placement_grid.cell_cm != spacing):
            placement_grid = _PlacementGrid(spacing)
            for old in placed:
                placement_grid.add(old)
        max_slope = float(_tolerance(kind, spec).max_slope_deg)
        min_height = float(spec.get("min_height_cm", float("-inf")))
        max_height = float(spec.get("max_height_cm", float("inf")))
        water_margin = float(spec.get("min_water_margin_cm", 0.0))
        height_cm = float(spec.get("height_cm", 0.0))
        requested += count
        by_kind.setdefault(kind, {"requested": 0, "placed": 0})["requested"] += count
        attempts = max(100, count * 200)
        accepted = 0
        next_id_by_kind.setdefault(kind, 0)
        for attempt in range(attempts):
            if accepted >= count:
                break
            h1 = _hash_value(seed + spec_index * 0x51ED270B + attempt * 2, seed)
            h2 = _hash_value(seed + spec_index * 0x51ED270B + attempt * 2 + 1, seed ^ 0xA5A5A5A5)
            # Ground queries are defined on the configured integer local grid.
            min_u, min_v = map(round, frame.world_to_local(min_x, min_y))
            max_u, max_v = map(round, frame.world_to_local(max_x, max_y))
            u = min_u + h1 % max(1, max_u - min_u + 1)
            v = min_v + h2 % max(1, max_v - min_v + 1)
            x, y = frame.local_to_world(u, v)
            if x - hx < min_x or x + hx > max_x or y - hy < min_y or y + hy > max_y:
                continue
            try:
                surface = (max(registry.query(x, y, standable_only=True), key=lambda item: item.height_cm)
                           if registry is not None else ground.query_at(x, y)[0])
            except (IndexError, ValueError):
                continue
            if not min_height <= surface.height_cm <= max_height:
                continue
            if surface.height_cm < sea_level_cm + water_margin:
                continue
            if len(placed) < 200 or spacing <= 0:
                too_close = _linear_spacing_reject(placed, x, y, spacing)
            else:
                too_close = placement_grid.spacing_reject(x, y, spacing)
            if too_close:
                continue
            next_id_by_kind[kind] += 1
            record = ObjectRecord(f"{kind}-{next_id_by_kind[kind]:04d}", kind, (x, y, surface.height_cm),
                                  (0.0, 0.0, 0.0), (1.0, 1.0, 1.0),
                                  footprint_half_extent_cm=(hx, hy), height_cm=height_cm)
            tolerance = _tolerance(kind, spec)
            contact = (check_object_on_registry(record, registry, tolerance, sea_level_cm, 100.0)
                       if registry is not None else check_object_on_ground(record, ground, tolerance, sea_level_cm))
            if contact or check_protected(record, protected_regions):
                continue
            placed.append(record)
            if placement_grid is not None and placement_grid.cell_cm == spacing:
                placement_grid.add(record)
            entries.append({"id": record.id, "surface_source": getattr(surface, "source", "heightmap_ground")})
            accepted += 1
        by_kind[kind]["placed"] += accepted
    summary = {"requested": requested, "placed": len(placed), "by_kind": by_kind, "entries": entries,
               "unplaced": requested - len(placed), "attempt_budget": "fixed per object"}
    return placed, summary

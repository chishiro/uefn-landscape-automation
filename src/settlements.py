"""Opt-in deterministic settlement placement."""
from __future__ import annotations
import math
from dataclasses import replace
from placement import place_objects
from world_model import Bounds


def place_settlement(ground, center_xy, radius_cm, house_count, seed, sea_level_cm, protected_regions, min_spacing_cm):
    cx, cy = map(float, center_xy); radius = float(radius_cm)
    bounds = (cx - radius, cy - radius, cx + radius, cy + radius)
    class DiscGround:
        def query_at(self, x, y):
            if math.hypot(x - cx, y - cy) > radius: return []
            return ground.query_at(x, y)
        surface_set = ground.surface_set
    records, summary = place_objects(DiscGround(), [{"kind": "building", "count": int(house_count),
        "min_spacing_cm": min_spacing_cm, "max_slope_deg": 10}], seed, bounds, sea_level_cm,
        protected_regions, frame=ground.surface_set.frame)
    records = [replace(record, id=f"settlement-building-{index:04d}") for index, record in enumerate(records, 1)]
    return records, {"requested": int(house_count), "placed": len(records)}

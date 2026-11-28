"""Pure arithmetic planning for slope-aware building foundations."""

from dataclasses import dataclass
import math
from typing import Callable

from constraints import footprint_samples


@dataclass(frozen=True)
class FoundationPlan:
    kind: str
    top_height_cm: float
    depth_cm: float
    walls: list[tuple[str, float, float]]


def foundation_plan(record, ground_height_at: Callable[[float, float], float],
                    step_cm: float, max_slope_deg: float) -> FoundationPlan:
    """Plan a foundation from sampled ground heights.

    The minimum foundation depth is one centimetre.  A retaining wall is
    planned for each footprint side whose lower edge is downhill when the
    sampled slope exceeds ``max_slope_deg``; wall height is the drop from the
    foundation top to that side's lower sampled ground height.
    """
    points = footprint_samples(record, step_cm)
    heights = [float(ground_height_at(x, y)) for x, y in points]
    top = max(heights)
    drop = top - min(heights)
    if drop == 0:
        return FoundationPlan("none", top, 0.0, [])
    hx, hy = record.footprint_half_extent_cm
    x, y, _ = record.position_cm
    side_points = {
        "north": [(px, py, h) for (px, py), h in zip(points, heights) if py >= y + hy * .9],
        "south": [(px, py, h) for (px, py), h in zip(points, heights) if py <= y - hy * .9],
        "east": [(px, py, h) for (px, py), h in zip(points, heights) if px >= x + hx * .9],
        "west": [(px, py, h) for (px, py), h in zip(points, heights) if px <= x - hx * .9],
    }
    horizontal = max(hx * 2, hy * 2, 1.0)
    slope = math.degrees(math.atan2(drop, horizontal))
    walls = []
    if slope > max_slope_deg:
        for side, samples in side_points.items():
            if samples:
                low = min(item[2] for item in samples)
                if top > low:
                    length = (2 * hx) if side in ("north", "south") else (2 * hy)
                    walls.append((side, float(length), float(top - low)))
    return FoundationPlan("foundation", top, drop + 1.0, walls)

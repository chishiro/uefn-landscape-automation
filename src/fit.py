"""Bounded ground fitting and XY collision resolution."""

from typing import Callable, Iterable, Mapping

from constraints import footprint_samples
from world_model import ObjectRecord


def best_fit_base_height(record: ObjectRecord, ground_height_at: Callable[[float, float], float],
                         tolerance, step_cm: float) -> dict:
    """Find the best bounded base height for footprint contact."""
    if step_cm <= 0:
        raise ValueError("step_cm must be positive")
    points = footprint_samples(record, step_cm)
    heights = [float(ground_height_at(x, y)) for x, y in points]
    low, high = min(heights), max(heights)
    candidates = {low, high, *heights}
    value = low
    while value <= high:
        candidates.add(value)
        value += step_cm
    candidates.update(max(low, min(high, height - tolerance.max_penetration_cm))
                      for height in heights)
    candidates.update(max(low, min(high, height + tolerance.max_float_cm))
                      for height in heights)

    def measure(base):
        penetration = [max(0.0, height - base) for height in heights]
        floating = [max(0.0, base - height) for height in heights]
        contact = sum(p <= tolerance.max_penetration_cm and f <= tolerance.max_float_cm
                      for p, f in zip(penetration, floating)) / len(heights)
        return max(penetration), max(floating), contact

    measured = [(measure(base), base) for base in candidates]
    feasible = [item for item in measured if item[0][2] >= tolerance.min_contact_ratio]
    pool = feasible or measured
    (_, base) = min(pool, key=lambda item: (max(item[0][0], item[0][1]),
                                             item[0][0], item[0][1], item[1]))
    penetration, floating, contact = measure(base)
    return {"base_height_cm": base, "max_penetration_cm": penetration,
            "max_float_cm": floating, "contact_ratio": contact,
            "feasible": contact >= tolerance.min_contact_ratio}


def _overlap(first, second):
    a = first.bounds_xy()
    b = second.bounds_xy()
    return min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])


def resolve_collisions_xy(records: Iterable[ObjectRecord], tolerance_by_id: Mapping[str, object] | None,
                          max_iterations: int = 50, step_cm: float = 0.0) -> dict:
    """Move movable objects apart in bounded iterations without mutating inputs."""
    if max_iterations < 0 or step_cm < 0:
        raise ValueError("max_iterations and step_cm must be non-negative")
    current = list(records)
    iterations = 0
    unresolved = []
    while iterations < max_iterations:
        overlaps = []
        for index, first in enumerate(current):
            for second in current[index + 1:]:
                x_overlap, y_overlap = _overlap(first, second)
                if x_overlap > 0 and y_overlap > 0:
                    overlaps.append((index, second, first, x_overlap, y_overlap))
        if not overlaps:
            return {"records": current, "iterations": iterations, "unresolved_ids": [], "resolved": True}
        index, other, first, x_overlap, y_overlap = overlaps[0]
        movable = [item for item in (first, other) if not item.fixed and not item.protected]
        if not movable:
            iterations += 1
            continue
        target = min(movable, key=lambda item: current.index(item) if item in current else 0)
        direction = 1 if current.index(target) > index else -1
        axis = 0 if x_overlap <= y_overlap else 1
        distance = (x_overlap if axis == 0 else y_overlap) + step_cm
        position = list(target.position_cm)
        position[axis] += direction * distance
        current[current.index(target)] = ObjectRecord(
            target.id, target.kind, tuple(position), target.rotation_deg, target.scale,
            target.pivot_offset_cm, target.footprint_half_extent_cm, target.fixed,
            target.depends_on, target.protected, target.height_cm)
        iterations += 1
    for index, first in enumerate(current):
        for second in current[index + 1:]:
            x_overlap, y_overlap = _overlap(first, second)
            if x_overlap > 0 and y_overlap > 0:
                unresolved.extend((first.id, second.id))
    unresolved = list(dict.fromkeys(unresolved))
    return {"records": current, "iterations": iterations, "unresolved_ids": unresolved,
            "resolved": not unresolved}

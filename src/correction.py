"""Pure correction helpers for the Phase 3 spatial constraint engine."""

from dataclasses import dataclass
from typing import Iterable, Mapping

from constraints import Tolerance, check_object_on_ground, check_object_on_registry, check_protected, validate_world
from surface_query import HeightmapGround
from world_model import Bounds, ObjectRecord


@dataclass(frozen=True)
class CorrectionResult:
    record: ObjectRecord
    action: str
    before_violations: tuple
    after_violations: tuple
    detail: str


def _copy_at_z(record: ObjectRecord, z: float) -> ObjectRecord:
    return ObjectRecord(record.id, record.kind, (record.position_cm[0], record.position_cm[1], z),
                        record.rotation_deg, record.scale, record.pivot_offset_cm,
                        record.footprint_half_extent_cm, record.fixed, record.depends_on, record.protected,
                        record.height_cm, record.contact_bottom_offset_cm)


def snap_to_ground(record: ObjectRecord, ground, tolerance: Tolerance,
                   sea_level_cm: float = 0.0) -> CorrectionResult:
    before = tuple(check_object_on_ground(record, ground, tolerance, sea_level_cm))
    if record.fixed:
        return CorrectionResult(record, "unresolved" if before else "none", before, before,
                                "fixed object was not moved" if before else "already valid")
    points = []
    from constraints import footprint_samples
    for x, y in footprint_samples(record, 100.0):
        surfaces = ground.query_at(x, y)
        if surfaces:
            points.append(surfaces[0].height_cm)
    if not points:
        return CorrectionResult(record, "unresolved", before, before, "no ground under footprint")
    target = round(sum(points) / len(points))
    contact_offset = (record.contact_bottom_offset_cm
                      if record.contact_bottom_offset_cm is not None
                      else record.pivot_offset_cm[2])
    moved = _copy_at_z(record, target - contact_offset)
    after = tuple(check_object_on_ground(moved, ground, tolerance, sea_level_cm))
    action = "moved" if moved != record else "none"
    return CorrectionResult(moved, action, before, after, "base snapped to mean ground height")


def correct_object(record: ObjectRecord, ground, tolerance: Tolerance, sea_level_cm: float,
                   protected_regions: Iterable[Bounds], allow_flatten: bool,
                   allow_lower: bool | None = None, allow_raise: bool = False) -> CorrectionResult:
    protected_regions = tuple(protected_regions)
    before = tuple(check_object_on_ground(record, ground, tolerance, sea_level_cm)) + tuple(check_protected(record, protected_regions))
    if record.fixed or record.protected:
        return CorrectionResult(record, "unresolved" if before else "none", before, before, "protected or fixed object was not moved")
    result = snap_to_ground(record, ground, tolerance, sea_level_cm)
    after = tuple(check_object_on_ground(result.record, ground, tolerance, sea_level_cm)) + tuple(check_protected(result.record, protected_regions))
    if allow_flatten and any(v.kind == "slope" for v in after):
        from constraints import footprint_samples
        frame = ground.frame
        ox, oy = frame.origin_xy_cm
        samples = [list(row) for row in ground.samples]
        points = footprint_samples(result.record, frame.unit_cm)
        cells = [(round((x - ox) / frame.unit_cm), round((y - oy) / frame.unit_cm)) for x, y in points]
        heights = [ground.query_at(x, y)[0].height_cm for x, y in points if ground.query_at(x, y)]
        if heights:
            target = round(sum(heights) / len(heights))
            transform = ground.transform
            hx, hy = result.record.footprint_half_extent_cm
            directions = {"raise" if target > height else "lower"
                          for height in heights if target != height}
            lower_allowed = allow_flatten if allow_lower is None else allow_lower
            raise_allowed = allow_raise or allow_lower is None
            blocked = [direction for direction in ("lower", "raise")
                       if direction in directions and not ({"lower": lower_allowed,
                                                            "raise": raise_allowed}[direction])]
            if raise_allowed and "raise" in directions:
                blocked = [direction for direction in blocked if direction != "lower"]
            if blocked:
                return CorrectionResult(result.record, "unresolved", before, after,
                                        "; ".join(f"terrain {direction + 'ing' if direction != 'raise' else 'raising'} not allowed"
                                                   for direction in blocked))
            direction = ("both" if allow_lower is None and directions == {"lower", "raise"}
                         else "raise" if "raise" in directions and raise_allowed else "lower")
            flattened = flatten_footprint(samples, (ox, oy), result.record.position_cm[:2],
                                           (hx + frame.unit_cm, hy + frame.unit_cm), frame.unit_cm,
                                           target, transform, kind=result.record.kind, allow_flatten=True,
                                           terrain_direction=direction)
            ground.set_samples(flattened)
            flat_after = tuple(check_object_on_ground(result.record, ground, tolerance, sea_level_cm)) + tuple(check_protected(result.record, protected_regions))
            if not flat_after:
                return CorrectionResult(result.record, "flattened", before, flat_after, "footprint flattened and slope rechecked")
            after = flat_after
    if after:
        return CorrectionResult(result.record, "unresolved", before, after,
                                "; ".join(v.detail for v in after))
    return CorrectionResult(result.record, result.action, before, after, result.detail)


def flatten_footprint(samples: list[list[int]], origin_xy: tuple[float, float],
                      position_xy: tuple[float, float], radius: tuple[float, float], unit: float,
                      target_height_cm: float, transform: Mapping[str, object] | None = None,
                      *, kind: str = "tree", allow_flatten: bool = False,
                      terrain_direction: str | None = None) -> list[list[int]]:
    """Return a copied sample grid with the footprint lowered to a target height."""
    result = [list(row) for row in samples]
    transform = transform or {"scale_z_cm": 128.0, "location_z_cm": 0.0}
    scale_z = float(transform["scale_z_cm"] if "scale_z_cm" in transform else transform["scale_xyz_cm"][2])
    location_z = float(transform.get("location_z_cm", 0.0))
    value = max(0, min(65535, int(round(32768 + (target_height_cm - location_z) * 128 / scale_z))))
    hx, hy = radius
    ox, oy = origin_xy
    px, py = position_xy
    for row in range(len(result)):
        for column in range(len(result[row])):
            x, y = ox + column * unit, oy + row * unit
            if abs(x - px) <= hx and abs(y - py) <= hy:
                if kind == "building" and allow_flatten:
                    if terrain_direction == "raise":
                        result[row][column] = max(result[row][column], value)
                    elif terrain_direction == "lower":
                        result[row][column] = min(result[row][column], value)
                    elif terrain_direction == "both":
                        result[row][column] = value
                    else:
                        result[row][column] = value
                else:
                    result[row][column] = min(result[row][column], value)
    return result


def correct_world(records: Iterable[ObjectRecord], samples: list[list[int]], transform: Mapping[str, object],
                  frame, sea_level_cm: float, tolerance_by_id: Mapping[str, Tolerance],
                  protected_regions: Iterable[Bounds], allow_flatten: bool = False, registry=None,
                  allow_lower: bool | None = None, allow_raise: bool = False) -> dict:
    records = list(records)
    ground = HeightmapGround(samples, transform, frame)
    before = validate_world(records, ground, sea_level_cm, protected_regions, registry=registry)
    results = [correct_object(record, ground, tolerance_by_id.get(record.id, Tolerance()),
                              sea_level_cm, protected_regions, allow_flatten, allow_lower, allow_raise) for record in records]
    corrected = [result.record for result in results]
    after = validate_world(corrected, ground, sea_level_cm, protected_regions, registry=registry)
    actions = {result.record.id: result.action for result in results}
    counts = {action: sum(value == action for value in actions.values())
              for action in ("none", "moved", "flattened", "unresolved")}
    unresolved = [result.record.id for result in results if result.action == "unresolved"]
    return {"actions": actions, "count": counts, "before": before, "after": after,
            "records": corrected,
            "unresolved": unresolved, "passed": after["passed"] and not unresolved}

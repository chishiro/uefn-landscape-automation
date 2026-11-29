"""Bounded correction and re-validation loop."""

from dataclasses import dataclass
from typing import Iterable, Mapping

from constraints import check_collisions, check_object_on_ground, check_object_on_registry, check_protected, Tolerance
from correction import correct_object
from fit import resolve_collisions_xy


@dataclass(frozen=True)
class RevalidateResult:
    passed: bool
    rounds: int
    records: list
    unresolved: list[dict]


def _violations(records, ground, tolerance_by_id, sea_level_cm, protected_regions, registry=None):
    result = {record.id: [] for record in records}
    for record in records:
        tolerance = tolerance_by_id.get(record.id, Tolerance())
        result[record.id].extend(check_object_on_registry(record, registry, tolerance, sea_level_cm, 100.0) if registry is not None
                                 else check_object_on_ground(record, ground, tolerance, sea_level_cm))
        result[record.id].extend(check_protected(record, protected_regions))
    for violation in check_collisions(records):
        result[violation.object_id].append(violation)
    return result


def revalidate_loop(records: Iterable, ground, tolerance_by_id: Mapping[str, Tolerance],
                    sea_level_cm: float, protected_regions: Iterable, max_rounds: int = 5, registry=None) -> RevalidateResult:
    """Correct movable ground violations and collisions until stable or bounded."""
    if max_rounds < 0:
        raise ValueError("max_rounds must be non-negative")
    current = list(records)
    protected_regions = tuple(protected_regions)
    initial = _violations(current, ground, tolerance_by_id, sea_level_cm, protected_regions, registry)
    if not any(initial.values()):
        return RevalidateResult(True, 0, current, [])
    for round_number in range(1, max_rounds + 1):
        before = current
        violations = _violations(current, ground, tolerance_by_id, sea_level_cm, protected_regions, registry)
        changed = False
        for index, record in enumerate(current):
            relevant = [v for v in violations[record.id] if v.kind in ("penetration", "float", "slope", "submersion")]
            if relevant and not record.fixed and not record.protected:
                corrected = correct_object(record, ground, tolerance_by_id.get(record.id, Tolerance()),
                                           sea_level_cm, protected_regions, False)
                current[index] = corrected.record
                changed |= corrected.record != record
        collision_result = resolve_collisions_xy(current, tolerance_by_id)
        current = collision_result["records"]
        changed |= current != before
        final = _violations(current, ground, tolerance_by_id, sea_level_cm, protected_regions, registry)
        if not any(final.values()):
            return RevalidateResult(True, round_number, current, [])
        if not changed:
            reason = "stalled"
            break
    else:
        final = _violations(current, ground, tolerance_by_id, sea_level_cm, protected_regions, registry)
        reason = "round limit"
    unresolved = []
    for record_id, violations in final.items():
        if violations:
            record = next(item for item in current if item.id == record_id)
            if record.fixed:
                why = "fixed"
            elif record.protected:
                why = "protected"
            else:
                why = reason
            unresolved.append({"id": record_id, "reason": why})
    return RevalidateResult(False, min(max_rounds, round_number), current, unresolved)

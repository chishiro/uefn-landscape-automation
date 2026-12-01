"""Deterministic, offline plans for bounded PCG placement regeneration.

A placement is affected when its cell (represented by its XY point) intersects
the changed region or a dependency region supplied by the caller.  A feature
dependency therefore causes regeneration even when the placement is outside
the directly changed region.  Manual placements are protected: they are
reported as conflicts and are never regenerated.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from pcg_bridge import BridgeRegion, OwnershipTag, classify_ownership, plan_overwrite_allowed
from ownership import normalize_ownership


def _point(placement: Any) -> tuple[float, float]:
    if isinstance(placement, Mapping):
        return float(placement["x_cm"]), float(placement["y_cm"])
    return float(placement.x_cm), float(placement.y_cm)


def _stable_id(placement: Any) -> str:
    value = placement.get("stable_id") if isinstance(placement, Mapping) else placement.stable_id
    return str(value)


def _owner(placement: Any) -> OwnershipTag:
    if isinstance(placement, dict) and 'owner' in placement and 'managed_by' in placement:
        try:
            if normalize_ownership(placement['owner']) is not normalize_ownership(placement['managed_by']): return None
        except ValueError: return None
    if isinstance(placement, Mapping):
        marker = placement.get("owner")
        if isinstance(marker, OwnershipTag):
            return marker
        if isinstance(marker, str):
            try:
                return OwnershipTag[marker]
            except KeyError:
                try:
                    return OwnershipTag(marker)
                except ValueError:
                    pass
        return normalize_ownership(dict(placement))
    return OwnershipTag.PCG_GENERATED


def _contains(region: BridgeRegion, x: float, y: float) -> bool:
    return region.min_x_cm <= x <= region.max_x_cm and region.min_y_cm <= y <= region.max_y_cm


def _entry(placement: Any, reason: str, include_coordinates: bool = False) -> dict[str, Any]:
    entry: dict[str, Any] = {"stable_id": _stable_id(placement), "reason": reason}
    if include_coordinates:
        entry["x_cm"], entry["y_cm"] = _point(placement)
    return entry


def _change_kind(placement: Any) -> str | None:
    if not isinstance(placement, Mapping):
        return None
    value = placement.get("change", placement.get("status", placement.get("operation")))
    if isinstance(value, str) and value.lower() in {"added", "updated", "removed"}:
        return value.lower()
    if placement.get("removed") is True:
        return "removed"
    return None


def plan_incremental_regeneration(
    changed_region: BridgeRegion | None,
    placements: Sequence[Any],
    dependency_regions: Sequence[BridgeRegion] | None,
    revision: int,
    expected_revision: int,
    include_coordinates: bool = False,
) -> dict[str, Any]:
    """Return a compact deterministic regeneration plan for the revision."""
    if revision != expected_revision:
        raise ValueError("expected revision does not match current revision")
    dependencies = tuple(dependency_regions or ())
    regenerate: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    retained = 0
    change_counts = {"added": 0, "updated": 0, "removed": 0}
    for placement in placements:
        kind = _change_kind(placement)
        if kind is not None:
            change_counts[kind] += 1
        x, y = _point(placement)
        reasons = []
        if changed_region is not None and _contains(changed_region, x, y):
            reasons.append("changed_region")
        if any(_contains(region, x, y) for region in dependencies):
            reasons.append("dependency_region")
        if not reasons:
            retained += 1
            continue
        try:
            owner = _owner(placement)
        except ValueError:
            owner = None
        if owner is None or owner is OwnershipTag.USER_MANUAL or not plan_overwrite_allowed(owner):
            conflicts.append(_entry(placement, "manual_or_protected_ownership", include_coordinates))
        else:
            regenerate.append(_entry(placement, "+".join(reasons), include_coordinates))
    regenerate.sort(key=lambda item: item["stable_id"])
    conflicts.sort(key=lambda item: item["stable_id"])
    conflict_count = len(conflicts)
    regenerate_count = len(regenerate)
    return {
        "revision": revision,
        "regenerated_count": regenerate_count,
        "retained_count": retained,
        "conflicted_count": conflict_count,
        "added_count": change_counts["added"],
        "updated_count": change_counts["updated"],
        "removed_count": change_counts["removed"],
        "regenerate": regenerate[:20],
        "regenerate_omitted": max(0, regenerate_count - 20),
        "conflict_count": conflict_count,
        "conflicts": conflicts[:20],
        "conflicts_omitted": max(0, conflict_count - 20),
    }

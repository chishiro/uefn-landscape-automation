"""Dry-run, ownership-safe asset replacement planning."""
from __future__ import annotations

from pcg_bridge import OwnershipTag, classify_ownership
from ownership import normalize_ownership


def _entry(catalog, asset_id):
    return catalog.get(asset_id) if hasattr(catalog, "get") else catalog[asset_id]


def _field(entry, name):
    value = getattr(entry, name, None)
    if value is None and isinstance(entry, dict): value = entry.get(name)
    return value.value if name == "collision" and hasattr(value, "value") else value


def plan_replacement(placements, old_asset_id, new_asset_id, catalog, ground_height_fn, revision, expected_revision):
    if revision != expected_revision: raise ValueError("revision does not match expected_revision")
    new = _entry(catalog, new_asset_id) if new_asset_id in catalog else None
    changes, conflicts = [], []
    for placement in placements:
        if placement.get("asset_id") != old_asset_id: continue
        try: owner = normalize_ownership(placement)
        except ValueError: owner = OwnershipTag.USER_MANUAL
        if owner is OwnershipTag.USER_MANUAL:
            conflicts.append({"stable_id": placement.get("stable_id"), "reason": "USER_MANUAL owner"}); continue
        if placement.get("owner") in ("USER_MANUAL", "unknown"):
            conflicts.append({"stable_id": placement.get("stable_id"), "reason": "unknown or USER_MANUAL owner"}); continue
        if new is None or any(_field(new, field) is None for field in ("pivot_cm", "dimensions_cm", "collision")):
            raise ValueError("missing catalog metadata for new asset")
        change = dict(placement)
        change.update({"asset_id": new_asset_id, "z_cm": ground_height_fn(placement["x_cm"], placement["y_cm"]), "pivot_cm": _field(new, "pivot_cm"), "dimensions_cm": _field(new, "dimensions_cm"), "collision": _field(new, "collision"), "ownership": placement.get("ownership", placement.get("managed_by"))})
        changes.append(change)
    return {"counts": {"matched": len(changes) + len(conflicts), "changed": len(changes), "conflicts": len(conflicts), "rejected": len(conflicts)}, "changes": changes, "conflicts": conflicts, "dry_run": True}

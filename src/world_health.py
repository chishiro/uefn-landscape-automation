"""Compact, offline world health checks for Phase 35."""
from __future__ import annotations

from pcg_plan import Placement, validate_plan_safety
from perf_budget import ChunkSpec, LodTier, check_budget


def _cap(items):
    values = list(items)
    return {"count": len(values), "items": values[:20]}


def _budget(value):
    value = value or {}
    tiers = [LodTier(x["name"], x["max_distance_cm"], x["instance_multiplier"])
             for x in value.get("tiers", [{"name": "near", "max_distance_cm": 1000000, "instance_multiplier": 1.0}])]
    return check_budget(value.get("objects", []), ChunkSpec(value.get("chunk_size_cm", 10000)),
                        tuple(value.get("viewpoint_xy", [0, 0])), tiers,
                        value.get("max_objects_per_chunk", 100000), value.get("max_memory_bytes_estimate", 10**9))


def world_health_check(terrain_state, config, placements, budget):
    config = config or {}
    catalog = config.get("assets", config.get("catalog", {}))
    if isinstance(catalog, list): catalog = {item["asset_id"]: item for item in catalog}
    unavailable = []
    references = [p.get("asset_id") for p in placements if p.get("asset_id") not in catalog]
    if "assets" not in config and "catalog" not in config:
        unavailable.append("references: assets/catalog section absent")
    state = terrain_state or {}; stale = []
    if state.get("derived_stale"):
        stale.extend(state["derived_stale"] if isinstance(state["derived_stale"], list) else ["derived_stale"])
    if state.get("features_revision", 0) > state.get("generated_features_revision", 0): stale.append("features_revision")
    safe = validate_plan_safety([Placement(p.get("stable_id", ""), p.get("x_cm", 0), p.get("y_cm", 0), p.get("asset_id", ""), p.get("preset_id", ""), p.get("min_spacing_cm", 0)) for p in placements], placements)
    constraints = [] if safe else ["pcg_plan_safety"]
    checked = _budget(budget)
    sections = {
        "references": {"status": "fail" if references else "ok", **_cap(references)},
        "derived_data": {"status": "fail" if stale else "ok", **_cap(stale)},
        "constraints": {"status": "fail" if constraints else "ok", **_cap(constraints)},
        "performance_budget": {"status": "fail" if checked["verdict"] != "pass" else "ok", "verdict": checked["verdict"], "reasons": checked["reasons"][:20]},
    }
    errors = []
    if references: errors.append(f"missing asset references: {references[:20]}")
    if stale: errors.append(f"stale derived data: {stale[:20]}")
    if constraints: errors.extend(constraints)
    if checked["verdict"] != "pass": errors.extend(checked["reasons"])
    errors_count = len(errors)
    errors = errors[:20]
    return {"status": "fail" if errors else "pass", "errors": errors, "errors_count": errors_count,
            "warnings": [], "warnings_count": 0,
            "estimates": {"performance_budget": {"label": "estimate-only", **checked}},
            "unavailable": unavailable, "unavailable_count": len(unavailable), "sections": sections,
            "verification": "offline_only"}

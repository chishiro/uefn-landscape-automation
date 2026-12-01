"""Compact, safe dispatch for the supported offline agent operations."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any
import json
from pathlib import Path

import agent_api
import batch_edit


def _phase35_request(payload: dict[str, Any]) -> dict[str, Any]:
    request = payload.get("request", payload)
    if not isinstance(request, dict):
        raise ValueError("request must be an object")
    return request


def phase35_audit(payload: dict[str, Any]) -> dict[str, Any]:
    from world_audit import audit_diff
    request = _phase35_request(payload)
    return audit_diff(request["diff"], request.get("limits"), request.get("protected_regions"), request.get("owners"), request.get("revision"), request.get("expected_revision"))


def phase35_suitability(payload: dict[str, Any]) -> dict[str, Any]:
    from terrain_suitability import rank_regions
    return rank_regions(**_phase35_request(payload))


def phase35_seam(payload: dict[str, Any]) -> dict[str, Any]:
    from seam_check import check_seams
    return check_seams(**_phase35_request(payload))


def phase35_seed_search(payload: dict[str, Any]) -> dict[str, Any]:
    from seed_search import search_seeds
    from terrain_generator import generate_heightmap
    request = _phase35_request(payload)
    spec = request.get("generator", {})
    def generate(seed):
        return generate_heightmap(spec["width"], spec["height"], seed, spec["terrain"], spec.get("params"))
    threshold = request.get("condition", {}).get("min_max_height")
    def predicate(value):
        maximum = max(map(max, value))
        return {"passed": threshold is None or maximum >= threshold, "metrics": {"max_height": maximum}}
    return search_seeds(generate, request["seeds"], predicate, request["max_evaluations"], request["max_seconds"], request["top_n"])


def phase35_health(payload: dict[str, Any]) -> dict[str, Any]:
    from world_health import world_health_check
    request = _phase35_request(payload)
    return world_health_check(request.get("terrain_state", {}), request, request.get("placements", []), request.get("budget", {}))


def phase35_replace_asset(payload: dict[str, Any], dry_run: bool = True) -> dict[str, Any]:
    from asset_replacement import plan_replacement
    request = _phase35_request(payload)
    result = plan_replacement(request["placements"], request["old_asset_id"], request["new_asset_id"], request["catalog"],
                              lambda x, y: request.get("ground_height_cm", 0), request.get("revision"), request.get("expected_revision"))
    result["dry_run"] = dry_run
    return result


def phase35_incremental_pcg(payload: dict[str, Any], dry_run: bool = True) -> dict[str, Any]:
    from incremental_pcg import plan_incremental_regeneration
    from pcg_bridge import BridgeRegion
    request = _phase35_request(payload)
    def region(value):
        return None if value is None else BridgeRegion(*(value[key] for key in ("min_x_cm", "min_y_cm", "max_x_cm", "max_y_cm")))
    result = plan_incremental_regeneration(region(request.get("changed_region")), request["placements"],
                                           [region(item) for item in request.get("dependency_regions", [])],
                                           request["revision"], request["expected_revision"])
    result["dry_run"] = dry_run
    return result


WRITE_OPERATIONS = frozenset({"apply_batch", "undo", "redo", "phase35_replace_asset", "phase35_incremental_pcg"})


def _world(payload: dict[str, Any]):
    return agent_api.load_world_cached(payload["build_dir"])


def describe_world(payload: dict[str, Any]) -> dict[str, Any]:
    world = _world(payload)
    result = agent_api.get_bounds(world)
    result["object_count"] = len(world.objects)
    result["feature_count"] = len(getattr(world, "features", []))
    return result


def _query(payload: dict[str, Any]) -> dict[str, Any]:
    world = _world(payload)
    op = payload.get("query", payload.get("op", "get_bounds"))
    if op == "get_bounds":
        return agent_api.get_bounds(world)
    if op == "get_region_summary":
        return agent_api.get_region_summary(world, payload["bounds"])
    if op == "get_objects_in_bounds":
        return agent_api.get_objects_in_bounds(world, payload["bounds"], min(payload.get("limit", 100), 100))
    if op in {"get_height", "get_slope", "get_normal"}:
        return getattr(agent_api, op)(world, payload["x_cm"], payload["y_cm"])
    if op == "find_nearest_object":
        return agent_api.find_nearest_object(world, payload["x_cm"], payload["y_cm"], payload.get("kind"))
    raise ValueError(f"unsupported query operation: {op}")


def plan_edit(payload: dict[str, Any]) -> dict[str, Any]:
    return batch_edit.execute_batch(payload["build_dir"], payload["request"], dry_run=True)


def apply_batch(payload: dict[str, Any], dry_run: bool = True) -> dict[str, Any]:
    return batch_edit.execute_batch(payload["build_dir"], payload["request"], dry_run=dry_run)


def validate(payload: dict[str, Any]) -> dict[str, Any]:
    world = _world(payload)
    return agent_api.validate_world_summary(world, payload.get("sea_level_cm", getattr(world, "_sea_level", 0)), payload.get("protected_regions", []))


def undo(payload: dict[str, Any]) -> dict[str, Any]:
    return batch_edit.undo_batch(payload["build_dir"], payload.get("revision"))


def redo(payload: dict[str, Any]) -> dict[str, Any]:
    return batch_edit.redo_batch(payload["build_dir"], payload.get("revision"))


def export_summary(payload: dict[str, Any]) -> dict[str, Any]:
    return describe_world(payload)


AGENT_OPERATIONS: dict[str, Callable[..., dict[str, Any]]] = {
    "describe_world": describe_world,
    "plan_edit": plan_edit,
    "apply_batch": apply_batch,
    "validate": validate,
    "undo": undo,
    "redo": redo,
    "export_summary": export_summary,
    "phase35_audit": phase35_audit,
    "phase35_suitability": phase35_suitability,
    "phase35_seam": phase35_seam,
    "phase35_seed_search": phase35_seed_search,
    "phase35_health": phase35_health,
    "phase35_replace_asset": phase35_replace_asset,
    "phase35_incremental_pcg": phase35_incremental_pcg,
}


def run_operation(name: str, payload: dict[str, Any], dry_run: bool = True) -> dict[str, Any]:
    if name not in AGENT_OPERATIONS:
        raise ValueError(f"unknown agent operation: {name}")
    if name in {"phase35_replace_asset", "phase35_incremental_pcg"} and not dry_run:
        raise ValueError("phase35 apply is CLI-only; run the CLI with --apply")
    if name.startswith("phase35_") and "request" not in payload:
        return {"status": "dry_run", "operation": name}
    if name in WRITE_OPERATIONS and ("revision" not in payload or payload["revision"] is None):
        raise ValueError(f"{name} requires revision")
    if name in WRITE_OPERATIONS:
        if name.startswith("phase35_"):
            current = payload.get("revision")
            expected = payload.get("expected_revision", current)
            if current is None or expected != current:
                raise ValueError("revision does not match current revision")
        else:
            revision_path = Path(payload["build_dir"]) / "revision.json"
            current = json.loads(revision_path.read_text()).get("revision", 0) if revision_path.exists() else 0
            expected = payload["revision"]
        if payload["revision"] != current:
            raise ValueError("revision does not match current revision")
    if name in WRITE_OPERATIONS and dry_run and not name.startswith("phase35_"):
        if name == "apply_batch":
            request = dict(payload["request"])
            request["expected_revision"] = payload["revision"]
            return apply_batch({**payload, "request": request}, dry_run=True)
        return {"status": "dry_run", "operation": name, "revision": payload["revision"]}
    if name == "apply_batch":
        request = dict(payload["request"])
        request["expected_revision"] = payload["revision"]
        return apply_batch({**payload, "request": request}, dry_run=False)
    return AGENT_OPERATIONS[name](payload)

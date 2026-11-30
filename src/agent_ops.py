"""Compact, safe dispatch for the supported offline agent operations."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any
import json
from pathlib import Path

import agent_api
import batch_edit


WRITE_OPERATIONS = frozenset({"apply_batch", "undo", "redo"})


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
    return batch_edit.undo_batch(payload["build_dir"])


def redo(payload: dict[str, Any]) -> dict[str, Any]:
    return batch_edit.redo_batch(payload["build_dir"])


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
}


def run_operation(name: str, payload: dict[str, Any], dry_run: bool = True) -> dict[str, Any]:
    if name not in AGENT_OPERATIONS:
        raise ValueError(f"unknown agent operation: {name}")
    if name in WRITE_OPERATIONS and ("revision" not in payload or payload["revision"] is None):
        raise ValueError(f"{name} requires revision")
    if name in WRITE_OPERATIONS:
        revision_path = Path(payload["build_dir"]) / "revision.json"
        current = json.loads(revision_path.read_text()).get("revision", 0) if revision_path.exists() else 0
        if payload["revision"] != current:
            raise ValueError("revision does not match current revision")
    if name in WRITE_OPERATIONS and dry_run:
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

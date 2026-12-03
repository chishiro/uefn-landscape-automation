"""Offline, in-memory simulation helpers for the MCP contract."""

from dataclasses import dataclass
from enum import Enum
from typing import Any

from pcg_bridge import OwnershipTag
from ownership import can_edit, normalize_ownership, tool_may_change


class DetectionState(Enum):
    DETECTED = "detected"
    FAILED = "failed"
    UNAVAILABLE = "unavailable"
    NOT_PROBED = "not-probed"


@dataclass(frozen=True)
class CapabilityReport:
    capability: str
    state: DetectionState
    evidence: str


class SimulatedMcpClient:
    def __init__(self, scripted_responses: dict[str, Any], entities: list[dict[str, Any]] | None = None):
        self._responses = dict(scripted_responses)
        self._entities = list(entities or [])
        self._probed: set[str] = set()

    def probe(self, capability: str) -> CapabilityReport:
        self._probed.add(capability)
        if capability not in self._responses:
            return CapabilityReport(capability, DetectionState.UNAVAILABLE, "unknown capability")
        response = self._responses[capability]
        if isinstance(response, BaseException):
            return CapabilityReport(capability, DetectionState.FAILED, str(response))
        return CapabilityReport(capability, DetectionState.DETECTED, str(response))

    def status(self, capability: str) -> CapabilityReport:
        if capability not in self._probed:
            return CapabilityReport(capability, DetectionState.NOT_PROBED, "not probed")
        return self.probe(capability)

    def list_entities(self) -> list[dict[str, Any]]:
        return list(self._entities)

    def apply_sync_operations(self, operations: dict[str, Any], *, dry_run: bool = True) -> list[dict[str, Any]]:
        return apply_sync(operations, dry_run=dry_run)

    def read_capability_report(self, capability: str) -> CapabilityReport:
        return self.status(capability)


def _owner(record: dict[str, Any]) -> Any:
    try:
        return normalize_ownership(record)
    except ValueError:
        return None


def plan_sync(local_plan: list[dict[str, Any]], remote_plan: list[dict[str, Any]],
              revision: int | None = None, expected_revision: int | None = None) -> dict[str, Any]:
    if expected_revision is not None and revision != expected_revision:
        raise ValueError("revision does not match expected_revision")
    for source, name in ((local_plan, "local"), (remote_plan, "remote")):
        ids = [item.get("stable_id") for item in source]
        if len(ids) != len(set(ids)):
            raise ValueError(f"duplicate stable_id in {name} plan")
        for item in source:
            try:
                normalize_ownership(item)
            except ValueError as exc:
                if "contradictory" in str(exc):
                    raise ValueError("unknown owner is protected") from None
            if name == "remote" and not can_edit(item) and _owner(item) is not OwnershipTag.USER_MANUAL:
                raise ValueError("unknown owner is protected")
    local = {item["stable_id"]: item for item in local_plan}
    remote = {item["stable_id"]: item for item in remote_plan}
    add = [local[key] for key in sorted(local.keys() - remote.keys())]
    update: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    for key in sorted(local.keys() & remote.keys()):
        if local[key] != remote[key]:
            if not can_edit(remote[key]):
                conflicts.append({"stable_id": key, "reason": "USER_MANUAL remote entry"})
            else:
                update.append({"stable_id": key, "before": remote[key], "after": local[key]})
    remove = [remote[key] for key in sorted(remote.keys() - local.keys())
              if can_edit(remote[key])]
    return {"add": add, "update": update, "remove": remove, "conflicts": conflicts, "dry_run": True}


def validate_sync(result: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    seen: set[str] = set()
    for group in ("add", "update", "remove"):
        for item in result.get(group, []):
            record = item.get("after", item) if isinstance(item, dict) else item
            stable_id = record.get("stable_id")
            if stable_id in seen:
                problems.append(f"duplicate stable_id: {stable_id}")
            seen.add(stable_id)
    return problems


def apply_sync(result: dict[str, Any], dry_run: bool = True) -> list[dict[str, Any]]:
    if result.get("conflicts"):
        raise ValueError("cannot apply a sync containing conflicts")
    for item in result.get('update', []):
        if not can_edit(item.get('before', {})):
            raise ValueError('cannot update manual or protected content')
    problems = validate_sync(result)
    if problems:
        raise ValueError("; ".join(problems))
    if any(not can_edit(item, action='remove') for item in result.get("remove", [])):
        raise ValueError("cannot remove protected or unknown-owner content")
    changes: list[dict[str, Any]] = []
    for group in ("add", "update", "remove"):
        for item in result.get(group, []):
            changes.append({"action": group, "stable_id": item.get("stable_id", item.get("after", {}).get("stable_id"))})
    return [] if dry_run else changes

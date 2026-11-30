"""Deterministic offline infrastructure planning and world-plan syncing."""

from dataclasses import asdict, dataclass
import math
from typing import Any

from pcg_bridge import OwnershipTag, classify_ownership, plan_overwrite_allowed


@dataclass(frozen=True)
class Segment:
    segment_id: str
    kind: str
    points: list[tuple[float, float]]
    width_cm: float

    def __post_init__(self) -> None:
        if not isinstance(self.segment_id, str) or not self.segment_id:
            raise ValueError("segment_id must be a non-empty string")
        if self.kind not in {"road", "stairs", "bridge", "fence"}:
            raise ValueError("unsupported segment kind")
        if len(self.points) < 2:
            raise ValueError("points must contain at least two points")
        if not math.isfinite(float(self.width_cm)) or self.width_cm <= 0:
            raise ValueError("width_cm must be finite and positive")
        for point in self.points:
            if len(point) != 2 or not all(math.isfinite(float(v)) for v in point):
                raise ValueError("points must contain finite coordinate pairs")


def segment_slope_ok(segment, slope_grid, cell_x_cm, cell_y_cm, max_slope_deg) -> bool:
    if cell_x_cm <= 0 or cell_y_cm <= 0 or not math.isfinite(float(max_slope_deg)):
        return False
    rows = len(slope_grid)
    if not rows or any(not isinstance(row, list) for row in slope_grid):
        return False
    samples = []
    for (x0, y0), (x1, y1) in zip(segment.points, segment.points[1:]):
        count = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / min(cell_x_cm, cell_y_cm)))
        samples.extend((x0 + (x1 - x0) * i / count, y0 + (y1 - y0) * i / count)
                       for i in range(count))
    samples.append(segment.points[-1])
    for x, y in samples:
        column = math.floor(x / cell_x_cm)
        row = math.floor(y / cell_y_cm)
        if row < 0 or row >= rows or column < 0 or column >= len(slope_grid[row]):
            return False
        try:
            slope = float(slope_grid[row][column])
        except (TypeError, ValueError):
            return False
        if not math.isfinite(slope) or slope > max_slope_deg:
            return False
    return True


def plan_infrastructure(segments, slope_grid, cell_x_cm, cell_y_cm, max_slope_deg,
                        revision, expected_revision):
    if revision != expected_revision:
        raise ValueError("revision does not match expected_revision")
    accepted = [s for s in segments if segment_slope_ok(
        s, slope_grid, cell_x_cm, cell_y_cm, max_slope_deg)]
    return sorted(accepted, key=lambda s: s.segment_id)


def _record(value: Any) -> dict:
    if isinstance(value, Segment):
        record = asdict(value)
        record["managed_by"] = "landscape_tool"
        return record
    return dict(value)


def _owner(record: dict) -> OwnershipTag:
    marker = record.get("owner")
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
    return classify_ownership(record)


def diff_plans(local, remote) -> dict:
    left = {_record(s)["segment_id"]: _record(s) for s in local}
    right = {_record(s)["segment_id"]: _record(s) for s in remote}
    add, update, remove, conflicts = {}, {}, {}, {}
    for sid, record in right.items():
        if sid not in left:
            add[sid] = record
        elif record != left[sid]:
            if _owner(record) is OwnershipTag.USER_MANUAL:
                conflicts[sid] = {"local": left[sid], "remote": record}
            else:
                update[sid] = record
    for sid, record in left.items():
        if sid not in right and plan_overwrite_allowed(_owner(record)):
            remove[sid] = record
    return {"add": add, "update": update, "remove": remove, "conflicts": conflicts}


def apply_diff(state_dict, diff, dry_run=True):
    if diff.get("conflicts"):
        raise ValueError("cannot apply a diff containing conflicts")
    # Validate the complete transaction before mutating state.
    for action in ("remove", "update", "add"):
        for sid, record in diff.get(action, {}).items():
            if action == "remove":
                if not plan_overwrite_allowed(_owner(record)):
                    raise ValueError("cannot remove protected or unknown-owner content")
                if sid in state_dict and _owner(state_dict[sid]) is OwnershipTag.USER_MANUAL and _owner(record) is OwnershipTag.USER_MANUAL:
                    raise ValueError("cannot remove protected or unknown-owner content")
            else:
                marker = record.get("owner") or record.get("managed_by")
                owner = _owner(record)
                if not plan_overwrite_allowed(owner) or (marker is None and not isinstance(record, Segment)):
                    raise ValueError("protected or unknown owner")
                if sid in state_dict and not plan_overwrite_allowed(_owner(state_dict[sid])):
                    raise ValueError("cannot overwrite protected or unknown-owner content")
    changes = []
    for action in ("remove", "update", "add"):
        for sid, record in sorted(diff.get(action, {}).items()):
            if action == "update":
                marker = record.get("owner")
                if not isinstance(marker, (OwnershipTag, str)):
                    raise ValueError("unknown owner is protected")
                try:
                    owner = _owner(record)
                except Exception as exc:
                    raise ValueError("unknown owner is protected") from exc
                if owner is OwnershipTag.USER_MANUAL or marker not in set(OwnershipTag) and marker not in {x.name for x in OwnershipTag}:
                    raise ValueError("protected or unknown owner")
                if sid in state_dict and _owner(state_dict[sid]) is OwnershipTag.USER_MANUAL:
                    raise ValueError("cannot overwrite USER_MANUAL content")
            changes.append({"action": action, "segment_id": sid})
            if not dry_run:
                if action == "remove":
                    state_dict.pop(sid, None)
                else:
                    state_dict[sid] = record
    return changes

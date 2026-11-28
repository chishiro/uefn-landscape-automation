"""Incremental detection and correction for offline world edits."""
from dataclasses import asdict, dataclass
from typing import Iterable, Mapping

from constraints import Tolerance, validate_world
from correction import correct_object
from surface_query import HeightmapGround
from world_model import Bounds, Frame, ObjectRecord


@dataclass(frozen=True)
class EditRegion:
    bounds_xy: Bounds
    reason: str


@dataclass(frozen=True)
class UpdatePlan:
    edit_reason: str
    changed_cell_count: int
    affected_ids: tuple[str, ...]
    fixed_affected_ids: tuple[str, ...]
    unaffected_count: int
    dry_run: bool


def changed_cells(old_samples, new_samples, transform=None, frame: Frame | None = None):
    """Return changed (row, column) cells and their world-space rectangle."""
    if isinstance(transform, Frame) and frame is None:
        frame, transform = transform, None
    if len(old_samples) != len(new_samples) or any(len(a) != len(b) for a, b in zip(old_samples, new_samples)):
        raise ValueError("sample grids must have identical rectangular dimensions")
    cells = {(row, column) for row, (old, new) in enumerate(zip(old_samples, new_samples))
             for column, (before, after) in enumerate(zip(old, new)) if before != after}
    if not cells:
        return cells, None
    if frame is None:
        frame = Frame((0.0, 0.0), 1.0)
    rows = [cell[0] for cell in cells]
    columns = [cell[1] for cell in cells]
    min_x, min_y = frame.local_to_world(min(columns), min(rows))
    max_x, max_y = frame.local_to_world(max(columns), max(rows))
    return cells, EditRegion(Bounds((min_x, min_y, -float("inf")), (max_x, max_y, float("inf"))),
                             "terrain or water edit")


def affected_objects(records: Iterable[ObjectRecord], edit_region_xy: Bounds, margin_cm: float):
    records = list(records)
    expanded = edit_region_xy.expanded(margin_cm)
    by_id = {record.id: record for record in records}
    affected = {record.id for record in records if _record_bounds(record).intersects(expanded)}
    changed = True
    while changed:
        changed = False
        for record in records:
            if record.id not in affected and any(dep in affected for dep in record.depends_on):
                affected.add(record.id)
                changed = True
    ordered = [record.id for record in records if record.id in affected]
    fixed = [object_id for object_id in ordered if by_id[object_id].fixed]
    movable = [object_id for object_id in ordered if not by_id[object_id].fixed]
    return movable, fixed


def _record_bounds(record):
    x0, y0, x1, y1 = record.bounds_xy()
    return Bounds((x0, y0, -float("inf")), (x1, y1, float("inf")))


def plan_update(old_samples, new_samples, transform, frame, records, margin_cm):
    records = list(records)
    cells, region = changed_cells(old_samples, new_samples, transform, frame)
    if region is None:
        return UpdatePlan("no sample changes", 0, (), (), len(records), True)
    movable, fixed = affected_objects(records, region.bounds_xy, margin_cm)
    return UpdatePlan("terrain or water edit", len(cells), tuple(movable), tuple(fixed),
                      len(records) - len(movable) - len(fixed), True)


def apply_update(old_samples, new_samples, transform, frame, records, sea_level_cm,
                 tolerance_by_kind, protected_regions, margin_cm):
    records = list(records)
    cells, region = changed_cells(old_samples, new_samples, transform, frame)
    if region is None:
        plan = UpdatePlan("no sample changes", 0, (), (), len(records), False)
        return {"records": records, "plan": plan, "actions": {}, "before": validate_world([], HeightmapGround(new_samples, transform, frame), sea_level_cm, protected_regions),
                "after": validate_world([], HeightmapGround(new_samples, transform, frame), sea_level_cm, protected_regions)}
    movable, fixed = affected_objects(records, region.bounds_xy, margin_cm)
    affected = set(movable) | set(fixed)
    plan = UpdatePlan("terrain or water edit", len(cells), tuple(movable), tuple(fixed), len(records) - len(affected), False)
    old_ground = HeightmapGround(old_samples, transform, frame)
    ground = HeightmapGround(new_samples, transform, frame)
    selected = [record for record in records if record.id in affected]
    before = validate_world(selected, old_ground, sea_level_cm, protected_regions)
    updated = {}
    actions = {}
    for record in selected:
        tolerance = tolerance_by_kind.get(record.kind, Tolerance())
        if record.fixed:
            updated[record.id], actions[record.id] = record, "validated_fixed"
        else:
            result = correct_object(record, ground, tolerance, sea_level_cm, protected_regions, False)
            updated[record.id], actions[record.id] = result.record, result.action
    result_records = [updated.get(record.id, record) for record in records]
    after = validate_world([record for record in result_records if record.id in affected], ground, sea_level_cm, protected_regions)
    return {"records": result_records, "plan": plan, "actions": actions, "before": before, "after": after}


def plan_dict(plan: UpdatePlan):
    return asdict(plan)

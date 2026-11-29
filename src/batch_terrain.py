"""Terrain edit math and bounded object repair for transactional batches."""
from __future__ import annotations

import math
from dataclasses import replace

from constraints import TOLERANCES_BY_KIND, Tolerance, check_object_on_ground, check_protected
from coords import cm_to_sample, sample_to_cm
from revalidate import revalidate_loop
from world_model import Bounds
from spatial_grid import candidate_objects


def ground_height_at(samples, transform, frame, x, y):
    u, v = frame.world_to_local(x, y)
    column, row = round(u), round(v)
    if not (0 <= row < len(samples) and 0 <= column < len(samples[0])):
        raise ValueError("point outside heightmap coverage")
    scale = transform.get("scale_xyz_cm", [100, 100, 100])
    return sample_to_cm(samples[row][column], transform.get("location_z_cm", 0), scale[2])


def apply_terrain_edit(samples, transform, frame, op, window=None, stats=None):
    shape = op.get("shape")
    if shape not in {"raise", "lower", "flatten"}:
        raise ValueError("invalid shape")
    centre = op.get("centre_xy")
    radius = float(op.get("radius_cm"))
    if not isinstance(centre, (list, tuple)) or len(centre) != 2 or radius < 0:
        raise ValueError("invalid terrain edit geometry")
    if shape == "flatten":
        target = float(op.get("target_height_cm"))
        target_sample = int(round(cm_to_sample(target, transform.get("location_z_cm", 0), transform.get("scale_xyz_cm", [100, 100, 100])[2])))
    else:
        amount = float(op.get("amount_cm"))
        delta = int(round(cm_to_sample(amount, 0, transform.get("scale_xyz_cm", [100, 100, 100])[2]) - 32768))
        if shape == "lower": delta = -delta
    result = [list(row) for row in samples]
    patch = []
    rows, columns = len(samples), len(samples[0])
    row_min, row_max, col_min, col_max = (0, rows - 1, 0, columns - 1) if window is None else window
    row_min, row_max = max(0, row_min), min(rows - 1, row_max)
    col_min, col_max = max(0, col_min), min(columns - 1, col_max)
    if stats is not None:
        stats.setdefault("visited_cells", 0)
        stats.setdefault("evaluated_cells", 0)
        stats.setdefault("written_cells", 0)
    for row in range(row_min, row_max + 1):
        for column in range(col_min, col_max + 1):
            if stats is not None: stats["visited_cells"] += 1
            x, y = frame.local_to_world(column, row)
            if math.hypot(x - centre[0], y - centre[1]) > radius:
                continue
            if stats is not None: stats["evaluated_cells"] += 1
            before = samples[row][column]
            after = target_sample if shape == "flatten" else max(0, min(65535, before + delta))
            if after != before:
                result[row][column] = after
                patch.append([row, column, before, after])
                if stats is not None: stats["written_cells"] += 1
    return result, patch


def repair_after_terrain(records, ground, tolerances, sea_level, protected, fixed_rules, max_rounds, edited_bounds=None, stats=None, use_candidates=True):
    current = list(records)
    repaired = []
    protected = tuple(protected)
    scan = candidate_objects(current, edited_bounds, 0) if edited_bounds is not None and use_candidates else current
    for record in scan:
        if stats is not None:
            stats["considered_objects"] = stats.get("considered_objects", 0) + 1
        i = current.index(record)
        if record.fixed or record.protected:
            continue
        if edited_bounds is not None:
            min_x, min_y, max_x, max_y = edited_bounds
            obj_min_x, obj_min_y, obj_max_x, obj_max_y = record.bounds_xy()
            if obj_max_x < min_x or max_x < obj_min_x or obj_max_y < min_y or max_y < obj_min_y:
                continue
        try:
            target = ground_height_at(ground.samples, ground.transform, ground.frame, *record.position_cm[:2])
        except ValueError:
            continue
        tolerance = tolerances.get(record.id) or TOLERANCES_BY_KIND.get(record.kind, Tolerance())
        violations = check_object_on_ground(record, ground, tolerance, sea_level)
        if not any(item.kind in ("penetration", "float") for item in violations):
            continue
        base = record.position_cm[2] + record.pivot_offset_cm[2]
        candidate = replace(record, position_cm=(record.position_cm[0], record.position_cm[1], target - record.pivot_offset_cm[2]))
        if any(check_protected(candidate, protected)):
            return current, repaired, [{"id": record.id, "kind": "protected_intrusion", "reason": "protected region"}]
        current[i] = candidate
        repaired.append(record.id)
    result = revalidate_loop(current, ground, tolerances, sea_level, protected, max_rounds=max_rounds)
    for before, after in zip(current, result.records):
        if before != after and after.id not in repaired:
            repaired.append(after.id)
    if not result.passed:
        unresolved = [{"id": item["id"], "kind": "constraint", "reason": "stalled" if item["reason"] in ("fixed", "protected") else item["reason"]} for item in result.unresolved]
        return result.records, repaired, unresolved
    return result.records, repaired, []

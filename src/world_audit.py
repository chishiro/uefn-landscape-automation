"""Compact, deterministic audits for offline authoring diffs."""
from __future__ import annotations
import math
import json
from pathlib import Path
from infra_plan import diff_plans
from pcg_bridge import OwnershipTag, classify_ownership, plan_overwrite_allowed
from ownership import normalize_ownership
from heightmap_png import read_heightmap
from world_model import WorldRecord

def _compare_number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return value

def _compare_vector(value, n, name):
    if not isinstance(value, (list, tuple)) or len(value) != n:
        raise ValueError(f"{name} must have {n} values")
    return tuple(_compare_number(x, name) for x in value)

def _compare_json(path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} must be a JSON object")
    return value

def _compare_regions(config):
    regions = []
    for value in config.get("protected_regions", []):
        if not isinstance(value, (list, tuple)) or len(value) not in (4, 6):
            raise ValueError("protected region must have 4 or 6 values")
        values = _compare_vector(value, len(value), "protected region")
        half = len(values) // 2
        if any(a > b for a, b in zip(values[:half], values[half:])):
            raise ValueError("protected region minimum exceeds maximum")
        regions.append((values[0], values[1], values[half], values[half + 1]))
    return tuple(sorted(set(regions)))

def _load_compare_build(root):
    root = Path(root)
    if (root / ".batch-edit-journal").exists():
        raise ValueError("unfinished batch edit; compare only stable builds")
    config = _compare_json(root / "sidecar.json")["config"]
    transform = config["transform"]
    origin = _compare_vector(transform["origin_xy_cm"], 2, "origin")
    scale = _compare_vector(transform["scale_xyz_cm"], 3, "scale")
    unit = _compare_number(transform.get("unit_cm", 100.0), "unit_cm")
    z = _compare_number(transform["location_z_cm"], "location_z_cm")
    if min(*scale, unit) <= 0:
        raise ValueError("scale and unit_cm must be positive")
    world = WorldRecord.from_dict(_compare_json(root / "objects.json"))
    if world.frame.origin_xy_cm != origin or world.frame.unit_cm != unit:
        raise ValueError("objects.json frame does not match sidecar transform")
    samples, digest = read_heightmap(root / "heightmap.png")
    shape = (len(samples[0]), len(samples))
    if shape != (config["width"], config["height"]):
        raise ValueError("heightmap dimensions do not match sidecar")
    revision_path = root / "revision.json"
    revision = _compare_json(revision_path)["revision"] if revision_path.exists() else 0
    if type(revision) is not int or revision < 0:
        raise ValueError("revision must be a non-negative integer")
    frame = (origin, scale, unit, z, transform.get("row_zero_world_y"), config.get("row_zero_world_y"))
    return samples, digest, shape, frame, world, revision, _compare_regions(config)

def compare_worlds(before_dir, after_dir, *, max_changed_samples=None, max_abs_delta_cm=None,
                   max_changed_objects=None, limit=20):
    if type(limit) is not int or not 0 <= limit <= 50:
        raise ValueError("limit must be an integer in 0..50")
    for value, name in ((max_changed_samples, "max_changed_samples"), (max_changed_objects, "max_changed_objects")):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f"{name} must be a non-negative integer")
    if max_abs_delta_cm is not None and _compare_number(max_abs_delta_cm, "max_abs_delta_cm") < 0:
        raise ValueError("max_abs_delta_cm must be non-negative")
    a, ah, shape, frame, aw, ar, regions = _load_compare_build(before_dir)
    b, bh, shape_b, frame_b, bw, br, regions_b = _load_compare_build(after_dir)
    if shape != shape_b or frame != frame_b:
        raise ValueError("incompatible dimensions or coordinate transforms; no resampling performed")
    width, height = shape; origin, scale, unit, _, _, _ = frame
    changed = raised = lowered = max_abs = protected = total_abs = 0
    min_c, min_r, max_c, max_r = width, height, -1, -1
    for r, (old_row, new_row) in enumerate(zip(a, b)):
        for c, (old, new) in enumerate(zip(old_row, new_row)):
            delta = new - old
            if not delta: continue
            changed += 1; raised += delta > 0; lowered += delta < 0; max_abs = max(max_abs, abs(delta)); total_abs += abs(delta)
            min_c, min_r, max_c, max_r = min(min_c, c), min(min_r, r), max(max_c, c), max(max_r, r)
            x, y = origin[0] + c * unit, origin[1] + r * unit
            protected += any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in regions)
    old = {o.id: o for o in aw.objects}; new = {o.id: o for o in bw.objects}
    added = sorted(new.keys() - old.keys()); removed = sorted(old.keys() - new.keys())
    updated = sorted(key for key in old.keys() & new.keys() if old[key] != new[key])
    protected_ids = sorted(key for key in removed + updated if old[key].fixed or old[key].protected)
    object_count = len(added) + len(removed) + len(updated); max_cm = max_abs * scale[2] / 128
    failures = []
    if protected: failures.append("protected_terrain_changed")
    if protected_ids: failures.append("fixed_or_protected_objects_changed")
    if regions != regions_b: failures.append("terrain_protection_footprint_changed")
    for actual, threshold, reason in ((changed, max_changed_samples, "changed_sample_limit_exceeded"), (max_cm, max_abs_delta_cm, "height_delta_limit_exceeded"), (object_count, max_changed_objects, "object_change_limit_exceeded")):
        if threshold is not None and actual > threshold: failures.append(reason)
    return {"schema_version": 1, "passed": not failures, "failures": failures, "verified_in_uefn": False, "scope": "offline_diff_only", "revision": {"before": ar, "after": br}, "heightmap_sha256": {"before": ah, "after": bh}, "terrain": {"width": width, "height": height, "changed_samples": changed, "raised_samples": raised, "lowered_samples": lowered, "protected_changed_samples": protected, "max_abs_delta_samples": max_abs, "max_abs_delta_cm": max_cm, "mean_abs_delta_cm": total_abs * scale[2] / (128 * width * height), "changed_bounds_col_row": [min_c, min_r, max_c, max_r] if changed else None}, "objects": {"changed_count": object_count, **{name: {"count": len(ids), "ids": ids[:limit]} for name, ids in (("added", added), ("removed", removed), ("updated", updated), ("protected_changed", protected_ids))}}, "limits": {"max_changed_samples": max_changed_samples, "max_abs_delta_cm": max_abs_delta_cm, "max_changed_objects": max_changed_objects, "ids_per_category": limit}, "warnings": (["frame_unit_differs_from_xy_scale; protection uses saved offline frame"] if (unit, unit) != scale[:2] else [])}

def _records(diff):
    if not isinstance(diff, dict): raise ValueError("diff must be an object")
    return {k: diff.get(k, {}) for k in ("add", "update", "remove", "conflicts")}

def _inside(region, record):
    p = record.get("position_cm", [record.get("x_cm"), record.get("y_cm")])
    if not isinstance(p, (list, tuple)) or len(p) != 2: return False
    x, y = float(p[0]), float(p[1])
    if "bounds" in region:
        a, b, c, d = region["bounds"]; return a <= x <= c and b <= y <= d
    if "center" in region and "radius_cm" in region:
        return math.hypot(x-region["center"][0], y-region["center"][1]) <= region["radius_cm"]
    return False

def audit_diff(diff, limits=None, protected_regions=None, owners=None,
               revision=None, expected_revision=None):
    # Accept either an already-computed diff or local/remote plans and keep the
    # ownership decision in infra_plan/pcg_bridge's shared model.
    if isinstance(diff, dict) and "local" in diff and "remote" in diff:
        diff = diff_plans(diff["local"], diff["remote"])
    groups = _records(diff); limits = limits or {}; protected_regions = protected_regions or []; owners = owners or {}
    counts = {k: len(v) if isinstance(v, dict) else len(v) for k, v in groups.items()}
    changed_cells = int(diff.get("changed_cells", sum(counts[k] for k in ("add", "update", "remove"))))
    changed_objects = sum(counts[k] for k in ("add", "update", "remove"))
    violations = []
    if groups["conflicts"]: violations.append("conflicts")
    if changed_cells > limits.get("max_changed_cells", math.inf): violations.append("max_changed_cells")
    if changed_objects > limits.get("max_changed_objects", math.inf): violations.append("max_changed_objects")
    protected, unknown, ownership_conflicts = [], [], []
    for action in ("add", "update", "remove"):
        for key, record in groups[action].items():
            record = record if isinstance(record, dict) else {}
            if any(_inside(r, record) for r in protected_regions): protected.append(key)
            owner = record.get("owner", record.get("managed_by", owners.get(key)))
            if 'owner' in record and 'managed_by' in record:
                try:
                    if normalize_ownership(record['owner']) is not normalize_ownership(record['managed_by']):
                        ownership_conflicts.append({'id': key, 'reason': 'contradictory ownership'})
                except ValueError:
                    ownership_conflicts.append({'id': key, 'reason': 'contradictory ownership'})
            if owner == "GENERATED":
                tag = OwnershipTag.PCG_GENERATED
            else:
                tag = classify_ownership(record) if owner in (None, "", "UNKNOWN", "unknown", "missing") else owner
            if isinstance(tag, str):
                try: tag = OwnershipTag[tag]
                except KeyError:
                    try: tag = OwnershipTag(tag)
                    except ValueError: tag = OwnershipTag.USER_MANUAL
            if tag is OwnershipTag.USER_MANUAL or not plan_overwrite_allowed(tag):
                unknown.append(key)
            expected = owners.get(key)
            if expected is not None and owner not in (expected, getattr(expected, "value", None), getattr(expected, "name", None)):
                ownership_conflicts.append({"id": key, "reason": "ownership_conflict"})
    if protected: violations.append("protected_region")
    if unknown: violations.append("unknown_owner")
    if ownership_conflicts: violations.append("ownership_conflict")
    if expected_revision is not None and revision != expected_revision:
        violations.append("revision_conflict")
    candidates = sorted((key for action in ("add", "update", "remove") for key in groups[action]), key=str)[:20]
    result = {"counts": counts, "changed_cell_count": changed_cells, "changed_object_count": changed_objects,
            "limit_violations": violations, "protected_region_hits": sorted(set(protected)),
            "unknown_owner_hits": sorted(set(unknown)), "ownership_conflicts": ownership_conflicts,
            "top_candidates": candidates, "revision_required": expected_revision,
            "verdict": "pass" if not violations else "fail"}
    result["diff"] = {action: sorted(groups[action])[:20] for action in ("add", "update", "remove", "conflicts")}
    return result

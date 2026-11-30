"""Compact, deterministic audits for offline authoring diffs."""
from __future__ import annotations
import math
from infra_plan import diff_plans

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

def audit_diff(diff, limits=None, protected_regions=None, owners=None):
    groups = _records(diff); limits = limits or {}; protected_regions = protected_regions or []; owners = owners or {}
    counts = {k: len(v) if isinstance(v, dict) else len(v) for k, v in groups.items()}
    changed_cells = int(diff.get("changed_cells", sum(counts[k] for k in ("add", "update", "remove"))))
    changed_objects = int(diff.get("changed_objects", sum(counts[k] for k in ("add", "update", "remove"))))
    violations = []
    if changed_cells > limits.get("max_changed_cells", math.inf): violations.append("max_changed_cells")
    if changed_objects > limits.get("max_changed_objects", math.inf): violations.append("max_changed_objects")
    protected, unknown = [], []
    for action in ("add", "update", "remove"):
        for key, record in groups[action].items():
            record = record if isinstance(record, dict) else {}
            if any(_inside(r, record) for r in protected_regions): protected.append(key)
            owner = record.get("owner", owners.get(key))
            if owner in (None, "", "UNKNOWN", "unknown", "missing", "manual", "USER_MANUAL"): unknown.append(key)
    if protected: violations.append("protected_region")
    if unknown: violations.append("unknown_owner")
    return {"counts": counts, "changed_cell_count": changed_cells, "changed_object_count": changed_objects,
            "limit_violations": violations, "protected_region_hits": sorted(set(protected)),
            "unknown_owner_hits": sorted(set(unknown)), "verdict": "pass" if not violations else "fail"}

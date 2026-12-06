"""Detection-only spatial constraints for the shared offline world model."""

from dataclasses import dataclass
import csv
import json
import math
from pathlib import Path
from typing import Iterable, Mapping

from surface_query import SurfaceNotFound
from world_model import Bounds, ObjectRecord, SurfaceKind, footprint_world_geometry


CONTACT_VERDICTS = ("CONTACT", "PENETRATION", "FLOAT", "NO_GROUND", "DISAGREE", "NOT_MEASURED", "EXCEPTION", "EXCLUDED")


def summarize_contact_verdicts(results: Iterable[Mapping]) -> dict[str, int]:
    """Count combined contact verdicts, keeping policy exclusions separate."""
    counts = {verdict: 0 for verdict in CONTACT_VERDICTS}
    for result in results:
        try:
            verdict = result["combined"]["verdict"]
        except (KeyError, TypeError):
            raise ValueError("contact judgement result must contain combined.verdict") from None
        if verdict not in counts:
            raise ValueError(f"unknown contact verdict: {verdict}")
        counts[verdict] += 1
    counts["total_judged_items"] = sum(counts.values())
    return counts


def build_contact_report(results: list[Mapping]) -> dict:
    """Build summary counts and a stable per-label contact verdict listing."""
    summary = summarize_contact_verdicts(results)
    per_label = []
    for result in results:
        try:
            label = result["label"]
            verdict = result["combined"]["verdict"]
        except (KeyError, TypeError):
            raise ValueError("contact judgement result must contain label and combined.verdict") from None
        per_label.append({"label": label, "verdict": verdict})
    per_label.sort(key=lambda entry: entry["label"])
    return {"schema_version": 1, **summary, "per_label": per_label}


def validate_contact_judgement(value) -> dict:
    """Validate and normalize the switchable contact-judgement policy."""
    value = {} if value is None else value
    if not isinstance(value, dict):
        raise ValueError("contact_judgement must be an object")
    methods = value.get("methods", {})
    if not isinstance(methods, dict):
        raise ValueError("contact_judgement.methods must be an object")
    aabb = methods.get("aabb", {})
    render = methods.get("render", {})
    if (isinstance(aabb, dict) and aabb.get("enabled", True) is False
            and isinstance(render, dict) and render.get("enabled", True) is False):
        raise ValueError(
            "contact_judgement.methods cannot disable both aabb.enabled and render.enabled"
        )
    normalized = {
        "render_measurements_path": value.get("render_measurements_path", ""),
        "methods": {
            "aabb": {"enabled": True, "base_rule": "bounds minimum Z",
                     "crowd_volume_override": {"enabled": True, "base_rule": "actor origin Z"}},
            "render": {"enabled": True, "base_rule": "visible bottom Z",
                       "render_measurements_path": ""},
        }
    }
    list_specs = {
        "exceptions": ({"label", "reason", "enabled"}, {"label", "reason"}),
        "special_measurements": ({"label", "base_z_cm", "method", "enabled"}, {"label", "base_z_cm", "method"}),
        "excluded_labels": ({"label", "reason", "enabled"}, {"label", "reason"}),
    }
    for list_name, (allowed, required) in list_specs.items():
        entries = value.get(list_name, [])
        if not isinstance(entries, list):
            raise ValueError(f"contact_judgement.{list_name} must be an array")
        seen = set()
        normalized_entries = []
        for index, entry in enumerate(entries):
            prefix = f"contact_judgement.{list_name}[{index}]"
            if not isinstance(entry, dict):
                raise ValueError(f"{prefix} must be an object")
            unknown = set(entry) - allowed
            if unknown:
                raise ValueError(f"{prefix} has unknown key(s): {', '.join(sorted(unknown))}")
            if "label" not in entry or not isinstance(entry["label"], str) or not entry["label"].strip():
                raise ValueError(f"{prefix}.label is required and must be a non-empty string")
            if "reason" in required and (not isinstance(entry.get("reason"), str) or not entry["reason"].strip()):
                raise ValueError(f"{prefix}.reason is required and must be a non-empty string")
            if "method" in required and (not isinstance(entry.get("method"), str) or not entry["method"].strip()):
                raise ValueError(f"{prefix}.method is required and must be a non-empty string")
            label = entry["label"]
            if label in seen:
                raise ValueError(f"duplicate label in contact_judgement.{list_name}[{index}]: {label}")
            enabled = entry.get("enabled", True)
            if not isinstance(enabled, bool):
                raise ValueError(f"{prefix}.enabled must be a boolean")
            item = {"label": label, "enabled": enabled}
            if list_name == "special_measurements":
                base = entry.get("base_z_cm")
                if "base_z_cm" not in entry or isinstance(base, bool) or not isinstance(base, (int, float)) or not math.isfinite(base):
                    raise ValueError(f"{prefix}.base_z_cm must be a finite number")
                item.update({"base_z_cm": float(base), "method": entry["method"]})
            else:
                item["reason"] = entry["reason"]
            seen.add(label)
            normalized_entries.append(item)
        normalized[list_name] = normalized_entries
    for method in ("aabb", "render"):
        supplied = methods.get(method, {})
        if not isinstance(supplied, dict):
            raise ValueError(f"contact_judgement.methods.{method} must be an object")
        enabled = supplied.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValueError(f"contact_judgement.methods.{method}.enabled must be a boolean")
        normalized["methods"][method]["enabled"] = enabled
        if method == "aabb":
            override = supplied.get("crowd_volume_override", {})
            if not isinstance(override, dict) or not isinstance(override.get("enabled", True), bool):
                raise ValueError("contact_judgement.methods.aabb.crowd_volume_override.enabled must be a boolean")
            normalized["methods"][method]["crowd_volume_override"]["enabled"] = override.get("enabled", True)
        else:
            path = value.get("render_measurements_path", supplied.get("render_measurements_path", ""))
            if not isinstance(path, str):
                raise ValueError("contact_judgement.methods.render.render_measurements_path must be a string")
            normalized["methods"][method]["render_measurements_path"] = path
    return normalized


def load_render_measurements(path: str | Path | None) -> dict[str, dict]:
    """Load label-keyed visible-bottom measurements from JSON or CSV."""
    if not path:
        return {}
    source = Path(path)
    if not source.exists():
        return {}
    if source.suffix.lower() == ".csv":
        rows = csv.DictReader(source.open(newline="", encoding="utf-8"))
        data = list(rows)
    else:
        payload = json.loads(source.read_text(encoding="utf-8"))
        data = payload.items() if isinstance(payload, dict) else payload
        if isinstance(payload, dict):
            data = [{"label": label, **value} for label, value in data]
    result = {}
    for row in data:
        if not isinstance(row, dict) or not row.get("label") or row.get("visible_bottom_z_cm") in (None, ""):
            continue
        try:
            result[str(row["label"])] = {"visible_bottom_z_cm": float(row["visible_bottom_z_cm"]),
                                           **({k: row[k] for k in ("notes", "image_path") if row.get(k)})}
        except (TypeError, ValueError):
            continue
    return result


def judge_contact(actor: Mapping, support_top_z_cm: float | None, config=None,
                  render_measurements: Mapping[str, Mapping] | None = None) -> dict:
    """Return independent AABB/render verdicts and their deterministic combination."""
    policy = _normalized_contact_policy(config)
    methods = policy["methods"]
    label = str(actor.get("label", actor.get("id", "")))
    excluded = next((item for item in policy["excluded_labels"]
                     if item["label"] == label and item["enabled"]), None)
    if excluded:
        return {"combined": {"verdict": "EXCLUDED", "reason": excluded["reason"]}}
    exception = next((item for item in policy["exceptions"]
                      if item["label"] == label and item["enabled"]), None)
    special = next((item for item in policy["special_measurements"]
                    if item["label"] == label and item["enabled"]), None)
    aabb_base = actor.get("aabb_base_z_cm", actor.get("base_z_cm"))
    if special:
        aabb_base = special["base_z_cm"]
    if methods["aabb"]["crowd_volume_override"]["enabled"] and "CrowdVolume" in label:
        aabb_base = actor.get("origin_z_cm", aabb_base)
    measurements = render_measurements or {}
    render = measurements.get(label)
    render_base = actor.get("render_base_z_cm") if render is None else render.get("visible_bottom_z_cm")

    def one(base):
        if base is None or support_top_z_cm is None:
            return {"verdict": "NO_GROUND" if base is not None and support_top_z_cm is None else "NOT_MEASURED",
                    "base_z_cm": base, "difference_cm": None}
        difference = float(base) - float(support_top_z_cm)
        verdict = "CONTACT" if -50 <= difference <= 50 else ("PENETRATION" if difference < -50 else "FLOAT")
        return {"verdict": verdict, "base_z_cm": float(base), "difference_cm": difference}

    result = {}
    if methods["aabb"]["enabled"]:
        result["aabb"] = one(aabb_base)
    if methods["render"]["enabled"]:
        result["render"] = one(render_base)
        if render is not None:
            result["render"]["measurement"] = dict(render)
    available = [item["verdict"] for item in result.values() if item["verdict"] not in ("NOT_MEASURED", "NO_GROUND")]
    if not available:
        combined = "NO_GROUND" if any(item["verdict"] == "NO_GROUND" for item in result.values()) else "NOT_MEASURED"
    elif len(available) == 1 or len(set(available)) == 1:
        combined = available[0]
    else:
        combined = "DISAGREE"
    result["combined"] = {"verdict": "EXCEPTION" if exception else combined}
    if exception:
        result["combined"].update({"computed_verdict": combined, "reason": exception["reason"]})
    return result

_CONTACT_POLICY_CACHE = {}

def _normalized_contact_policy(config):
    if config is None:
        return validate_contact_judgement(None)
    key = id(config)
    cached = _CONTACT_POLICY_CACHE.get(key)
    if cached is not None and cached[0] is config:
        return cached[1]
    policy = validate_contact_judgement(config)
    _CONTACT_POLICY_CACHE[key] = (config, policy)
    return policy


def validate_submersion_exceptions(value) -> list[dict]:
    """Validate and normalize per-object full-submersion exceptions."""
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError("submersion_exceptions must be an array")
    normalized = []
    seen = set()
    for index, entry in enumerate(value):
        prefix = f"submersion_exceptions[{index}]"
        if not isinstance(entry, dict):
            raise ValueError(f"{prefix} must be an object")
        object_id = entry.get("object_id")
        if not isinstance(object_id, str) or not object_id.strip():
            raise ValueError(f"{prefix}.object_id is required and must be a non-empty string")
        if object_id in seen:
            raise ValueError(f"duplicate submersion exception object_id: {object_id}")
        reason = entry.get("reason")
        if reason is not None and not isinstance(reason, str):
            raise ValueError(f"{prefix}.reason must be a string")
        enabled = entry.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValueError(f"{prefix}.enabled must be a boolean")
        seen.add(object_id)
        normalized.append({"object_id": object_id, "reason": reason, "enabled": enabled})
    return normalized


@dataclass(frozen=True)
class Tolerance:
    """Allowed values in centimetres/degrees; these are design choices."""

    max_penetration_cm: float = 48.0
    max_float_cm: float = 48.0
    min_contact_ratio: float = 0.5
    max_slope_deg: float = 25.0
    allow_submersion: bool = False
    allow_float: bool = False


# Design choices for broad object categories, not measured UEFN data.
TOLERANCES_BY_KIND = {
    "building": Tolerance(20, 20, 0.8, 10, False, False),
    "tree": Tolerance(50, 20, 0.0, 35, False, False),
    "rock": Tolerance(80, 30, 0.3, 60, False, False),
    "bridge": Tolerance(20, 500, 0.0, 15, True, True),
}

def validate_terrain_min_z_cm(value):
    """Validate an optional per-world minimum terrain height in centimetres."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("terrain_min_z_cm must be a finite number")
    return float(value)
def _contact_base_z(record: ObjectRecord) -> float:
    offset = (record.contact_bottom_offset_cm
              if record.contact_bottom_offset_cm is not None
              else record.pivot_offset_cm[2])
    return record.position_cm[2] + offset

def resolve_tolerance(kind: str, overrides: Mapping[str, object] | None = None) -> Tolerance:
    base = TOLERANCES_BY_KIND.get(kind, Tolerance())
    values = {name: getattr(base, name) for name in Tolerance.__dataclass_fields__}
    if overrides:
        for name, value in overrides.items():
            if name not in values:
                continue
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"tolerance override {name} must be a finite number")
            values[name] = value
    return Tolerance(**values)


@dataclass(frozen=True)
class Violation:
    object_id: str
    kind: str
    measured: float
    limit: float
    detail: str


def footprint_samples(record: ObjectRecord, step_cm: float) -> list[tuple[float, float]]:
    """Return a regular grid of points inside the rotated XY footprint."""
    if step_cm <= 0:
        raise ValueError("step_cm must be positive")
    hx, hy = record.footprint_half_extent_cm
    angle = math.radians(record.rotation_deg[2])
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    x, y, _ = record.position_cm
    x += record.pivot_offset_cm[0]
    y += record.pivot_offset_cm[1]
    hx *= record.scale[0]
    hy *= record.scale[1]
    radius = math.hypot(hx, hy)
    nx, ny = math.ceil((2 * hx) / step_cm), math.ceil((2 * hy) / step_cm)
    points = []
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            local_x = -hx + (2 * hx * ix / nx if nx else 0)
            local_y = -hy + (2 * hy * iy / ny if ny else 0)
            rotated_x = local_x * cos_a - local_y * sin_a
            rotated_y = local_x * sin_a + local_y * cos_a
            # Test the grid point in the object's unrotated local rectangle.
            inside_x = rotated_x * cos_a + rotated_y * sin_a
            inside_y = -rotated_x * sin_a + rotated_y * cos_a
            if abs(inside_x) <= hx + 1e-9 and abs(inside_y) <= hy + 1e-9:
                points.append((x + rotated_x, y + rotated_y))
    return points or [(x, y)]


def _surfaces_at(ground, x: float, y: float):
    surfaces = ground.query_at(x, y)
    if not surfaces:
        raise SurfaceNotFound("No ground under footprint")
    return surfaces[0]


def check_object_on_ground(record: ObjectRecord, ground, tolerance: Tolerance,
                           sea_level_cm: float = 0.0, step_cm: float = 100.0) -> list[Violation]:
    base_z = _contact_base_z(record)
    penetrations, floats, slopes = [], [], []
    any_submerged = False
    all_submerged = True
    for x, y in footprint_samples(record, step_cm):
        try:
            surface = _surfaces_at(ground, x, y)
        except SurfaceNotFound:
            return [Violation(record.id, "float", 0.0, tolerance.max_float_cm,
                              "no ground under footprint")]
        difference = surface.height_cm - base_z
        penetrations.append(max(0.0, difference))
        floats.append(max(0.0, -difference))
        normal_z = max(-1.0, min(1.0, surface.normal[2]))
        slopes.append(math.degrees(math.acos(normal_z)))
        submerged = surface.height_cm < sea_level_cm and base_z < sea_level_cm
        any_submerged = any_submerged or submerged
        all_submerged = all_submerged and submerged
    violations = []
    max_penetration, max_float = max(penetrations), max(floats)
    contact_ratio = sum(1 for p, f in zip(penetrations, floats)
                        if p <= tolerance.max_penetration_cm and f <= tolerance.max_float_cm) / len(penetrations)
    if max_penetration > tolerance.max_penetration_cm:
        violations.append(Violation(record.id, "penetration", max_penetration,
                                    tolerance.max_penetration_cm, "base below ground"))
    if max_float > tolerance.max_float_cm and not tolerance.allow_float:
        violations.append(Violation(record.id, "float", max_float, tolerance.max_float_cm,
                                    "base above ground"))
    if contact_ratio < tolerance.min_contact_ratio:
        violations.append(Violation(record.id, "float", 1.0 - contact_ratio,
                                    1.0 - tolerance.min_contact_ratio,
                                    f"contact ratio {contact_ratio:.3f}"))
    max_slope = max(slopes)
    if max_slope > tolerance.max_slope_deg:
        violations.append(Violation(record.id, "slope", max_slope, tolerance.max_slope_deg,
                                    "maximum ground slope"))
    if any_submerged and (not all_submerged or
                          (record.role == "visual" and not tolerance.allow_submersion)):
        violations.append(Violation(record.id, "submersion", 1.0, 0.0,
                                    "object base and ground are below sea level"))
    return violations


def check_object_on_registry(record: ObjectRecord, registry, tolerance: Tolerance,
                             sea_level_cm: float, step_cm: float, terrain_min_z_cm=None,
                             submersion_exceptions=None) -> list[Violation]:
    """Check contact against the nearest standable ground-like registry surface."""
    if submersion_exceptions is None and isinstance(terrain_min_z_cm, list):
        submersion_exceptions, terrain_min_z_cm = terrain_min_z_cm, None
    base_z = _contact_base_z(record)
    terrain_min_z_cm = validate_terrain_min_z_cm(terrain_min_z_cm)
    penetrations, floats, slopes = [], [], []
    any_submerged = False
    all_submerged = True
    sources = []
    for x, y in footprint_samples(record, step_cm):
        try:
            surface = registry.nearest_standable(
                x, y, base_z, kinds=(SurfaceKind.GROUND, SurfaceKind.CAVE_FLOOR,
                                     SurfaceKind.BUILDING_FLOOR, SurfaceKind.BRIDGE_DECK),
                terrain_min_z_cm=terrain_min_z_cm, exclude_object_id=record.id)
        except SurfaceNotFound:
            return [Violation(record.id, "float", 0.0, tolerance.max_float_cm,
                              "no ground-kind standable surface under footprint")]
        sources.append(surface.source)
        difference = surface.height_cm - base_z
        penetrations.append(max(0.0, difference))
        floats.append(max(0.0, -difference))
        normal_z = max(-1.0, min(1.0, surface.normal[2]))
        slopes.append(math.degrees(math.acos(normal_z)))
        submerged = surface.height_cm < sea_level_cm and base_z < sea_level_cm
        any_submerged = any_submerged or submerged
        all_submerged = all_submerged and submerged
    source = sources[0] if sources and all(item == sources[0] for item in sources) else "registry ground"
    violations = []
    max_penetration, max_float = max(penetrations), max(floats)
    contact_ratio = sum(1 for p, f in zip(penetrations, floats)
                        if p <= tolerance.max_penetration_cm and f <= tolerance.max_float_cm) / len(penetrations)
    if max_penetration > tolerance.max_penetration_cm:
        violations.append(Violation(record.id, "penetration", max_penetration,
                                    tolerance.max_penetration_cm, f"base below {source}"))
    if max_float > tolerance.max_float_cm and not tolerance.allow_float:
        violations.append(Violation(record.id, "float", max_float, tolerance.max_float_cm,
                                    f"base above {source}"))
    if contact_ratio < tolerance.min_contact_ratio:
        violations.append(Violation(record.id, "float", 1.0 - contact_ratio,
                                    1.0 - tolerance.min_contact_ratio,
                                    f"contact ratio {contact_ratio:.3f} on {source}"))
    max_slope = max(slopes)
    if max_slope > tolerance.max_slope_deg:
        violations.append(Violation(record.id, "slope", max_slope, tolerance.max_slope_deg,
                                    f"maximum {source} slope"))
    exception = next((item for item in (submersion_exceptions or ())
                      if item.get("object_id") == record.id and item.get("enabled", True)), None)
    if any_submerged and (not all_submerged or
                          (record.role == "visual" and not tolerance.allow_submersion
                           and exception is None)):
        violations.append(Violation(record.id, "submersion", 1.0, 0.0,
                                    f"object base and {source} are below sea level"))
    return violations


def _z_bounds(record: ObjectRecord) -> tuple[float, float]:
    base = record.position_cm[2] + record.pivot_offset_cm[2]
    top = base + record.height_cm * record.scale[2]
    return min(base, top), max(base, top)


def _footprints_overlap(first: ObjectRecord, second: ObjectRecord, geometry_cache=None) -> bool:
    """Return whether two rotated rectangular footprints have positive area overlap."""
    def corners(record: ObjectRecord):
        raw = footprint_world_geometry(record.position_cm, record.rotation_deg,
                                       record.scale, record.pivot_offset_cm,
                                       record.footprint_half_extent_cm)["corners_xy"]
        points = sorted(set(raw))

        def cross(a, b, point):
            return ((b[0] - a[0]) * (point[1] - a[1])
                    - (b[1] - a[1]) * (point[0] - a[0]))

        lower = []
        for point in points:
            while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
                lower.pop()
            lower.append(point)
        upper = []
        for point in reversed(points):
            while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
                upper.pop()
            upper.append(point)
        return tuple(lower[:-1] + upper[:-1])

    if geometry_cache is None:
        geometry_cache = {}
    first_corners = geometry_cache.setdefault(first.id, corners(first))
    second_corners = geometry_cache.setdefault(second.id, corners(second))
    if len(first_corners) < 3 or len(second_corners) < 3:
        return False
    axes = []
    for polygon in (first_corners, second_corners):
        for index, point in enumerate(polygon):
            next_point = polygon[(index + 1) % len(polygon)]
            edge_x, edge_y = next_point[0] - point[0], next_point[1] - point[1]
            axis = (-edge_y, edge_x)
            length = math.hypot(*axis)
            if length > 0:
                axes.append((axis[0] / length, axis[1] / length))

    for axis_x, axis_y in axes:
        first_projection = [x * axis_x + y * axis_y for x, y in first_corners]
        second_projection = [x * axis_x + y * axis_y for x, y in second_corners]
        overlap = min(max(first_projection), max(second_projection)) - max(min(first_projection), min(second_projection))
        if overlap <= 0:
            return False
    return True


def obb_overlap_xy_sat(first: ObjectRecord, second: ObjectRecord) -> bool:
    """Return true only when two rotated XY rectangles overlap in positive area."""
    return _footprints_overlap(first, second)


def sat_candidate_surfaces(footprint: ObjectRecord,
                           candidates: Iterable[ObjectRecord]) -> list[ObjectRecord]:
    """Keep only support candidates whose rotated footprints overlap ``footprint``."""
    query_hx, query_hy = footprint.footprint_half_extent_cm
    if query_hx == 0 or query_hy == 0:
        geometry = footprint_world_geometry(footprint.position_cm, footprint.rotation_deg,
                                            footprint.scale, footprint.pivot_offset_cm,
                                            footprint.footprint_half_extent_cm)
        query_x, query_y = geometry["center_cm"][:2]

        def contains_point(candidate: ObjectRecord) -> bool:
            candidate_geometry = footprint_world_geometry(
                candidate.position_cm, candidate.rotation_deg, candidate.scale,
                candidate.pivot_offset_cm, candidate.footprint_half_extent_cm)
            dx, dy = query_x - candidate_geometry["center_cm"][0], query_y - candidate_geometry["center_cm"][1]
            angle = -math.radians(candidate.rotation_deg[2])
            local_x = dx * math.cos(angle) - dy * math.sin(angle)
            local_y = dx * math.sin(angle) + dy * math.cos(angle)
            half_x = candidate.footprint_half_extent_cm[0] * candidate.scale[0]
            half_y = candidate.footprint_half_extent_cm[1] * candidate.scale[1]
            return abs(local_x) <= half_x + 1e-9 and abs(local_y) <= half_y + 1e-9

        return [candidate for candidate in candidates
                if candidate.id != footprint.id and contains_point(candidate)]
    return [candidate for candidate in candidates
            if candidate.id != footprint.id and obb_overlap_xy_sat(footprint, candidate)]


def check_collisions(records: Iterable[ObjectRecord], tolerance_by_id: Mapping[str, Tolerance] | None = None) -> list[Violation]:
    del tolerance_by_id  # Reserved for the correction increment.
    ordered = sorted(records, key=lambda item: item.bounds_xy()[0])
    active: list[ObjectRecord] = []
    violations: list[Violation] = []
    geometry_cache = {}
    for record in ordered:
        min_x, min_y, max_x, max_y = record.bounds_xy()
        active = [other for other in active if other.bounds_xy()[2] >= min_x]
        # The AABB is only the broad phase; exact XY overlap uses the rotated footprints.
        for other in active:
            a_min_z, a_max_z = _z_bounds(record)
            b_min_z, b_max_z = _z_bounds(other)
            overlap_z = min(a_max_z, b_max_z) - max(a_min_z, b_min_z)
            if _footprints_overlap(record, other, geometry_cache) and overlap_z > 0:
                depth = min(overlap_z, min(max_x, other.bounds_xy()[2]) - max(min_x, other.bounds_xy()[0]),
                            min(max_y, other.bounds_xy()[3]) - max(min_y, other.bounds_xy()[1]))
                violations.append(Violation(record.id, "collision", depth, 0.0,
                                            f"overlaps object {other.id}"))
                violations.append(Violation(other.id, "collision", depth, 0.0,
                                            f"overlaps object {record.id}"))
        active.append(record)
    return violations


def check_protected(record: ObjectRecord, protected_regions: Iterable[Bounds]) -> list[Violation]:
    if record.protected:
        return []
    min_x, min_y, max_x, max_y = record.bounds_xy()
    for region in protected_regions:
        if min_x <= region.max_xyz[0] and region.min_xyz[0] <= max_x and min_y <= region.max_xyz[1] and region.min_xyz[1] <= max_y:
            return [Violation(record.id, "protected_intrusion", 1.0, 0.0, "intersects protected region")]
    return []


def validate_world(records: Iterable[ObjectRecord], ground, sea_level_cm: float,
                   protected_regions: Iterable[Bounds], tolerance_overrides: Mapping[str, Mapping[str, object]] | None = None,
                   registry=None, terrain_min_z_cm=None, submersion_exceptions=None) -> dict:
    records = list(records)
    terrain_min_z_cm = validate_terrain_min_z_cm(terrain_min_z_cm)
    violations: dict[str, list[Violation]] = {record.id: [] for record in records}
    for record in records:
        tolerance = resolve_tolerance(record.kind, (tolerance_overrides or {}).get(record.kind))
        checker = check_object_on_registry if registry is not None else check_object_on_ground
        violations[record.id].extend(checker(record, registry, tolerance, sea_level_cm, 100.0,
                                             terrain_min_z_cm, submersion_exceptions) if registry is not None
                                     else checker(record, ground, tolerance, sea_level_cm))
        violations[record.id].extend(check_protected(record, protected_regions))
    for violation in check_collisions(records):
        violations[violation.object_id].append(violation)
    counts: dict[str, int] = {}
    serialized = {}
    for object_id, object_violations in violations.items():
        serialized[object_id] = [v.__dict__ for v in object_violations]
        for violation in object_violations:
            counts[violation.kind] = counts.get(violation.kind, 0) + 1
    return {"violations": serialized, "counts": counts, "total_objects_checked": len(records),
            "passed": not any(serialized.values()),
            "fixed_objects_checked": sum(1 for record in records if record.fixed)}

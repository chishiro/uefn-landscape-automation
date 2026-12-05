"""Compare AABB and SAT rectangle overlap with an exact polygon reference."""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from constraints import obb_overlap_xy_sat
from world_model import ObjectRecord, footprint_world_geometry

SEED = 20261205
SAMPLES = 1000
AREA_THRESHOLD_CM2 = 1e-6


def rectangle(rng, ident):
    return ObjectRecord(ident, "building", (rng.uniform(-25, 25), rng.uniform(-25, 25), 0),
                        (0, 0, rng.uniform(0, 180)), (1, 1, 1),
                        footprint_half_extent_cm=(rng.uniform(2, 12), rng.uniform(2, 12)), height_cm=100)


def corners(record):
    raw = footprint_world_geometry(record.position_cm, record.rotation_deg, record.scale,
                                   record.pivot_offset_cm, record.footprint_half_extent_cm)["corners_xy"]
    points = sorted(set(raw))

    def turn(a, b, point):
        return _cross(a, b, point)

    lower = []
    for point in points:
        while len(lower) >= 2 and turn(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)
    upper = []
    for point in reversed(points):
        while len(upper) >= 2 and turn(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    ordered = tuple(lower[:-1] + upper[:-1])
    signed_area = sum(ordered[i][0] * ordered[(i + 1) % len(ordered)][1] -
                      ordered[(i + 1) % len(ordered)][0] * ordered[i][1]
                      for i in range(len(ordered))) / 2
    half_x, half_y = record.footprint_half_extent_cm
    expected_area = 4 * half_x * half_y
    if signed_area <= 0 or not math.isclose(signed_area, expected_area, rel_tol=0, abs_tol=1e-9):
        raise ValueError(f"invalid rectangle ordering: signed_area={signed_area} expected={expected_area}")
    return ordered


def sat_corners(record):
    return tuple(footprint_world_geometry(record.position_cm, record.rotation_deg,
                                          record.scale, record.pivot_offset_cm,
                                          record.footprint_half_extent_cm)["corners_xy"])


def minimum_sat_axis_overlap(first, second):
    first_corners, second_corners = sat_corners(first), sat_corners(second)
    overlaps = []
    for polygon in (first_corners, second_corners):
        for index, point in enumerate(polygon):
            next_point = polygon[(index + 1) % len(polygon)]
            edge_x, edge_y = next_point[0] - point[0], next_point[1] - point[1]
            axis = (-edge_y, edge_x)
            length = math.hypot(*axis)
            if length == 0:
                continue
            axis_x, axis_y = axis[0] / length, axis[1] / length
            first_projection = [x * axis_x + y * axis_y for x, y in first_corners]
            second_projection = [x * axis_x + y * axis_y for x, y in second_corners]
            overlaps.append(min(max(first_projection), max(second_projection)) -
                            max(min(first_projection), min(second_projection)))
    return min(overlaps)


def _cross(a, b, point):
    return (b[0] - a[0]) * (point[1] - a[1]) - (b[1] - a[1]) * (point[0] - a[0])


def _clip(subject, edge_start, edge_end):
    if not subject:
        return []
    output, previous = [], subject[-1]
    previous_inside = _cross(edge_start, edge_end, previous) >= 0
    for current in subject:
        current_inside = _cross(edge_start, edge_end, current) >= 0
        if current_inside != previous_inside:
            dx, dy = current[0] - previous[0], current[1] - previous[1]
            ex, ey = edge_end[0] - edge_start[0], edge_end[1] - edge_start[1]
            denominator = dx * ey - dy * ex
            if abs(denominator) > 1e-15:
                t = ((edge_start[0] - previous[0]) * ey - (edge_start[1] - previous[1]) * ex) / denominator
                output.append((previous[0] + t * dx, previous[1] + t * dy))
        if current_inside:
            output.append(current)
        previous, previous_inside = current, current_inside
    return output


def intersection_area_cm2(first, second):
    """Compute convex-quadrilateral intersection area independently of SAT."""
    polygon, clipper = list(corners(first)), list(corners(second))
    signed = sum(clipper[i][0] * clipper[(i + 1) % 4][1] - clipper[(i + 1) % 4][0] * clipper[i][1]
                 for i in range(4))
    if signed <= 0:
        raise ValueError("clipper must be counterclockwise")
    for index, edge_start in enumerate(clipper):
        polygon = _clip(polygon, edge_start, clipper[(index + 1) % 4])
    if len(polygon) < 3:
        return 0.0
    return abs(sum(polygon[i][0] * polygon[(i + 1) % len(polygon)][1] -
                   polygon[(i + 1) % len(polygon)][0] * polygon[i][1]
                   for i in range(len(polygon))) / 2)


def exact_overlap(first, second):
    return intersection_area_cm2(first, second) > AREA_THRESHOLD_CM2


def main():
    rng = random.Random(SEED)
    counts = {name: {"false_positives": 0, "false_negatives": 0, "reference_positives": 0}
              for name in ("aabb", "sat")}
    touching_only = 0
    diagnostics = []
    classification_counts = {"numerical_near_touch": 0,
                             "corner_ordering_mismatch": 0,
                             "real_disagreement": 0}
    for index in range(SAMPLES):
        first, second = rectangle(rng, f"a{index}"), rectangle(rng, f"b{index}")
        reference = intersection_area_cm2(first, second) > AREA_THRESHOLD_CM2
        touching_only += not reference
        aabb = (first.bounds_xy()[0] < second.bounds_xy()[2] and second.bounds_xy()[0] < first.bounds_xy()[2]
                and first.bounds_xy()[1] < second.bounds_xy()[3] and second.bounds_xy()[1] < first.bounds_xy()[3])
        sat = obb_overlap_xy_sat(first, second)
        exact_area = intersection_area_cm2(first, second)
        sat_points = {tuple(point) for point in sat_corners(first) + sat_corners(second)}
        exact_points = {tuple(point) for point in corners(first) + corners(second)}
        minimum_overlap = minimum_sat_axis_overlap(first, second)
        if sat and exact_area <= AREA_THRESHOLD_CM2:
            if minimum_overlap <= 1e-9:
                classification = "numerical_near_touch"
            elif sat_points != exact_points:
                classification = "corner_ordering_mismatch"
            else:
                classification = "real_disagreement"
            classification_counts[classification] += 1
            diagnostics.append({
                "index": index,
                "first_id": first.id,
                "second_id": second.id,
                "sat_corners_first": [list(point) for point in sat_corners(first)],
                "sat_corners_second": [list(point) for point in sat_corners(second)],
                "exact_corners_first": [list(point) for point in corners(first)],
                "exact_corners_second": [list(point) for point in corners(second)],
                "minimum_sat_axis_overlap_cm": minimum_overlap,
                "exact_intersection_area_cm2": exact_area,
                "classification": classification,
            })
        for name, result in (("aabb", aabb), ("sat", sat)):
            counts[name]["false_positives"] += result and not reference
            counts[name]["false_negatives"] += not result and reference
            counts[name]["reference_positives"] += reference
    print(f"seed={SEED} samples={SAMPLES} threshold_cm2={AREA_THRESHOLD_CM2}")
    for name in ("aabb", "sat"):
        print(name, *(f"{key}={value}" for key, value in counts[name].items()))
    print(f"touching_only={touching_only}")
    print("classification_counts", classification_counts)
    output = Path(__file__).with_name("sat_false_positive_diagnostic.json")
    output.write_text(__import__("json").dumps({
        "seed": SEED,
        "samples": SAMPLES,
        "area_threshold_cm2": AREA_THRESHOLD_CM2,
        "near_touch_axis_overlap_threshold_cm": 1e-9,
        "classification_counts": classification_counts,
        "pairs": diagnostics,
    }, indent=2) + "\n")
    print(f"diagnostic={output}")


if __name__ == "__main__":
    main()

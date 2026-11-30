"""Reference and bounded regeneration for feature-layer terrain."""
from __future__ import annotations
import math
from features import FeatureSet, apply_features
from world_model import Frame
from batch_terrain import apply_terrain_edit

def _feature_bounds(feature):
    x, y = feature.center_cm; r = feature.radius_cm
    if feature.kind == "ridge" and {"ridge_start_cm", "ridge_end_cm"} <= feature.extra.keys():
        points = (feature.extra["ridge_start_cm"], feature.extra["ridge_end_cm"])
        return (min(p[0] for p in points)-r, min(p[1] for p in points)-r,
                max(p[0] for p in points)+r, max(p[1] for p in points)+r)
    return (x-r, y-r, x+r, y+r)

def _edit_bounds(edit):
    x, y = edit["centre_xy"]; r = float(edit["radius_cm"])
    return (x-r, y-r, x+r, y+r)

def _intersects(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]

def _default_transform(unit_cm):
    return {"scale_xyz_cm": [unit_cm, unit_cm, unit_cm], "location_z_cm": 0}

def _apply(base, feature_set, manual_edits, frame, unit_cm, transform, stats=None, window=None):
    result = apply_features(base, feature_set, frame, unit_cm, window=window, stats=stats)
    for edit in manual_edits or ():
        result, _ = apply_terrain_edit(result, transform, frame, edit, window=window, stats=stats)
    return result

def regenerate_full(base, feature_set, manual_edits=(), frame=None, unit_cm=100.0, transform=None, stats=None):
    frame = frame or Frame((0, 0), unit_cm)
    transform = transform or _default_transform(unit_cm)
    return _apply(base, feature_set, manual_edits, frame, unit_cm, transform, stats=stats)

def regenerate_local(base, feature_set_before, feature_set_after, manual_edits=(), region=None,
                     frame=None, unit_cm=100.0, transform=None, previous=None, stats=None):
    frame = frame or Frame((0, 0), unit_cm)
    transform = transform or _default_transform(unit_cm)
    before_by_id = {feature.id: feature for feature in feature_set_before}
    after_by_id = {feature.id: feature for feature in feature_set_after}
    changed_ids = {feature_id for feature_id in (before_by_id.keys() | after_by_id.keys())
                   if before_by_id.get(feature_id) != after_by_id.get(feature_id)}
    changed = [before_by_id[feature_id] for feature_id in changed_ids if feature_id in before_by_id]
    changed += [after_by_id[feature_id] for feature_id in changed_ids if feature_id in after_by_id]
    if tuple(feature.id for feature in feature_set_before) != tuple(feature.id for feature in feature_set_after):
        return regenerate_full(base, feature_set_after, manual_edits, frame, unit_cm, transform, stats)
    if region is not None:
        boxes = [tuple(region)]
    else:
        try:
            boxes = [_feature_bounds(feature) for feature in changed]
        except (AttributeError, TypeError, ValueError):
            # A feature without the required geometry cannot be safely bounded.
            # Compute directly here rather than delegating to regenerate_full.
            return _apply(base, feature_set_after, manual_edits, frame, unit_cm, transform, stats=stats)
    if not boxes:
        return [list(row) for row in (previous if previous is not None else base)]
    if previous is None:
        return _apply(base, feature_set_after, manual_edits, frame, unit_cm, transform, stats=stats)
    expanded = True
    while expanded:
        expanded = False
        current = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        for feature in (*feature_set_before, *feature_set_after):
            bounds = _feature_bounds(feature)
            if _intersects(bounds, current) and bounds not in boxes:
                boxes.append(bounds); expanded = True
    min_x = min(b[0] for b in boxes) - frame.unit_cm; min_y = min(b[1] for b in boxes) - frame.unit_cm
    max_x = max(b[2] for b in boxes) + frame.unit_cm; max_y = max(b[3] for b in boxes) + frame.unit_cm
    bounds = (min_x, min_y, max_x, max_y)
    rows, columns = len(base), len(base[0])
    row_min = max(0, math.floor(frame.world_to_local(0, min_y)[1])); row_max = min(rows-1, math.ceil(frame.world_to_local(0, max_y)[1]))
    col_min = max(0, math.floor(frame.world_to_local(min_x, 0)[0])); col_max = min(columns-1, math.ceil(frame.world_to_local(max_x, 0)[0]))
    result = [row[:] for row in previous]
    window = (row_min, row_max, col_min, col_max)
    order_changed = tuple(feature.id for feature in feature_set_before) != tuple(feature.id for feature in feature_set_after)
    if order_changed:
        composed = apply_features(base, feature_set_after, frame, unit_cm, stats=stats)
    else:
        local_frame = Frame((frame.origin_xy_cm[0] + col_min * frame.unit_cm,
                             frame.origin_xy_cm[1] + row_min * frame.unit_cm), frame.unit_cm)
        cropped = [row[col_min:col_max + 1] for row in base[row_min:row_max + 1]]
        local_window = (0, len(cropped) - 1, 0, len(cropped[0]) - 1)
        composed = apply_features(cropped, feature_set_after, local_frame, unit_cm,
                                  window=local_window, stats=stats)
    for edit in manual_edits or ():
        if _intersects(_edit_bounds(edit), bounds):
            edit_frame, edit_window = (frame, window) if order_changed else (local_frame, local_window)
            composed, _ = apply_terrain_edit(composed, transform, edit_frame, edit, window=edit_window, stats=stats)
    if order_changed:
        return composed
    for row in range(row_min, row_max+1):
        for column in range(col_min, col_max+1): result[row][column] = composed[row-row_min][column-col_min]
    return result

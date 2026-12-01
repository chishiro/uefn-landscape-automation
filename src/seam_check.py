"""Compact terrain edge seam checks."""
def check_seams(tile_a_edge, tile_b_edge, offset_xy_cm, tolerance_cm):
    if len(tile_a_edge) != len(tile_b_edge): raise ValueError("tile edges must have equal lengths")
    diffs = [abs(float(a)-float(b)) for a,b in zip(tile_a_edge,tile_b_edge)]
    if any(not __import__('math').isfinite(x) for x in diffs): raise ValueError('seam values must be finite')
    tol = float(tolerance_cm); mismatches = sum(d > tol for d in diffs)
    return {"max_height_difference_cm": max(diffs, default=0.0), "mismatches_above_tolerance": mismatches,
            "offset_xy_cm": list(offset_xy_cm), "tolerance_cm": tol, "verdict": "pass" if not mismatches else "fail"}

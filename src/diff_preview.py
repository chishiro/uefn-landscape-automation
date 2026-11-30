"""Pure JSON-serialisable scene construction for offline diff previews."""
from __future__ import annotations

import math


_PALETTE = {
    "added": "#55d68a",
    "updated": "#5aa9ff",
    "removed": "#ff6b6b",
    "conflict": "#ffcf5a",
}
_SHAPES = {"added": "circle", "updated": "square", "removed": "cross", "conflict": "diamond"}
_ORDER = ("added", "updated", "removed", "conflicts")


def build_diff_preview(diff, width, height):
    """Return a deterministic canvas scene for a plan diff without performing I/O."""
    if not isinstance(width, int) or isinstance(width, bool) or width < 1:
        raise ValueError("width must be a positive integer")
    if not isinstance(height, int) or isinstance(height, bool) or height < 1:
        raise ValueError("height must be a positive integer")
    if not isinstance(diff, dict):
        raise ValueError("diff must be a mapping")

    records = []
    for key in _ORDER:
        category = "conflict" if key == "conflicts" else key
        values = diff.get(key, [])
        if isinstance(values, dict):
            values = list(values.values())
        for record in values:
            record = dict(record)
            try:
                x = float(record["x_cm"])
                y = float(record["y_cm"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("diff records require x_cm and y_cm") from exc
            if not math.isfinite(x) or not math.isfinite(y):
                raise ValueError("diff positions must be finite")
            records.append((category, x, y, record))

    if records:
        min_x = min(item[1] for item in records)
        max_x = max(item[1] for item in records)
        min_y = min(item[2] for item in records)
        max_y = max(item[2] for item in records)
    else:
        min_x = max_x = min_y = max_y = 0.0
    span_x = max_x - min_x or 1.0
    span_y = max_y - min_y or 1.0

    markers = []
    for category, x, y, record in records:
        marker = {
            "category": category,
            "colour": _PALETTE[category],
            "shape": _SHAPES[category],
            "x": (x - min_x) * width / span_x,
            "y": height - (y - min_y) * height / span_y,
        }
        identifier = record.get("segment", record.get("stable_id", record.get("id")))
        if identifier is not None:
            marker["id"] = identifier
        if category == "conflict":
            marker["reason"] = record.get("reason", "conflict")
        markers.append(marker)
    return {"width": width, "height": height, "markers": markers}

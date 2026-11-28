"""Validation and application of sparse, decimated height edits."""
from __future__ import annotations

import math
from typing import Any

from coords import cm_to_sample


def _dims(build_dims: Any) -> tuple[int, int]:
    if isinstance(build_dims, dict):
        if "height" in build_dims and "width" in build_dims:
            return int(build_dims["height"]), int(build_dims["width"])
        if "rows" in build_dims and "columns" in build_dims:
            return int(build_dims["rows"]), int(build_dims["columns"])
    if isinstance(build_dims, (tuple, list)) and len(build_dims) == 2:
        return int(build_dims[0]), int(build_dims[1])
    raise ValueError("build dimensions must be [height, width]")


def _mapping(doc: dict) -> tuple[list[int], list[int]]:
    mapping = doc.get("decimation_mapping")
    if not isinstance(mapping, dict):
        raise ValueError("decimation_mapping must be an object")
    rows, columns = mapping.get("rows"), mapping.get("columns")
    if not isinstance(rows, list) or not isinstance(columns, list):
        raise ValueError("decimation_mapping requires rows and columns lists")
    return rows, columns


def validate_height_edits(doc: dict, build_dims: Any) -> None:
    """Raise ValueError unless *doc* is a safe height-edit document."""
    if not isinstance(doc, dict) or doc.get("schema_version") != 1:
        raise ValueError("height edits schema_version must be 1")
    full_h, full_w = _dims(build_dims)
    dimensions = doc.get("full_resolution_dimensions")
    if dimensions != [full_w, full_h]:
        raise ValueError("full_resolution_dimensions do not match the build")
    rows, columns = _mapping(doc)
    decimated = doc.get("decimated_dimensions")
    if decimated != [len(columns), len(rows)] or not rows or not columns:
        raise ValueError("decimated dimensions do not match the mapping")
    if rows != sorted(rows) or columns != sorted(columns):
        raise ValueError("decimation mapping must be sorted")
    if rows[0] < 0 or rows[-1] >= full_h or columns[0] < 0 or columns[-1] >= full_w:
        raise ValueError("decimation mapping is outside the build")
    if any(not isinstance(value, int) for value in rows + columns):
        raise ValueError("decimation mapping indices must be integers")
    edits = doc.get("edits", [])
    if not isinstance(edits, list):
        raise ValueError("edits must be a list")
    for edit in edits:
        if not isinstance(edit, dict) or not isinstance(edit.get("row"), int) or not isinstance(edit.get("column"), int):
            raise ValueError("each height edit requires integer row and column")
        if not 0 <= edit["row"] < len(rows) or not 0 <= edit["column"] < len(columns):
            raise ValueError("height edit index is outside the decimated grid")
        delta = edit.get("delta_cm")
        if not isinstance(delta, (int, float)) or isinstance(delta, bool) or not math.isfinite(delta):
            raise ValueError("height edit delta_cm must be finite")


def apply_height_edits(samples: list[list[int]], doc: dict, unit_cm_per_sample_to_cm: float) -> list[list[int]]:
    """Return a copied sample grid with edits spread by nearest mapped sample."""
    height, width = len(samples), len(samples[0]) if samples else 0
    validate_height_edits(doc, [height, width])
    rows, columns = _mapping(doc)
    result = [list(row) for row in samples]
    row_owner = [min(range(len(rows)), key=lambda index: abs(rows[index] - row)) for row in range(height)]
    col_owner = [min(range(len(columns)), key=lambda index: abs(columns[index] - column)) for column in range(width)]
    converted = {}
    for edit in doc["edits"]:
        key = (edit["row"], edit["column"])
        converted[key] = converted.get(key, 0.0) + (cm_to_sample(edit["delta_cm"], 0, unit_cm_per_sample_to_cm) - 32768.0)
    for row in range(height):
        for column in range(width):
            delta = converted.get((row_owner[row], col_owner[column]), 0.0)
            result[row][column] = max(0, min(65535, int(round(samples[row][column] + delta))))
    return result

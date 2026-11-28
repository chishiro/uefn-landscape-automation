"""Offline 8-bit weightmap intermediates derived from biome labels."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from heightmap_png import write_grayscale8


def _shape(labels):
    if not labels or not labels[0] or any(len(row) != len(labels[0]) for row in labels):
        raise ValueError("labels must be a non-empty rectangular grid")
    return len(labels), len(labels[0])


def weightmap_layers(labels, layer_order):
    """Return binary 255/0 masks and the count of labels outside ``layer_order``.

    Binary layers do not resolve overlapping weights or return a winning layer;
    each cell has one biome label and therefore belongs to at most one mask.
    """
    height, width = _shape(labels)
    layers = tuple(layer_order)
    if len(set(layers)) != len(layers):
        raise ValueError("layer_order must not contain duplicates")
    allowed = set(layers)
    masks = {name: [] for name in layers}
    unassigned = 0
    for row in labels:
        for label in row:
            if label not in allowed:
                unassigned += 1
        for name in layers:
            masks[name].append([255 if label == name else 0 for label in row])
    return {"layers": masks, "width": width, "height": height, "unassigned_count": unassigned}


def export_weightmaps(labels, layer_order, output_dir):
    """Write one refusal-safe grayscale PNG per layer and a JSON manifest."""
    result = weightmap_layers(labels, layer_order)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    files = {}
    for layer, rows in result["layers"].items():
        path = output / f"weight_{layer}.png"
        if path.exists():
            raise ValueError(f"refusing to overwrite {path.name}")
        write_grayscale8(path, [bytes(row) for row in rows], result["width"])
        files[path.name] = {"size": path.stat().st_size,
                            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    manifest = {"schema_version": 1, "width": result["width"], "height": result["height"],
                "layers": list(result["layers"]), "unassigned_count": result["unassigned_count"],
                "files": files}
    manifest_path = output / "weightmap_manifest.json"
    if manifest_path.exists():
        raise ValueError("refusing to overwrite weightmap_manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest

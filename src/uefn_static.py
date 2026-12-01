"""Static validation and metadata for offline UEFN export packages."""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
import re

from coords import sample_to_cm
from heightmap_png import read_heightmap_with_depth, _chunks
from world_model import WorldRecord

REQUIRED = ("heightmap.png", "objects.json", "report.json", "UEFN_IMPORT.md")
_SAFE_NAME = re.compile(r"^[A-Za-z0-9_.-]+$")


def landscape_settings(sample_dims, transform, unit):
    width, height = (int(sample_dims[0]), int(sample_dims[1]))
    scale = [float(value) for value in transform["scale_xyz_cm"]]
    location = [float(value) for value in transform["origin_xy_cm"]]
    location.append(float(transform["location_z_cm"]))
    return {
        "heightmap": {"width": width, "height": height},
        "transform": {"origin_cm": location, "location_cm": location,
                       "scale_cm": scale, "unit_cm": float(unit)},
        "sample_to_cm": {"scale_z": scale[2], "location_z": location[2],
                         "sample_offset": 32768.0, "divisor": 128.0,
                         "formula": "location_z + (sample - 32768) * scale_z / 128"},
        "dimension_check": ("recommended" if width == height and width in (505, 1009)
                            else "non_standard"),
        "warnings": ([] if width == height and width in (505, 1009)
                     else ["Heightmap dimensions are not a recommended 505 or 1009 square."]),
    }


def _finding(findings, severity, check, message):
    findings.append({"severity": severity, "check": check, "message": message})


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _manifest_transform(manifest):
    return manifest.get("transform") or manifest.get("landscape", {}).get("transform")


def _obj_findings(path, findings):
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
        vertices, faces = [], []
        for number, line in enumerate(lines, 1):
            fields = line.split()
            if not fields:
                continue
            if fields[0] == "v":
                values = [float(value) for value in fields[1:4]]
                if len(values) != 3 or not all(math.isfinite(value) for value in values):
                    raise ValueError(f"invalid vertex on line {number}")
                vertices.append(values)
            elif fields[0] == "f":
                indices = [int(value.split("/")[0]) for value in fields[1:]]
                if len(indices) < 3 or any(index < 1 or index > len(vertices) for index in indices):
                    raise ValueError(f"out-of-range face on line {number}")
                faces.append(indices)
        if not vertices or not faces:
            raise ValueError("OBJ must contain vertices and faces")
    except (OSError, ValueError, UnicodeError) as exc:
        _finding(findings, "error", "obj_geometry", f"{path.name}: {exc}")


def validate_package_static(package_dir):
    package = Path(package_dir)
    findings = []
    try:
        manifest = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"findings": [{"severity": "error", "check": "manifest", "message": str(exc)}]}
    if manifest.get("schema_version") != 1:
        _finding(findings, "error", "manifest_schema", "schema_version must be 1")
    if manifest.get("verified_in_uefn") is not False:
        _finding(findings, "error", "manifest_verification", "verified_in_uefn must be false")
    files = manifest.get("files", {})
    for name in REQUIRED:
        path, expected = package / name, files.get(name)
        if expected is None or not path.is_file():
            _finding(findings, "error", "required_file", f"missing required file: {name}")
        elif _sha256(path) != expected.get("sha256") or path.stat().st_size != expected.get("size"):
            _finding(findings, "error", "file_integrity", f"manifest mismatch: {name}")
    for name, expected in files.items():
        path = package / name
        if not path.is_file(): _finding(findings, "error", "file_integrity", f"missing listed file: {name}")
        elif _sha256(path) != expected.get("sha256") or path.stat().st_size != expected.get("size"):
            _finding(findings, "error", "file_integrity", f"manifest mismatch: {name}")
    report = {}
    try:
        report = json.loads((package / "report.json").read_text(encoding="utf-8"))
        dims = manifest.get("dimensions") or report.get("heightmap", {}).get("dimensions") or report.get("dimensions")
        if not dims:
            _finding(findings, "error", "report_dimensions", "report.json has no heightmap dimensions")
    except (OSError, ValueError) as exc:
        _finding(findings, "error", "report_json", str(exc))
        dims = None
    width = height = None
    try:
        blob = (package / "heightmap.png").read_bytes()
        chunks = list(_chunks(blob))
        width, height, depth, colour, *_ = __import__("struct").unpack(">IIBBBBB", chunks[0][1])
        if depth != 16 or colour != 0:
            _finding(findings, "error", "heightmap_16bit_grayscale", "heightmap is not 16-bit grayscale")
        if dims and [width, height] != [dims.get("width"), dims.get("height")]:
            _finding(findings, "error", "heightmap_dimensions", "heightmap dimensions do not match report.json")
        if width is not None and not (width == height and width in (505, 1009)):
            _finding(findings, "warning", "dimension_check", "heightmap dimensions are non_standard")
        if depth == 16 and colour == 0:
            read_heightmap_with_depth(package / "heightmap.png", False)
    except (OSError, ValueError, IndexError, TypeError) as exc:
        _finding(findings, "error", "heightmap_16bit_grayscale", str(exc))
    try:
        objects_data = json.loads((package / "objects.json").read_text(encoding="utf-8"))
        object_items = objects_data.get("objects", [])
        ids = {item.get("id") for item in object_items}
        if len(ids) != len(object_items):
            _finding(findings, "error", "sidecar_consistency", "object IDs must be unique")
        for item in object_items:
            if not isinstance(item.get("id"), str) or not _SAFE_NAME.fullmatch(item["id"]):
                _finding(findings, "error", "allowed_name", f"invalid object name: {item.get('id')!r}")
        for item in objects_data.get("objects", []):
            for dependency in item.get("depends_on", []):
                if dependency not in ids:
                    _finding(findings, "error", "object_dependency", f"missing dependency {dependency} for {item.get('id')}")
        world = WorldRecord.from_dict(objects_data)
        transform = _manifest_transform(manifest)
        if not transform or width is None:
            _finding(findings, "error", "object_extent", "manifest transform or heightmap dimensions unavailable")
        else:
            extent_x = (width - 1) * float(transform.get("unit_cm", world.frame.unit_cm))
            extent_y = (height - 1) * float(transform.get("unit_cm", world.frame.unit_cm))
            origin = transform["origin_xy_cm"]
            for record in world.objects:
                min_x, min_y, max_x, max_y = record.bounds_xy()
                if min_x < origin[0] or min_y < origin[1] or max_x > origin[0] + extent_x or max_y > origin[1] + extent_y:
                    _finding(findings, "error", "object_extent", f"object outside heightmap extent: {record.id}")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        _finding(findings, "error", "objects_world_record", str(exc))
    sidecar = package / "sidecar.json"
    if sidecar.exists():
        try:
            sidecar_data = json.loads(sidecar.read_text(encoding="utf-8"))
            if not isinstance(sidecar_data, dict) or not isinstance(sidecar_data.get("config", {}), dict):
                _finding(findings, "error", "sidecar_consistency", "sidecar config must be an object")
        except (OSError, ValueError, UnicodeError) as exc:
            _finding(findings, "error", "sidecar_consistency", str(exc))
    for path in sorted(package.rglob("*.obj")):
        _obj_findings(path, findings)
    settings_path = package / "landscape_settings.json"
    if settings_path.exists():
        try:
            settings = json.loads(settings_path.read_text(encoding="utf-8"))
            expected_transform = _manifest_transform(manifest)
            actual_transform = settings.get("transform", {})
            if (settings.get("heightmap") != {"width": width, "height": height}
                    or actual_transform.get("origin_cm", [])[:2] != expected_transform.get("origin_xy_cm")
                    or actual_transform.get("origin_cm", [None, None, None])[2] != expected_transform.get("location_z_cm")
                    or actual_transform.get("scale_cm") != expected_transform.get("scale_xyz_cm")):
                _finding(findings, "error", "landscape_settings", "landscape_settings.json does not match manifest")
        except (OSError, ValueError, AttributeError) as exc:
            _finding(findings, "error", "landscape_settings", str(exc))
    checks = {}
    for check in ("required_files", "dimensions", "coordinate_bounds", "allowed_names", "sidecar_records"):
        checks[check] = {"status": "fail" if any(f["check"] in {
            "required_file", "heightmap_dimensions", "object_extent", "objects_world_record",
            "sidecar_consistency", "allowed_name"
        } for f in findings) else "pass", "reason": "see findings" if findings else "ok"}
    return {"findings": findings, "checks": checks}


def write_landscape_settings(package_dir):
    package = Path(package_dir)
    target = package / "landscape_settings.json"
    if target.exists():
        raise ValueError("refusing to overwrite landscape_settings.json")
    manifest_path = package / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    report = json.loads((package / "report.json").read_text(encoding="utf-8"))
    dims = manifest.get("dimensions") or report.get("heightmap", {}).get("dimensions") or report["dimensions"]
    transform = _manifest_transform(manifest)
    if not transform:
        raise ValueError("manifest has no transform")
    settings = landscape_settings((dims["width"], dims["height"]), transform, transform.get("unit_cm", 100.0))
    target.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    manifest.setdefault("files", {})[target.name] = {"size": target.stat().st_size, "sha256": _sha256(target)}
    fd, temp_name = tempfile.mkstemp(dir=manifest_path.parent, prefix="manifest.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(manifest, handle, indent=2); handle.write("\n")
        os.replace(temp_name, manifest_path)
    finally:
        if os.path.exists(temp_name): os.unlink(temp_name)
    return settings

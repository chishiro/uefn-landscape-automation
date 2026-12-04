#!/usr/bin/env python3
"""Config-driven, non-destructive UEFN landscape heightmap automation.

Offline only. Does not connect to, edit, or launch UEFN/Unreal Editor.
Standard library only; supports arbitrary dimensions of 16-bit gray PNGs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
from typing import Any

from heightmap_png import read_heightmap, read_heightmap_with_depth, write_heightmap, write_rgb
from shore_distance import euclidean_distance_to_land
from shore_distance import euclidean_distance_to_land_scipy
from backend import select_backend
from terrain_generator import TERRAIN_DEFAULTS, generate_heightmap
from world_model import Frame, WorldRecord
from constraints import TOLERANCES_BY_KIND, validate_contact_judgement
from incremental import apply_update, plan_dict, plan_update
from coords import sample_to_cm
from height_edits import apply_height_edits

OUTPUT_NAMES = ("heightmap.png", "preview.png", "difference.png", "report.json", "report.md")
RECOMMENDED_DIMENSIONS = (505, 1009)
REPO_ROOT = Path(__file__).resolve().parents[1]
PRESETS_DIR = REPO_ROOT / "examples" / "presets"


def _object(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a JSON object")
    return value


def _number(value: Any, name: str, minimum: float | None = None,
            maximum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if minimum is not None and value < minimum or maximum is not None and value > maximum:
        raise ValueError(f"{name} must be within {minimum}..{maximum}")
    return float(value)


def _pair(value: Any, name: str) -> tuple[float, float]:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{name} must contain two numbers")
    return (_number(value[0], name + "[0]"), _number(value[1], name + "[1]"))


def _smoothstep(a: float, b: float, x: float) -> float:
    t = max(0.0, min(1.0, (x-a)/(b-a)))
    return t*t*(3.0 - 2.0*t)


def load_config(path: str | Path) -> dict[str, Any]:
    """Parse and validate an explicit JSON job configuration."""
    raw = _object(json.loads(Path(path).read_text(encoding="utf-8")), "config")
    if raw.get("schema_version") != 1:
        raise ValueError("schema_version must be 1")
    if "world_model_version" in raw and raw["world_model_version"] != 1:
        raise ValueError("world_model_version must be 1 when provided")
    input_config = _object(raw.get("input", {}), "input")
    if not isinstance(input_config.get("allow_8bit_scaling", False), bool):
        raise ValueError("input.allow_8bit_scaling must be bool")
    land = _object(raw.get("landscape"), "landscape")
    transform = _object(land.get("transform"), "landscape.transform")
    origin = transform.get("origin_xy_cm")
    scale = transform.get("scale_xyz_cm")
    _pair(origin, "origin_xy_cm")
    if not isinstance(scale, list) or len(scale) != 3:
        raise ValueError("scale_xyz_cm must contain three numbers")
    for index, entry in enumerate(scale):
        _number(entry, f"scale_xyz_cm[{index}]", minimum=0.00001)
    _number(transform.get("location_z_cm"), "location_z_cm")
    if land.get("row_zero_world_y") not in ("min", "max"):
        raise ValueError("row_zero_world_y must be explicitly set to 'min' or 'max'")
    ocean = _object(raw.get("ocean"), "ocean")
    _number(ocean.get("sea_level_sample"), "sea_level_sample", 0, 65535)
    _number(ocean.get("land_threshold_offset_samples"), "land_threshold_offset_samples", 0, 65535)
    operation = _object(raw.get("operation"), "operation")
    if operation.get("type") != "deepen_seabed":
        raise ValueError("Only operation.type='deepen_seabed' is currently implemented")
    for field in ("shore_start_m", "shore_full_depth_m", "boundary_start_m", "boundary_end_m"):
        _number(operation.get(field), field, 0)
    if operation["shore_full_depth_m"] <= operation["shore_start_m"]:
        raise ValueError("shore_full_depth_m must be > shore_start_m")
    if operation["boundary_end_m"] <= operation["boundary_start_m"]:
        raise ValueError("boundary_end_m must be > boundary_start_m")
    for field in ("shore_extra_samples", "boundary_extra_samples"):
        _number(operation.get(field), field, 0, 65535)
    _number(operation.get("edge_target_sample"), "edge_target_sample", 0, 65535)
    if operation["edge_target_sample"] >= ocean["sea_level_sample"]:
        raise ValueError("edge_target_sample must be below sea_level_sample")
    if ocean["sea_level_sample"] + ocean["land_threshold_offset_samples"] > 65535:
        raise ValueError("Sea cutoff exceeds maximum 16-bit sample")
    regions = raw.get("protected_regions", [])
    if not isinstance(regions, list):
        raise ValueError("protected_regions must be an array")
    for index, region in enumerate(regions):
        region = _object(region, f"protected_regions[{index}]")
        if region.get("shape") not in ("circle", "ellipse"):
            raise ValueError(f"protected_regions[{index}].shape must be circle or ellipse")
        if region.get("coordinate_space") not in ("world_cm", "pixel"):
            raise ValueError(f"protected_regions[{index}].coordinate_space must be world_cm or pixel")
        _pair(region.get("center"), f"protected_regions[{index}].center")
        radius = region.get("radius_m")
        if region["shape"] == "circle":
            _number(radius, f"protected_regions[{index}].radius_m", 0.00001)
        else:
            rx, ry = _pair(radius, f"protected_regions[{index}].radius_m")
            if rx <= 0 or ry <= 0:
                raise ValueError("Ellipse radii must be positive")
    check_list = raw.get("orientation_checks", [])
    if not isinstance(check_list, list):
        raise ValueError("orientation_checks must be an array")
    for index, check in enumerate(check_list):
        check = _object(check, f"orientation_checks[{index}]")
        _pair(check.get("world_xy_cm"), f"orientation_checks[{index}].world_xy_cm")
        _number(check.get("expected_z_cm"), "expected_z_cm")
        _number(check.get("tolerance_cm"), "tolerance_cm", minimum=0)
    validation = _object(raw.get("validation", {}), "validation")
    if not isinstance(validation.get("require_all_edges_below_sea", True), bool):
        raise ValueError("validation.require_all_edges_below_sea must be bool")
    validate_contact_judgement(raw.get("contact_judgement"))
    return raw


def validate_config_errors(path: str | Path) -> list[dict[str, str]]:
    """Return all independently detectable configuration errors."""
    errors: list[dict[str, str]] = []
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [{"path": "config", "message": str(exc)}]
    if not isinstance(raw, dict):
        return [{"path": "config", "message": "must be a JSON object"}]

    def add(path_name: str, message: str) -> None:
        errors.append({"path": path_name, "message": message})

    if raw.get("schema_version") != 1:
        add("schema_version", "schema_version must be 1")
    if "world_model_version" in raw and raw["world_model_version"] != 1:
        add("world_model_version", "world_model_version must be 1 when provided")
    land = raw.get("landscape")
    if not isinstance(land, dict):
        add("landscape", "landscape must be an object")
    else:
        if land.get("row_zero_world_y") not in ("min", "max"):
            add("landscape.row_zero_world_y", "row_zero_world_y must be explicitly set to 'min' or 'max'")
        transform = land.get("transform")
        if not isinstance(transform, dict):
            add("landscape.transform", "landscape.transform must be an object")
        else:
            for key in ("origin_xy_cm", "scale_xyz_cm", "location_z_cm"):
                if key not in transform:
                    add(f"landscape.transform.{key}", f"{key} is required")
    ocean = raw.get("ocean")
    if not isinstance(ocean, dict):
        add("ocean", "ocean must be an object")
    else:
        for key in ("sea_level_sample", "land_threshold_offset_samples"):
            if key not in ocean:
                add(f"ocean.{key}", f"{key} is required")
    operation = raw.get("operation")
    if not isinstance(operation, dict):
        add("operation", "operation must be an object")
    else:
        for key in ("type", "shore_start_m", "shore_full_depth_m", "boundary_start_m", "boundary_end_m", "shore_extra_samples", "boundary_extra_samples", "edge_target_sample"):
            if key not in operation:
                add(f"operation.{key}", f"{key} is required")
    if isinstance(land, dict) and isinstance(land.get("transform"), dict):
        transform = land["transform"]
        for key, value in transform.items():
            if key in {"origin_xy_cm", "scale_xyz_cm"} and isinstance(value, list):
                for index, item in enumerate(value):
                    if isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(item):
                        add(f"landscape.transform.{key}[{index}]", "must be a finite number")
            elif key == "location_z_cm" and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)):
                add("landscape.transform.location_z_cm", "must be a finite number")
    if isinstance(ocean, dict):
        for key in ("sea_level_sample", "land_threshold_offset_samples"):
            value = ocean.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                add(f"ocean.{key}", "must be a finite number")
    if isinstance(operation, dict):
        for key in ("shore_start_m", "shore_full_depth_m", "boundary_start_m", "boundary_end_m", "shore_extra_samples", "boundary_extra_samples", "edge_target_sample"):
            value = operation.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                add(f"operation.{key}", "must be a finite number")
    for index, region in enumerate(raw.get("protected_regions", []) if isinstance(raw.get("protected_regions", []), list) else []):
        if isinstance(region, dict) and isinstance(region.get("center"), list):
            for axis, value in enumerate(region["center"]):
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                    add(f"protected_regions[{index}].center[{axis}]", "must be a finite number")
    try:
        load_config(path)
    except (ValueError, KeyError, TypeError) as exc:
        message = str(exc)
        if not any(item["message"] in message or message in item["message"] for item in errors):
            add(message.split(" must", 1)[0].split(" only", 1)[0], message)
    return errors


def _preset_path(name: str) -> Path:
    if not isinstance(name, str) or not name or any(
        not (char.isascii() and (char.isalnum() or char in "-_")) for char in name
    ):
        raise ValueError("Preset name must contain only letters, digits, '-' and '_'")
    return PRESETS_DIR / f"{name}.json"


def _config_path_from_args(args) -> str | Path:
    if args.config is not None:
        return args.config
    path = _preset_path(args.preset)
    if not path.is_file():
        raise ValueError(f"Unknown preset: {args.preset}")
    return path


def _world_to_pixel(x: float, y: float, config: dict[str, Any],
                    width: int, height: int, reverse: bool = False) -> tuple[float, float]:
    land = config["landscape"]
    trans = land["transform"]
    ox, oy = trans["origin_xy_cm"]
    sx, sy, _ = trans["scale_xyz_cm"]
    u = (x-ox)/sx
    low_row = (y-oy)/sy
    top_low = (land["row_zero_world_y"] == "min") != reverse
    return u, low_row if top_low else (height - 1 - low_row)


def _world_height(sample: int, config: dict[str, Any]) -> float:
    transform = config["landscape"]["transform"]
    return transform["location_z_cm"] + ((sample - 32768) * transform["scale_xyz_cm"][2] / 128.0)


def verify_orientation(source: list[list[int]], config: dict[str, Any]) -> dict[str, Any]:
    """Never claim row orientation was measured when no checks were supplied."""
    checks = config.get("orientation_checks", [])
    if not checks:
        return {"status": "configured_not_independently_verified", "checks": 0}
    width, height = len(source[0]), len(source)
    chosen_errors = []
    opposite_errors = []
    opposite_passes = []
    details = []
    for check in checks:
        x, y = check["world_xy_cm"]
        for reverse, results in ((False, chosen_errors), (True, opposite_errors)):
            u, v = _world_to_pixel(x, y, config, width, height, reverse)
            ui, vi = round(u), round(v)
            if not (0 <= ui < width and 0 <= vi < height):
                raise ValueError("Orientation check position lies outside input heightmap")
            z_cm = _world_height(source[vi][ui], config)
            results.append(abs(z_cm - check["expected_z_cm"]))
        opposite_passes.append(opposite_errors[-1] <= check["tolerance_cm"])
        details.append({
            "world_xy_cm": [round(x, 3), round(y, 3)],
            "expected_z_cm": round(check["expected_z_cm"], 3),
            "configured_error_cm": round(chosen_errors[-1], 3),
            "opposite_error_cm": round(opposite_errors[-1], 3),
            "tolerance_cm": round(check["tolerance_cm"], 3),
        })
        if chosen_errors[-1] > check["tolerance_cm"]:
            raise ValueError(f"Orientation check failed at ({x}, {y}) cm: error "
                             f"{chosen_errors[-1]:.3f} cm > {check['tolerance_cm']} cm")
    # Passing control points cannot distinguish row order if both directions fit.
    status = ("control_points_consistent_but_orientation_ambiguous"
              if all(opposite_passes) else "verified_against_supplied_control_points")
    return {"status": status, "checks": len(checks),
            "max_error_cm": max(chosen_errors),
            "opposite_orientation_max_error_cm": max(opposite_errors),
            "details": details}


def dimension_diagnostics(width: int, height: int) -> dict[str, Any]:
    """Report dimension guidance without affecting job pass/fail status."""
    warnings = []
    if width != height:
        warnings.append("Heightmap is not square.")
    if width != height or width not in RECOMMENDED_DIMENSIONS:
        warnings.append("Dimensions are not one of the recommended UEFN sizes: "
                        f"{', '.join(map(str, RECOMMENDED_DIMENSIONS))}.")
    return {"width": width, "height": height,
            "recommended": not warnings, "warnings": warnings}


def protection_mask(width: int, height: int, config: dict[str, Any]) -> list[list[bool]]:
    result = [[False] * width for _ in range(height)]
    trans = config["landscape"]["transform"]
    step_x, step_y = trans["scale_xyz_cm"][0] / 100.0, trans["scale_xyz_cm"][1] / 100.0
    for region in config.get("protected_regions", []):
        cx, cy = region["center"]
        if region["coordinate_space"] == "world_cm":
            cx, cy = _world_to_pixel(cx, cy, config, width, height)
        radii = (region["radius_m"], region["radius_m"]) if region["shape"] == "circle" else region["radius_m"]
        rx, ry = radii
        min_u = max(0, math.floor(cx - rx/step_x))
        max_u = min(width-1, math.ceil(cx + rx/step_x))
        min_v = max(0, math.floor(cy - ry/step_y))
        max_v = min(height-1, math.ceil(cy + ry/step_y))
        for v in range(min_v, max_v+1):
            for u in range(min_u, max_u+1):
                if (((u-cx)*step_x/rx)**2 + ((v-cy)*step_y/ry)**2) <= 1:
                    result[v][u] = True
    return result


def analyze(source: list[list[int]], config: dict[str, Any], backend="python"):
    height, width = len(source), len(source[0])
    ocean = config["ocean"]
    threshold = ocean["sea_level_sample"] + ocean["land_threshold_offset_samples"]
    land = [[sample > threshold for sample in row] for row in source]
    sx, sy, _ = config["landscape"]["transform"]["scale_xyz_cm"]
    distance = (euclidean_distance_to_land_scipy(land, sx/100.0, sy/100.0)
                if backend == "scipy" else euclidean_distance_to_land(land, sx/100.0, sy/100.0))
    mask = protection_mask(width, height, config)
    return land, distance, mask


def generate(source: list[list[int]], config: dict[str, Any], land, distance, mask):
    height, width = len(source), len(source[0])
    op = config["operation"]
    sx, sy, _ = config["landscape"]["transform"]["scale_xyz_cm"]
    output = [row[:] for row in source]
    for v in range(height):
        for u in range(width):
            if land[v][u] or mask[v][u]:
                continue
            shoreline = op["shore_extra_samples"] * _smoothstep(
                op["shore_start_m"], op["shore_full_depth_m"], distance[v][u]
            )
            boundary_distance = min(u*sx, (width-1-u)*sx, v*sy, (height-1-v)*sy)/100.0
            boundary = op["boundary_extra_samples"] * (1.0 - _smoothstep(
                op["boundary_start_m"], op["boundary_end_m"], boundary_distance
            ))
            extra = round(max(shoreline, boundary))
            output[v][u] = max(0, source[v][u] - extra)
            if u in (0, width-1) or v in (0, height-1):
                # Never raise a pixel, even if the requested edge target is higher.
                output[v][u] = min(output[v][u], int(op["edge_target_sample"]))
    return output


def validate(source: list[list[int]], output: list[list[int]], config, land, mask,
             expected: list[list[int]] | None = None) -> dict[str, Any]:
    height, width = len(source), len(source[0])
    if len(output) != height or any(len(row) != width for row in output):
        raise ValueError("Output dimensions do not match the original heightmap")
    if expected is not None and (len(expected) != height or any(len(row) != width for row in expected)):
        raise ValueError("Expected output dimensions do not match the original heightmap")
    changed = 0
    max_deepening = 0
    protected_count = 0
    water_count = 0
    editable_water_count = 0
    expected_errors = 0
    protected_errors = 0
    land_errors = 0
    raised_errors = 0
    for v in range(height):
        for u in range(width):
            before, after = source[v][u], output[v][u]
            if mask[v][u]:
                protected_count += 1
                protected_errors += before != after
            if land[v][u]:
                land_errors += before != after
            else:
                water_count += 1
                if not mask[v][u]:
                    editable_water_count += 1
            if expected is not None:
                expected_errors += after != expected[v][u]
            raised_errors += after > before
            if before != after:
                changed += 1
                max_deepening = max(max_deepening, before-after)
    sea = config["ocean"]["sea_level_sample"]
    edge_values = [output[v][u] for v in range(height) for u in range(width)
                   if v in (0, height-1) or u in (0, width-1)]
    report = {
        "width": width, "height": height,
        "source_range": [min(map(min, source)), max(map(max, source))],
        "output_range": [min(map(min, output)), max(map(max, output))],
        "changed_samples": changed, "water_source_samples": water_count,
        "editable_water_samples": editable_water_count,
        "protected_samples": protected_count, "max_deepening_samples": max_deepening,
        "protected_changed_samples": protected_errors,
        "land_changed_samples": land_errors, "raised_samples": raised_errors,
        "edge_sample_range": [min(edge_values), max(edge_values)],
        "edges_below_sea": max(edge_values) < sea,
        "sea_level_sample": sea,
    }
    failures = []
    if protected_errors:
        failures.append(f"{protected_errors} protected samples were changed")
    if land_errors:
        failures.append(f"{land_errors} land samples were changed")
    if raised_errors:
        failures.append(f"{raised_errors} samples were raised")
    if config.get("validation", {}).get("require_all_edges_below_sea", True) and not report["edges_below_sea"]:
        failures.append("one or more boundary pixels are at/above sea level")
    if not editable_water_count:
        failures.append("no editable water pixels found")
    if expected is not None:
        report["expected_mismatched_samples"] = expected_errors
        if expected_errors:
            failures.append(f"{expected_errors} samples differ from the expected generated heightmap")
    report["passed"] = not failures
    report["failures"] = failures
    return report


def _previews(source, output, sea):
    width = len(source[0])
    lower, upper = min(map(min, output)), max(map(max, output))
    delta_max = max(max(a-b for a, b in zip(old, new)) for old, new in zip(source, output))
    preview, diff = [], []
    for before_row, after_row in zip(source, output):
        a, b = bytearray(), bytearray()
        for before, after in zip(before_row, after_row):
            if after <= sea:
                t = (after-lower) / max(1, sea-lower)
                color = (int(16 + t*22), int(44 + t*65), int(86 + t*77))
            else:
                t = (after-sea) / max(1, upper-sea)
                color = (int(58 + t*100), int(112 + t*83), int(52 + t*77))
            a.extend(color)
            d = (before-after) / max(1, delta_max)
            b.extend((int(d*50), int(d*137), int(d*255)) if d else (15, 22, 28))
        preview.append(bytes(a))
        diff.append(bytes(b))
    return preview, diff, width


def _markdown_report(report: dict[str, Any], config: dict[str, Any]) -> str:
    s = report["statistics"]
    orient = report["orientation"]
    config_source = report.get("config_source")
    sea = config["ocean"]["sea_level_sample"]
    status = "PASS" if s["passed"] else "FAIL"
    failures = ", ".join(s["failures"]) if s["failures"] else "None"
    dimensions = report["dimensions"]
    dimensions_line = (f"- Dimensions: **{'recommended' if dimensions['recommended'] else 'not recommended'}**"
                       + (f" ({'; '.join(dimensions['warnings'])})" if dimensions["warnings"] else "")
                       + "\n")
    orientation_details = "".join(
        f"  - Check {index}: world XY {detail['world_xy_cm']}, expected Z "
        f"{detail['expected_z_cm']} cm, configured error {detail['configured_error_cm']} cm, "
        f"opposite error {detail['opposite_error_cm']} cm, tolerance {detail['tolerance_cm']} cm\n"
        for index, detail in enumerate(orient.get("details", []), 1)
    )
    return "".join([
        f"# Heightmap generation report\n\n",
            f"- Job: {config.get('name', 'Unnamed job')}\n",
            (f"- Configuration source: {config_source}\n" if config_source else ""),
            ("- Warning: preset configurations use synthetic transform and sea-level values. Do not use them for a real island without replacing them with measured values.\n"
             if config_source and config_source.startswith('preset:') else ""),
            f"- Status: **{status}**\n",
            f"- Input SHA-256: `{report['input_sha256']}`\n",
            f"- Input dimensions: {s['width']} × {s['height']} ({report['input_bit_depth']}-bit grayscale PNG)\n",
            ("- Input bit depth: 16-bit\n" if report['input_bit_depth'] == 16 else
             "- Input bit depth: 8-bit, samples scaled x257 (allow_8bit_scaling)\n"
             "- Warning: 8-bit input has only 256 height steps; expect terracing on the imported landscape.\n"),
            f"- Output dimensions: {s['width']} × {s['height']} (16-bit grayscale PNG)\n",
            dimensions_line,
            f"- Row-0 direction: **{config['landscape']['row_zero_world_y']} world Y**\n",
            f"- Orientation verification: **{orient['status']}** ({orient['checks']} checks)\n",
            orientation_details,
            f"- Sea level: sample {sea}; world Z {(_world_height(sea, config)):.3f} cm according to configured transform\n",
            f"- Input samples: {s['source_range']}\n",
            f"- Output samples: {s['output_range']}\n",
            f"- Changed samples: {s['changed_samples']}\n",
            f"- Editable water samples: {s['editable_water_samples']}\n",
            f"- Max deepening: {s['max_deepening_samples']} samples\n",
            f"- Protected samples: {s['protected_samples']}; changed: {s['protected_changed_samples']}\n",
            f"- Source land samples modified: {s['land_changed_samples']}\n",
            f"- Samples accidentally raised: {s['raised_samples']}\n",
            f"- Edge sample range: {s['edge_sample_range']}; strictly below sea: {s['edges_below_sea']}\n",
            f"- Failures: {failures}\n\n",
            "## Interpretation and limits\n\n",
            "- Euclidean shoreline distances are measured to nearest **land sample centre**, "
            "using the configured XY pixel scales.\n",
            "- If control points fit both directions, row orientation remains **ambiguous**.\n",
            "- Without orientation control points, row direction is **configured, not independently verified**.\n",
            "- This report verifies PNG samples, not live UEFN actors, proxies, materials, or water height.\n",
            "- Preview and difference files are for review only; import `heightmap.png`, not the RGB previews.\n",
            "- Back up the island and check dimensions, transform, protected areas, and coastline before manual re-import.\n",
    ])


def _get_context(input_path, config_path, backend="python"):
    config = load_config(config_path)
    source, digest, bit_depth = read_heightmap_with_depth(
        input_path, config.get("input", {}).get("allow_8bit_scaling", False))
    orient = verify_orientation(source, config)
    land, distance, mask = analyze(source, config, backend)
    return config, source, digest, bit_depth, orient, land, distance, mask


def _fail_on_invalid(report):
    if not report["passed"]:
        raise ValueError("Validation failed: " + "; ".join(report["failures"]))


def _run_generate(args):
    backend = select_backend(args.backend)
    config, source, digest, bit_depth, orientation, land, distance, mask = _get_context(args.input, args.config, backend)
    result = generate(source, config, land, distance, mask)
    statistics = validate(source, result, config, land, mask)
    _fail_on_invalid(statistics)
    dimensions = dimension_diagnostics(statistics["width"], statistics["height"])
    report = {"input_sha256": digest, "input_bit_depth": bit_depth,
              "sample_conversion": "x257" if bit_depth == 8 else None,
              "orientation": orientation, "statistics": statistics,
              "dimensions": dimensions,
              "config_source": args.config_source,
              "operation": config["operation"], "row_zero_world_y": config["landscape"]["row_zero_world_y"]}
    if args.dry_run:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    if args.output_dir is None:
        raise ValueError("--output-dir is required unless --dry-run is used")
    output_dir = Path(args.output_dir)
    input_resolved = Path(args.input).resolve()
    paths = [output_dir / name for name in OUTPUT_NAMES]
    if any(p.resolve() == input_resolved for p in paths):
        raise ValueError("Output paths must never overwrite the input heightmap")
    existing = [p for p in paths if p.exists()]
    if existing and not args.force:
        raise ValueError("Outputs already exist; use a new --output-dir, or --force: "
                         + ", ".join(str(p) for p in existing))
    output_dir.mkdir(parents=True, exist_ok=True)
    write_heightmap(paths[0], result)
    preview, difference, width = _previews(source, result, config["ocean"]["sea_level_sample"])
    write_rgb(paths[1], preview, width)
    write_rgb(paths[2], difference, width)
    paths[3].write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    paths[4].write_text(_markdown_report(report, config), encoding="utf-8")
    print(json.dumps({"status": "PASS", "output_dir": str(output_dir),
                      "changed_samples": statistics["changed_samples"],
                      "orientation": orientation["status"]}, ensure_ascii=False))


def _generate_job(input_path, config_path, output_dir, force=False):
    """Run generation without CLI output, for one batch job."""
    config, source, digest, bit_depth, orientation, land, distance, mask = _get_context(input_path, config_path)
    result = generate(source, config, land, distance, mask)
    statistics = validate(source, result, config, land, mask)
    _fail_on_invalid(statistics)
    dimensions = dimension_diagnostics(statistics["width"], statistics["height"])
    report = {"input_sha256": digest, "input_bit_depth": bit_depth,
              "sample_conversion": "x257" if bit_depth == 8 else None,
              "orientation": orientation, "statistics": statistics,
              "dimensions": dimensions,
              "operation": config["operation"], "row_zero_world_y": config["landscape"]["row_zero_world_y"]}
    output_dir = Path(output_dir)
    input_resolved = Path(input_path).resolve()
    paths = [output_dir / name for name in OUTPUT_NAMES]
    if any(p.resolve() == input_resolved for p in paths):
        raise ValueError("Output paths must never overwrite the input heightmap")
    existing = [p for p in paths if p.exists()]
    if existing and not force:
        raise ValueError("Outputs already exist; use a new output directory, or --force: "
                         + ", ".join(str(p) for p in existing))
    output_dir.mkdir(parents=True, exist_ok=True)
    write_heightmap(paths[0], result)
    preview, difference, width = _previews(source, result, config["ocean"]["sea_level_sample"])
    write_rgb(paths[1], preview, width)
    write_rgb(paths[2], difference, width)
    paths[3].write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    paths[4].write_text(_markdown_report(report, config), encoding="utf-8")
    return report


def _valid_job_name(name):
    return isinstance(name, str) and bool(name) and all(
        char.isascii() and (char.isalnum() or char in "-_") for char in name
    )


def _run_batch(args):
    manifest_path = Path(args.manifest).resolve()
    manifest = _object(json.loads(manifest_path.read_text(encoding="utf-8")), "manifest")
    if manifest.get("schema_version") != 1:
        raise ValueError("manifest schema_version must be 1")
    jobs = manifest.get("jobs")
    if not isinstance(jobs, list):
        raise ValueError("manifest jobs must be an array")
    manifest_dir = manifest_path.parent
    output_root = Path(args.output_root)
    names = []
    for index, job in enumerate(jobs):
        job = _object(job, f"jobs[{index}]")
        name = job.get("name")
        if not _valid_job_name(name):
            raise ValueError(f"jobs[{index}].name must contain only letters, digits, '-' and '_'")
        if name in names:
            raise ValueError(f"Duplicate job name: {name}")
        names.append(name)
        if not isinstance(job.get("input"), str) or not isinstance(job.get("config"), str):
            raise ValueError(f"jobs[{index}] input and config must be strings")
    output_root.mkdir(parents=True, exist_ok=True)
    entries = []
    for job in jobs:
        name = job["name"]
        entry = {"name": name, "status": "FAIL", "error": None,
                 "changed_samples": None, "orientation": None, "dimension_warnings": []}
        try:
            report = _generate_job(manifest_dir / job["input"], manifest_dir / job["config"],
                                   output_root / name, args.force)
            entry.update(status="PASS", changed_samples=report["statistics"]["changed_samples"],
                         orientation=report["orientation"]["status"],
                         dimension_warnings=report["dimensions"]["warnings"])
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            entry["error"] = str(exc)
        entries.append(entry)
    batch_report = {"schema_version": 1, "jobs": entries}
    (output_root / "batch_report.json").write_text(
        json.dumps(batch_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Batch generation report", "", "| Job | Status | Changed samples | Orientation | Dimension warnings | Error |",
             "| --- | --- | ---: | --- | --- | --- |"]
    for entry in entries:
        warnings = "; ".join(entry["dimension_warnings"]) or "None"
        error = entry["error"] or "None"
        lines.append(f"| {entry['name']} | {entry['status']} | {entry['changed_samples'] if entry['changed_samples'] is not None else '—'} | "
                     f"{entry['orientation'] or '—'} | {warnings} | {error} |")
    (output_root / "batch_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS" if all(e["status"] == "PASS" for e in entries) else "FAIL",
                      "output_root": str(output_root)}, ensure_ascii=False))
    if any(e["status"] != "PASS" for e in entries):
        raise ValueError("One or more batch jobs failed")


def _run_validate(args):
    config, source, digest, bit_depth, orientation, land, distance, mask = _get_context(args.input, args.config)
    candidate, candidate_hash = read_heightmap(args.candidate)
    # Recompute the expected pixels from the unmodified input and job configuration.
    # Sample-invariant checks alone cannot catch an incorrectly deepened seabed.
    expected = generate(source, config, land, distance, mask)
    result = validate(source, candidate, config, land, mask, expected=expected)
    print(json.dumps({"input_sha256": digest, "candidate_sha256": candidate_hash,
                      "orientation": orientation, "statistics": result}, ensure_ascii=False, indent=2))
    _fail_on_invalid(result)


def _run_generate_terrain(args):
    config_path = Path(args.terrain_config)
    config = _object(json.loads(config_path.read_text(encoding="utf-8")), "terrain config")
    if config.get("schema_version") != 1:
        raise ValueError("terrain config schema_version must be 1")
    for key in ("name", "width", "height", "seed", "terrain"):
        if key not in config:
            raise ValueError(f"terrain config requires {key}")
    if not isinstance(config["name"], str) or not isinstance(config["terrain"], str):
        raise ValueError("name and terrain must be strings")
    params = config.get("params", {})
    if not isinstance(params, dict):
        raise ValueError("params must be an object")
    effective = dict(TERRAIN_DEFAULTS.get(config["terrain"], {}))
    effective.update(params)
    rows = generate_heightmap(config["width"], config["height"], config["seed"], config["terrain"], params)
    output = Path(args.output)
    if output.exists() and not args.force:
        raise ValueError(f"refusing to overwrite existing output: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    write_heightmap(output, rows)
    sidecar = Path(args.sidecar_output) if args.sidecar_output else output.with_suffix(output.suffix + ".json")
    sidecar.write_text(json.dumps({"config": config, "seed": config["seed"],
                                   "effective_parameters": effective,
                                   "output_sha256": hashlib.sha256(output.read_bytes()).hexdigest()},
                                  indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "sidecar": str(sidecar)}, ensure_ascii=False))


def _run_update_world(args):
    config = _object(json.loads(Path(args.world_config).read_text(encoding="utf-8")), "world config")
    existing = Path(args.existing_output)
    old, _ = read_heightmap(existing / "heightmap.png")
    world = WorldRecord.from_dict(json.loads((existing / "objects.json").read_text(encoding="utf-8")))
    transform = config["transform"]
    frame = world.frame
    edit = _object(json.loads(Path(args.edit).read_text(encoding="utf-8")), "edit")
    if "replacement_heightmap" in edit:
        new, _ = read_heightmap(edit["replacement_heightmap"])
    else:
        new = [list(row) for row in old]
        for item in edit.get("rectangles", []):
            bounds = item.get("bounds", item.get("rectangle"))
            if not isinstance(bounds, list) or len(bounds) != 4:
                raise ValueError("edit rectangles require bounds [min_column, min_row, max_column, max_row]")
            min_c, min_r, max_c, max_r = map(int, bounds)
            delta = int(item["sample_delta"])
            if min_c < 0 or min_r < 0 or max_r >= len(new) or max_c >= len(new[0]) or min_c > max_c or min_r > max_r:
                raise ValueError("edit rectangle is outside the heightmap")
            for row in range(min_r, max_r + 1):
                for column in range(min_c, max_c + 1):
                    new[row][column] = max(0, min(65535, new[row][column] + delta))
    protected = tuple(__import__("world_build")._bounds(item) for item in config.get("protected_regions", []))
    margin = float(edit.get("margin_cm", config.get("update_margin_cm", 0.0)))
    if args.dry_run:
        print(json.dumps(plan_dict(plan_update(old, new, transform, frame, world.objects, margin)), indent=2))
        return
    output = Path(args.output_dir)
    if output.exists():
        raise ValueError("output directory already exists; update-world requires a new directory")
    result = apply_update(old, new, transform, frame, world.objects, config["sea_level_sample"],
                          TOLERANCES_BY_KIND, protected, margin)
    output.mkdir(parents=True)
    write_heightmap(output / "heightmap.png", new)
    (output / "objects.json").write_text(json.dumps(WorldRecord(frame, result["records"]).to_dict(), indent=2) + "\n", encoding="utf-8")
    report = {"plan": plan_dict(result["plan"]), "actions": result["actions"],
              "action_counts": {action: list(result["actions"].values()).count(action) for action in sorted(set(result["actions"].values()))},
              "before_validation": result["before"], "after_validation": result["after"]}
    (output / "update_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output / "update_report.md").write_text("# Incremental update report\n\n" +
        f"- Changed cells: {result['plan'].changed_cell_count}\n- Affected objects: {len(result['plan'].affected_ids) + len(result['plan'].fixed_affected_ids)}\n- Passed after update: {result['after']['passed']}\n\nManual UEFN import is not verified.\n", encoding="utf-8")
    print(json.dumps({"status": "PASS" if result["after"]["passed"] else "FAIL", "output_dir": str(output)}, ensure_ascii=False))
    if not result["after"]["passed"]:
        raise ValueError("update validation failed")


def _run_validate_world_edit(args):
    from constraints import validate_world
    from surface_query import HeightmapGround
    data = json.loads(Path(args.edited).read_text(encoding="utf-8"))
    world = WorldRecord.from_dict(data)
    result = {"object_count": len(world.objects), "passed": True}
    if args.build_dir:
        build = Path(args.build_dir)
        samples, _ = read_heightmap(build / "heightmap.png")
        sidecar_path = build / "sidecar.json"
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8")) if sidecar_path.exists() else {}
        transform = sidecar.get("config", {}).get("transform", {})
        if not transform:
            transform = {"location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]}
        sea = args.sea_level_sample
        if sea is None:
            sea = sidecar.get("config", {}).get("sea_level_sample", 0)
        sea_cm = sample_to_cm(sea, transform.get("location_z_cm", 0), transform.get("scale_xyz_cm", [100, 100, 100])[2])
        checked = validate_world(world.objects, HeightmapGround(samples, transform, world.frame),
                                 sea_cm, [])
        result["passed"] = checked["passed"]
        result["validation"] = checked
        result["validated_against"] = "build heightmap"
    else:
        result["validated_against"] = "document structure only"
    print(json.dumps(result, ensure_ascii=False))


def _run_apply_height_edits(args):
    """Apply a preview's sparse edits without modifying the source build."""
    from constraints import validate_world
    from surface_query import HeightmapGround
    from world_build import _bounds

    build = Path(args.build_dir)
    output = Path(args.output_dir)
    if output.exists() and any(output.iterdir()):
        raise ValueError("output directory must not exist or must be empty")
    samples, _ = read_heightmap(build / "heightmap.png")
    objects_blob = (build / "objects.json").read_bytes()
    objects_data = json.loads(objects_blob.decode("utf-8"))
    sidecar_path = build / "sidecar.json"
    sidecar = json.loads(sidecar_path.read_text(encoding="utf-8")) if sidecar_path.exists() else {}
    config = sidecar.get("config", {})
    transform = config.get("transform", {"location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]})
    edited = json.loads(Path(args.edits).read_text(encoding="utf-8"))
    new_samples = apply_height_edits(samples, edited, float(transform.get("scale_xyz_cm", [100, 100, 100])[2]))
    frame = WorldRecord.from_dict(objects_data).frame
    protected = [_bounds(item) for item in config.get("protected_regions", [])]
    sea_sample = config.get("sea_level_sample", 0)
    sea_cm = sample_to_cm(sea_sample, transform.get("location_z_cm", 0), transform.get("scale_xyz_cm", [100, 100, 100])[2])
    checked = validate_world(WorldRecord.from_dict(objects_data).objects,
                             HeightmapGround(new_samples, transform, frame), sea_cm, protected,
                             config.get("tolerance_overrides", {}))
    passed = bool(checked["passed"])
    output.mkdir(parents=True, exist_ok=True)
    write_heightmap(output / "heightmap.png", new_samples)
    (output / "objects.json").write_bytes(objects_blob)
    report = {"schema_version": 1, "passed": passed, "validation": checked,
              "source_build": str(build), "objects_changed": False}
    (output / "height_edit_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output / "height_edit_report.md").write_text(
        "# Height edit report\n\n" + f"- Passed: {passed}\n- Objects changed: no\n"
        "- Validation is offline and is not verified in UEFN.\n", encoding="utf-8")
    print(json.dumps({"output_dir": str(output), "passed": passed}, ensure_ascii=False))
    return passed


def _atomic_json_write(path: Path, data: dict[str, Any]) -> None:
    import tempfile
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                     prefix=f".{path.name}.", suffix=".tmp", delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    temporary.replace(path)


def _run_edit_features(args):
    from feature_history import FeatureHistory
    features_path = Path(args.features)
    history_path = Path(args.history)
    if history_path.exists():
        history = FeatureHistory.from_dict(json.loads(history_path.read_text(encoding="utf-8")))
    elif features_path.exists():
        from features import FeatureSet
        history = FeatureHistory(FeatureSet.from_dict(json.loads(features_path.read_text(encoding="utf-8"))))
    else:
        history = FeatureHistory()
    if args.edit_action == "add":
        from features import Feature
        result = history.apply("add", Feature(**json.loads(args.json)))
    elif args.edit_action == "remove":
        result = history.apply("remove", args.id)
    elif args.edit_action == "move":
        result = history.apply("move", args.id, (args.x_cm, args.y_cm))
    elif args.edit_action == "resize":
        result = history.apply("resize", args.id, args.radius_cm)
    elif args.edit_action == "modify":
        result = history.apply("modify", args.id, args.amount_samples)
    elif args.edit_action == "undo":
        result = history.undo()
    elif args.edit_action == "redo":
        result = history.redo()
    else:
        result = history.current
    if args.edit_action != "show":
        _atomic_json_write(history_path, history.to_dict())
        _atomic_json_write(features_path, result.to_dict())
    print(json.dumps({"features": result.to_dict(), "new_feature_ids": [item.id for item in result]}, ensure_ascii=False))


def _query_result(agent_api, world, values):
    op_name = values.get("op")
    op = getattr(agent_api, op_name, None)
    if op is None:
        return {"error": "unknown operation: " + str(op_name), "schema_version": 1}
    if op_name in ("get_height", "get_slope", "get_normal"):
        return op(world, values.get("x_cm"), values.get("y_cm"))
    if op_name == "find_nearest_object":
        return op(world, values.get("x_cm"), values.get("y_cm"), values.get("kind"))
    if op_name in ("get_objects_in_bounds", "get_region_summary"):
        bounds = values.get("bounds")
        if isinstance(bounds, str):
            bounds = [float(x) for x in bounds.split(",")]
        if op_name == "get_objects_in_bounds":
            return op(world, bounds, limit=values.get("limit", 100))
        return op(world, bounds)
    raise ValueError("query operation requires dedicated arguments")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    authoring = commands.add_parser("authoring", help="Run an offline authoring action")
    authoring.add_argument("--action", choices=("audit", "suitability", "seam", "seed-search"), required=True)
    authoring.add_argument("--request", required=True)
    health = commands.add_parser("health", help="Run an offline world health check")
    health.add_argument("--config", required=True); health.add_argument("--output-dir")
    replacement = commands.add_parser("replace-asset", help="Plan an offline asset replacement")
    replacement.add_argument("--request", required=True); replacement.add_argument("--apply", action="store_true"); replacement.add_argument("--output")
    incremental_pcg = commands.add_parser("incremental-pcg", help="Plan bounded offline PCG regeneration")
    incremental_pcg.add_argument("--request", required=True)
    incremental_pcg.add_argument("--output")
    incremental_pcg.add_argument("--apply", action="store_true")
    incremental_pcg.add_argument("--include-coordinates", action="store_true",
                                 help="Include placement x_cm/y_cm in bounded plan records")
    commands.add_parser("doctor", help="Report offline runtime diagnostics")
    config_check = commands.add_parser("validate-config", help="Validate config without generating")
    config_check.add_argument("--config", required=True)
    report_cmd = commands.add_parser("report", help="Render a pipeline report")
    report_cmd.add_argument("--output-dir", required=True); report_cmd.add_argument("--out", default="-")
    for name in ("generate", "validate"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--input", required=True, help="Original UEFN-exported 16-bit grayscale PNG")
        config_group = cmd.add_mutually_exclusive_group(required=True)
        config_group.add_argument("--config", help="JSON job config, with an explicit orientation")
        config_group.add_argument("--preset", help="Synthetic preset name from examples/presets")
        if name == "generate":
            cmd.add_argument("--backend", choices=("auto", "python", "numpy", "scipy"), default="python")
            cmd.add_argument("--output-dir", help="Directory for new outputs")
            cmd.add_argument("--dry-run", action="store_true", help="Validate and report without writing files")
            cmd.add_argument("--force", action="store_true", help="Overwrite generated outputs, never input")
        else:
            cmd.add_argument("--candidate", required=True, help="Previously generated heightmap.png")
    batch = commands.add_parser("batch")
    batch.add_argument("--manifest", required=True, help="JSON batch manifest")
    batch.add_argument("--output-root", required=True, help="Root directory for per-job outputs")
    batch.add_argument("--force", action="store_true", help="Overwrite generated outputs, never inputs")
    batch_edit = commands.add_parser("batch-edit", help="Apply a transactional batch edit to a world build")
    batch_edit.add_argument("--build-dir", required=True)
    batch_edit.add_argument("--request", required=True)
    batch_edit.add_argument("--dry-run", action="store_true")
    batch_edit_undo = commands.add_parser("batch-edit-undo")
    batch_edit_undo.add_argument("--build-dir", required=True)
    batch_edit_redo = commands.add_parser("batch-edit-redo")
    batch_edit_redo.add_argument("--build-dir", required=True)
    presets = commands.add_parser("presets", help="List available synthetic configuration presets")
    terrain = commands.add_parser("generate-terrain", help="Generate a seeded parametric terrain PNG")
    terrain.add_argument("--terrain-config", required=True, help="Terrain JSON config")
    terrain.add_argument("--output", required=True, help="New output PNG path")
    terrain.add_argument("--sidecar-output", help="Optional sidecar JSON path")
    terrain.add_argument("--force", action="store_true", help="Overwrite generated output")
    world = commands.add_parser("build-world", help="Build an offline terrain and object world")
    world.add_argument("--world-config", required=True, help="World build JSON config")
    world.add_argument("--output-dir", required=True, help="New output directory")
    world.add_argument("--backend", choices=("auto", "python", "numpy", "scipy"), default="python")
    pipeline = commands.add_parser("pipeline", help="Run the offline integrated world pipeline")
    pipeline.add_argument("--config", required=True)
    pipeline.add_argument("--output-dir", required=True)
    update = commands.add_parser("update-world", help="Incrementally update affected world objects")
    update.add_argument("--world-config", required=True)
    update.add_argument("--existing-output", required=True)
    update.add_argument("--edit", required=True, help="Edit JSON with replacement_heightmap or rectangles")
    update.add_argument("--output-dir", required=True)
    update.add_argument("--dry-run", action="store_true")
    edit_validation = commands.add_parser("validate-world-edit", help="Validate an edited WorldRecord document")
    edit_validation.add_argument("--edited", required=True)
    edit_validation.add_argument("--build-dir")
    edit_validation.add_argument("--sea-level-sample", type=float)
    writeback_edit = commands.add_parser("writeback-edit", help="Write edited placements into a build")
    writeback_edit.add_argument("--build-dir", required=True)
    writeback_edit.add_argument("--edited", required=True)
    writeback_edit.add_argument("--output-dir", required=True)
    writeback_edit.add_argument("--sea-level-sample", type=float, required=True)
    height_edits = commands.add_parser("apply-height-edits", help="Apply sparse preview height edits to a new build")
    height_edits.add_argument("--build-dir", required=True)
    height_edits.add_argument("--edits", required=True)
    height_edits.add_argument("--output-dir", required=True)
    feature_writeback = commands.add_parser("apply-feature-writeback", help="Apply preview feature edits to a new build")
    feature_writeback.add_argument("--build-dir", required=True)
    feature_writeback.add_argument("--edits", required=True)
    feature_writeback.add_argument("--output-dir", required=True)
    edit = commands.add_parser("edit-features", help="Edit feature definitions with undo/redo")
    edit.add_argument("--features", required=True, help="FeatureSet JSON file")
    edit.add_argument("--history", required=True, help="Feature history JSON file")
    edit_sub = edit.add_subparsers(dest="edit_action", required=True)
    add = edit_sub.add_parser("add"); add.add_argument("--json", required=True)
    remove = edit_sub.add_parser("remove"); remove.add_argument("--id", required=True)
    move = edit_sub.add_parser("move"); move.add_argument("--id", required=True); move.add_argument("--x-cm", type=float, required=True); move.add_argument("--y-cm", type=float, required=True)
    resize = edit_sub.add_parser("resize"); resize.add_argument("--id", required=True); resize.add_argument("--radius-cm", type=float, required=True)
    modify = edit_sub.add_parser("modify"); modify.add_argument("--id", required=True); modify.add_argument("--amount-samples", type=float, required=True)
    edit_sub.add_parser("undo"); edit_sub.add_parser("redo"); edit_sub.add_parser("show")
    query = commands.add_parser("query")
    query.add_argument("--build-dir", required=True); query.add_argument("--op"); query.add_argument("--batch-file")
    query.add_argument("--cached", action="store_true", help="Reuse an in-process world cache for repeated queries")
    query.add_argument("--x-cm", type=float); query.add_argument("--y-cm", type=float); query.add_argument("--bounds"); query.add_argument("--kind"); query.add_argument("--limit", type=int, default=100); query.add_argument("--compact", action="store_true", help="Print compact JSON")
    export = commands.add_parser("export-uefn"); export.add_argument("--build-dir", required=True); export.add_argument("--package-dir", required=True)
    verify = commands.add_parser("verify-uefn"); verify.add_argument("--package-dir", required=True)
    static = commands.add_parser("validate-uefn-static"); static.add_argument("--package-dir", required=True)
    settings = commands.add_parser("write-landscape-settings"); settings.add_argument("--package-dir", required=True)
    weights = commands.add_parser("export-weightmaps"); weights.add_argument("--build-dir", required=True); weights.add_argument("--output-dir", required=True)
    checklist = commands.add_parser("write-editor-checklist"); checklist.add_argument("--package-dir", required=True)
    preview = commands.add_parser("preview-3d", help="Write an offline 3D build preview")
    preview.add_argument("--build-dir", required=True)
    preview.add_argument("--output", required=True)
    preview.add_argument("--max-grid", type=int, default=256)
    preview.add_argument("--overwrite", action="store_true")
    preview.add_argument("--diff-plan", help="JSON diff plan to display as an overlay")
    agent = commands.add_parser("agent-op", help="Run an offline Agent API operation")
    agent.add_argument("--operation", required=True, help="Agent operation name")
    agent.add_argument("--payload-file", required=True, help="JSON operation payload")
    agent.add_argument("--revision", type=int, help="Explicit current revision for writes")
    agent.add_argument("--apply", action="store_true", help="Apply a write operation; default is dry-run")
    export_config = commands.add_parser("export-config", help="Export a build's saved world config")
    export_config.add_argument("--build-dir", required=True)
    export_config.add_argument("--output", required=True)
    export_config.add_argument("--overwrite", action="store_true")
    roundtrip = commands.add_parser("verify-config-roundtrip", help="Rebuild and compare a saved world config")
    roundtrip.add_argument("--build-dir", required=True)
    roundtrip.add_argument("--scratch-dir", required=True)
    audit = commands.add_parser("compare-worlds", help="Read-only saved world diff and change limits")
    audit.add_argument("--before", required=True)
    audit.add_argument("--after", required=True)
    audit.add_argument("--max-changed-samples", type=int)
    audit.add_argument("--max-abs-delta-cm", type=float)
    audit.add_argument("--max-changed-objects", type=int)
    audit.add_argument("--limit", type=int, default=20)
    args = parser.parse_args(argv)
    try:
        if args.command == "authoring":
            request = json.loads(Path(args.request).read_text(encoding="utf-8"))
            if args.action == "audit":
                from world_audit import audit_diff
                result = audit_diff(request["diff"], request.get("limits"), request.get("protected_regions"), request.get("owners"), request.get("revision"), request.get("expected_revision"))
            elif args.action == "suitability":
                from terrain_suitability import rank_regions
                result = rank_regions(**request)
            elif args.action == "seam":
                from seam_check import check_seams
                result = check_seams(**request)
            else:
                from seed_search import search_seeds
                from terrain_generator import generate_heightmap
                spec = request.get("generator", {})
                def generate(seed): return generate_heightmap(spec["width"], spec["height"], seed, spec["terrain"], spec.get("params"))
                condition = request.get("condition", {})
                threshold = condition.get("min_max_height")
                def predicate(value):
                    maximum = max(map(max, value))
                    return {"passed": threshold is None or maximum >= threshold, "metrics": {"max_height": maximum}}
                result = search_seeds(generate, request["seeds"], predicate, request["max_evaluations"], request["max_seconds"], request["top_n"])
            print(json.dumps(result, separators=(",", ":"), ensure_ascii=False))
            return 0
        if args.command == "doctor":
            from doctor import run
            result, code = run(len(commands.choices)); print(json.dumps(result, separators=(",", ":"))); return code
        if args.command == "validate-config":
            errors = validate_config_errors(args.config)
            result = {"valid": not errors, "errors": errors}; print(json.dumps(result, separators=(",", ":"))); return 0 if result["valid"] else 1
        if args.command == "report":
            from run_report import build_report
            content = build_report(args.output_dir)
            if args.out == "-": print(content, end="")
            else: Path(args.out).write_text(content, encoding="utf-8")
            return 0
        if args.command == "health":
            from world_health import world_health_check
            request = json.loads(Path(args.config).read_text(encoding="utf-8"))
            result = world_health_check(request.get("terrain_state", {}), request, request.get("placements", []), request.get("budget", {}))
            print(json.dumps(result, separators=(",", ":"), ensure_ascii=False)); return 0 if result["status"] == "pass" else 1
        if args.command == "replace-asset":
            from asset_replacement import plan_replacement
            request = json.loads(Path(args.request).read_text(encoding="utf-8"))
            result = plan_replacement(request["placements"], request["old_asset_id"], request["new_asset_id"], request["catalog"], lambda x, y: request.get("ground_height_cm", 0), request.get("revision"), request.get("expected_revision"))
            if args.apply:
                if request.get("revision") is None or request.get("expected_revision") is None:
                    raise ValueError("apply requires revision and expected_revision")
                if result["counts"]["conflicts"] or not args.output: raise ValueError("apply requires zero conflicts and --output")
                import os
                parent = str(Path(args.output).resolve().parent); fd, temp = tempfile.mkstemp(dir=parent, prefix=".replace-asset-")
                try:
                    with os.fdopen(fd, "w", encoding="utf-8") as handle: json.dump(result["changes"], handle, separators=(",", ":")); handle.flush(); os.fsync(handle.fileno())
                    os.replace(temp, args.output)
                finally:
                    if os.path.exists(temp): os.unlink(temp)
                result["dry_run"] = False
            print(json.dumps(result, separators=(",", ":"), ensure_ascii=False)); return 0
        if args.command == "incremental-pcg":
            from incremental_pcg import plan_incremental_regeneration
            request = json.loads(Path(args.request).read_text(encoding="utf-8"))
            if not isinstance(request, dict):
                raise ValueError("request must be a JSON object")

            def parse_region(value, name):
                if value is None:
                    return None
                if not isinstance(value, dict):
                    raise ValueError(f"{name} must be an object")
                keys = ("min_x_cm", "min_y_cm", "max_x_cm", "max_y_cm")
                if any(key not in value for key in keys):
                    raise ValueError(f"{name} must contain {', '.join(keys)}")
                from pcg_bridge import BridgeRegion
                return BridgeRegion(*(value[key] for key in keys))

            changed = parse_region(request.get("changed_region"), "changed_region")
            dependencies = [parse_region(item, f"dependency_regions[{i}]")
                            for i, item in enumerate(request.get("dependency_regions", []))]
            placements = request.get("placements")
            if not isinstance(placements, list):
                raise ValueError("placements must be an array")
            if not isinstance(request.get("revision"), int) or isinstance(request.get("revision"), bool):
                raise ValueError("revision must be an integer")
            if not isinstance(request.get("expected_revision"), int) or isinstance(request.get("expected_revision"), bool):
                raise ValueError("expected_revision must be an integer")
            apply_mode = args.apply or request.get("apply") is True
            result = plan_incremental_regeneration(changed, placements, dependencies,
                                                   request["revision"], request["expected_revision"],
                                                   include_coordinates=args.include_coordinates)
            result["apply"] = bool(apply_mode)
            if apply_mode and result["revision"] == request["expected_revision"] and result["conflicted_count"] == 0:
                if not args.output:
                    raise ValueError("--output is required with --apply")
                output = Path(args.output)
                output.parent.mkdir(parents=True, exist_ok=True)
                fd, temp_name = tempfile.mkstemp(prefix=output.name + ".", dir=output.parent)
                try:
                    with open(fd, "w", encoding="utf-8", closefd=True) as handle:
                        json.dump(placements, handle, separators=(",", ":"), ensure_ascii=False)
                        handle.write("\n")
                    Path(temp_name).replace(output)
                except Exception:
                    Path(temp_name).unlink(missing_ok=True)
                    raise
                result["output"] = str(output)
            print(json.dumps(result, separators=(",", ":"), ensure_ascii=False))
            return 0
        if args.command == "generate":
            args.config_source = f"preset:{args.preset}" if args.preset is not None else "config"
            args.config = _config_path_from_args(args)
            _run_generate(args)
        elif args.command == "validate":
            args.config_source = f"preset:{args.preset}" if args.preset is not None else "config"
            args.config = _config_path_from_args(args)
            _run_validate(args)
        elif args.command == "presets":
            for path in sorted(PRESETS_DIR.glob("*.json")):
                print(path.stem)
        elif args.command == "generate-terrain":
            _run_generate_terrain(args)
        elif args.command == "build-world":
            from world_build import build_world
            report = build_world(json.loads(Path(args.world_config).read_text(encoding="utf-8")), args.output_dir,
                                 backend=args.backend)
            print(json.dumps({"output_dir": str(args.output_dir), "passed": report["passed"]}, ensure_ascii=False))
            if not report["passed"]:
                return 1
        elif args.command == "pipeline":
            from world_pipeline import run_pipeline
            result = run_pipeline(json.loads(Path(args.config).read_text(encoding="utf-8")), args.output_dir)
            print(json.dumps({"steps": result["steps"], "counts": result["counts"]}, separators=(",", ":"), sort_keys=True))
            return 0 if result.get("status") == "ok" else 1
        elif args.command == "compare-worlds":
            from world_audit import compare_worlds
            result = compare_worlds(args.before, args.after, max_changed_samples=args.max_changed_samples,
                                    max_abs_delta_cm=args.max_abs_delta_cm,
                                    max_changed_objects=args.max_changed_objects, limit=args.limit)
            print(json.dumps(result, separators=(",", ":"), ensure_ascii=False))
            return 0 if result["passed"] else 1
        elif args.command == "update-world":
            _run_update_world(args)
        elif args.command == "validate-world-edit":
            _run_validate_world_edit(args)
        elif args.command == "writeback-edit":
            from edit_writeback import writeback
            if Path(args.output_dir).exists():
                raise ValueError("output directory already exists; writeback-edit requires a new directory")
            report = writeback(args.build_dir, json.loads(Path(args.edited).read_text(encoding="utf-8")),
                               args.output_dir, args.sea_level_sample)
            print(json.dumps(report, ensure_ascii=False))
            return 0 if report["passed"] else 1
        elif args.command == "apply-height-edits":
            return 0 if _run_apply_height_edits(args) else 1
        elif args.command == "apply-feature-writeback":
            from feature_writeback import apply_feature_writeback
            report = apply_feature_writeback(args.build_dir, args.edits, args.output_dir)
            print(json.dumps(report, ensure_ascii=False))
            return 0 if report["passed"] else 1
        elif args.command == "edit-features":
            _run_edit_features(args)
        elif args.command == "export-uefn":
            from uefn_export import export_package
            print(json.dumps(export_package(args.build_dir, args.package_dir)))
        elif args.command == "verify-uefn":
            from uefn_export import verify_package
            result = verify_package(args.package_dir); print(json.dumps(result)); return 0 if result["passed"] else 1
        elif args.command == "validate-uefn-static":
            from uefn_static import validate_package_static
            result = validate_package_static(args.package_dir); print(json.dumps(result, indent=2)); return 0 if not any(item["severity"] == "error" for item in result["findings"]) else 1
        elif args.command == "write-landscape-settings":
            from uefn_static import write_landscape_settings
            print(json.dumps(write_landscape_settings(args.package_dir), indent=2))
        elif args.command == "export-weightmaps":
            from biomes import BIOMES, _COLOURS
            from heightmap_png import _chunks
            build = Path(args.build_dir); image = build / "biomes.png"
            if not image.is_file(): raise ValueError("build has no biomes output (biomes.png)")
            chunks = dict(_chunks(image.read_bytes()))
            import struct, zlib
            width, height, depth, colour, *_ = struct.unpack(">IIBBBBB", chunks[b"IHDR"])
            if depth != 8 or colour != 2: raise ValueError("biomes.png is not an 8-bit RGB PNG")
            raw = zlib.decompress(chunks[b"IDAT"]); stride = width * 3
            labels = []
            reverse = {value: name for name, value in _COLOURS.items()}
            for row in range(height):
                data = raw[row * (stride + 1) + 1:row * (stride + 1) + 1 + stride]
                labels.append([reverse.get(tuple(data[i:i + 3]), "unassigned") for i in range(0, stride, 3)])
            from weightmap import export_weightmaps
            print(json.dumps(export_weightmaps(labels, BIOMES, args.output_dir), indent=2))
        elif args.command == "write-editor-checklist":
            from uefn_checklist import write_editor_checklist
            print(json.dumps(write_editor_checklist(args.package_dir), indent=2))
        elif args.command == "preview-3d":
            from preview3d import build_preview_html
            if not 16 <= args.max_grid <= 512:
                raise ValueError("--max-grid must be within 16..512")
            diff_overlay = None
            if args.diff_plan:
                from diff_preview import build_diff_preview
                diff = json.loads(Path(args.diff_plan).read_text(encoding="utf-8"))
                if not isinstance(diff, dict):
                    raise ValueError("diff plan must be a JSON object")
                normalized = {
                    "added": diff.get("added", diff.get("add", [])),
                    "updated": diff.get("updated", diff.get("update", diff.get("regenerate", []))),
                    "removed": diff.get("removed", diff.get("remove", [])),
                    "conflicts": diff.get("conflicts", []),
                }
                diff_overlay = build_diff_preview(normalized, 100, 100)
            result = build_preview_html(args.build_dir, args.output, args.max_grid, args.overwrite,
                                        diff_overlay=diff_overlay)
            print(json.dumps(result, ensure_ascii=False))
        elif args.command == "agent-op":
            import agent_ops
            payload = json.loads(Path(args.payload_file).read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("agent payload must be a JSON object")
            if args.revision is not None:
                payload["revision"] = args.revision
            result = agent_ops.run_operation(args.operation, payload, dry_run=not args.apply)
            print(json.dumps(result, ensure_ascii=False))
        elif args.command == "export-config":
            from config_roundtrip import export_config
            config = export_config(args.build_dir, args.output, overwrite=args.overwrite)
            print(json.dumps({"output": str(args.output), "keys": sorted(config)}, ensure_ascii=False))
        elif args.command == "verify-config-roundtrip":
            from config_roundtrip import verify_roundtrip
            result = verify_roundtrip(args.build_dir, args.scratch_dir)
            print(json.dumps(result, ensure_ascii=False))
            return 0 if result["passed"] else 1
        elif args.command == "query":
            import agent_api
            if args.batch_file and args.op:
                raise ValueError("--batch-file cannot be combined with --op")
            if args.batch_file:
                world = agent_api.load_world_cached(args.build_dir)
                batch = json.loads(Path(args.batch_file).read_text(encoding="utf-8"))
                results = []
                for item in batch:
                    try:
                        results.append(_query_result(agent_api, world, item))
                    except (ValueError, TypeError, AttributeError, KeyError) as exc:
                        results.append({"error": str(exc), "schema_version": 1})
                print(json.dumps(results, separators=(",", ":") if args.compact else None))
                return 1 if any("error" in result for result in results) else 0
            if not args.op:
                raise ValueError("query requires --op or --batch-file")
            world = agent_api.load_world_cached(args.build_dir) if args.cached else agent_api.load_world(args.build_dir)
            result = _query_result(agent_api, world, vars(args))
            if args.compact:
                print(json.dumps(result, separators=(",", ":")))
            else:
                print(json.dumps(result))
            return 1 if "error" in result else 0
        elif args.command == "batch-edit":
            from batch_edit import execute_batch
            result = execute_batch(args.build_dir, Path(args.request).read_text(encoding="utf-8"), args.dry_run)
            print(json.dumps(result, separators=(",", ":"), ensure_ascii=False))
            return 0 if result.get("status") in ("committed", "dry_run") else 1
        elif args.command in ("batch-edit-undo", "batch-edit-redo"):
            from batch_edit import undo_batch, redo_batch
            result = undo_batch(args.build_dir) if args.command.endswith("undo") else redo_batch(args.build_dir)
            print(json.dumps(result, separators=(",", ":"), ensure_ascii=False))
            return 0 if result.get("status") in ("undone", "redone") else 1
        else:
            _run_batch(args)
    except (OSError, ValueError, KeyError, RuntimeError, TypeError, json.JSONDecodeError) as exc:
        if args.command == "authoring":
            print(json.dumps({"error": str(exc)}, separators=(",", ":")))
            return 1
        if args.command in ("edit-features", "validate-world-edit", "writeback-edit", "apply-feature-writeback", "export-config", "verify-config-roundtrip", "export-uefn", "pipeline", "compare-worlds", "agent-op", "health", "replace-asset", "incremental-pcg"):
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        if args.command == "preview-3d":
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""End-to-end offline world build pipeline."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from constraints import (resolve_tolerance, validate_submersion_exceptions,
                         validate_terrain_min_z_cm, validate_world)
from correction import correct_world
from heightmap_png import write_grayscale8, write_heightmap, write_rgb
from hydrology import fill_depressions, flow_direction, flow_accumulation, extract_rivers, lake_mask, carve_rivers, water_surfaces
from placement import place_objects
from surface_query import HeightmapGround
from terrain_generator import generate_heightmap
from world_model import Bounds, Frame, SurfaceKind, WorldRecord
from caves import Capsule, Cave, cave_surfaces
from roads import build_roads
from biomes import classify_cells, slope_deg, water_distance_m, _COLOURS
from settlements import place_settlement
from erosion import thermal_erosion
from waterfalls import find_waterfalls
from coords import sample_to_cm
from features import FeatureSet, apply_features
from surface_registry import build_surface_registry, ObjectSurfaceSource
from backend import select_backend


def _bounds(value):
    if len(value) == 4:
        return Bounds((value[0], value[1], -1e9), (value[2], value[3], 1e9))
    return Bounds(tuple(value[:3]), tuple(value[3:6]))


def _preview(samples, objects, frame):
    low, high = min(map(min, samples)), max(map(max, samples))
    pixels = []
    marks = {"building": (220, 60, 50), "tree": (40, 170, 70), "rock": (150, 100, 50)}
    for row in samples:
        pixels.append([tuple([int(30 + 180 * (value - low) / max(1, high - low))] * 3) for value in row])
    for record in objects:
        x, y, _ = record.position_cm
        u, v = round((x - frame.origin_xy_cm[0]) / frame.unit_cm), round((y - frame.origin_xy_cm[1]) / frame.unit_cm)
        if 0 <= v < len(pixels) and 0 <= u < len(pixels[0]):
            pixels[v][u] = marks.get(record.kind, (255, 255, 255))
    return [[bytes(channel for pixel in row for channel in pixel) for row in pixels]][0]


def build_world(config: dict, output_dir: str | Path, *, stats=None, backend="python") -> dict:
    backend = select_backend(backend)
    if not isinstance(config, dict):
        raise ValueError("world config must be an object")
    for key in ("width", "height", "seed", "terrain", "transform"):
        if key not in config:
            raise ValueError(f"world config missing {key}")
    if not isinstance(config["placements"], list) if "placements" in config else False:
        raise ValueError("placements must be an array")
    terrain_min_z_cm = validate_terrain_min_z_cm(config.get("terrain_min_z_cm"))
    transform = config["transform"]
    if not isinstance(transform, dict):
        raise ValueError("transform must be an object")
    for name in ("origin_xy_cm", "scale_xyz_cm"):
        value = transform.get(name)
        expected = 2 if name == "origin_xy_cm" else 3
        if not isinstance(value, (list, tuple)) or len(value) != expected:
            raise ValueError(f"transform.{name} must contain {expected} values")
        if any(isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(item) for item in value):
            raise ValueError(f"transform.{name} must contain finite numbers")
    if any(float(value) <= 0 for value in transform["scale_xyz_cm"]):
        raise ValueError("transform.scale_xyz_cm values must be positive")
    if "bounds_xy" in config:
        bounds_values = config["bounds_xy"]
        if not isinstance(bounds_values, list) or len(bounds_values) not in (4, 6):
            raise ValueError("bounds_xy must contain 4 or 6 values")
        if any(isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(item) for item in bounds_values):
            raise ValueError("bounds_xy must contain finite numbers")
    output = Path(output_dir)
    if output.exists() and any(output.iterdir()):
        raise ValueError("output directory must not exist or must be empty")
    output.mkdir(parents=True, exist_ok=True)
    terrain = config["terrain"]
    noise_backend = backend if backend == "numpy" else "python"
    samples = generate_heightmap(config["width"], config["height"], config["seed"], terrain["type"],
                                  terrain.get("params"), noise_backend=noise_backend)
    if isinstance(stats, dict):
        cells = config["width"] * config["height"]
        stats["evaluated_cells"] = stats.get("evaluated_cells", 0) + cells
        stats["visited_cells"] = stats.get("visited_cells", 0) + cells
    erosion_settings = config.get("erosion")
    if erosion_settings is not None:
        samples = thermal_erosion(samples, config["transform"].get("unit_cm", 100.0),
                                   erosion_settings["talus_deg"], erosion_settings["iterations"], erosion_settings["rate"])
    write_heightmap(Path(output_dir) / "base_terrain.png", samples)
    features = None
    features_report = None
    if "features" in config:
        features = FeatureSet.from_dict({"schema_version": 1, "features": config["features"]} if isinstance(config["features"], list) else config["features"])
        samples = apply_features(samples, features, Frame(tuple(transform["origin_xy_cm"]), transform.get("unit_cm", 100.0)), transform.get("unit_cm", 100.0))
        (Path(output_dir) / "features.json").write_text(json.dumps(features.to_dict(), indent=2) + "\n", encoding="utf-8")
        features_report = {"count": len(features), "counts_by_kind": {kind: sum(item.kind == kind for item in features) for kind in ("mountain", "lake", "ridge")}, "ids": [item.id for item in features]}
    water = config.get("water", {})
    water_report = None
    water_cells = set()
    water_surface_inputs = None
    if water.get("enabled", False):
        filled = fill_depressions(samples, config["transform"].get("unit_cm", 100.0))
        directions = flow_direction(filled)
        accumulation = flow_accumulation(filled, directions)
        rivers = extract_rivers(accumulation, int(water.get("river_threshold_cells", 999999999)))
        waterfalls = []
        if water.get("waterfalls", False):
            heights_m = [[value * config["transform"]["scale_xyz_cm"][2] / 128 / 100 for value in row] for row in filled]
            waterfalls = find_waterfalls(rivers, heights_m, directions, config["transform"].get("unit_cm", 100.0) / 100,
                                         float(water.get("min_drop_m", 5)), config["width"])
        lakes, lake_levels = lake_mask(samples, filled, float(water.get("sea_level_sample", config["sea_level_sample"])), config["transform"].get("unit_cm", 100.0))
        samples = carve_rivers(samples, rivers, int(water.get("river_depth_samples", 0)))
        sea = {(r, c) for r, row in enumerate(samples) for c, value in enumerate(row)
               if value < float(water.get("sea_level_sample", config["sea_level_sample"])) and (r in (0, len(samples)-1) or c in (0, len(row)-1))}
        water_cells = {(c, r) for r, c in lakes | rivers | sea}
        water_surface_inputs = (lakes, lake_levels, sea)
        mask = [[255 if (r, c) in lakes or (r, c) in rivers or (r, c) in sea else 0 for c in range(config["width"])] for r in range(config["height"])]
        write_grayscale8(output / "water_mask.png", [bytes(row) for row in mask], config["width"])
        water_report = {"lake_cells": len(lakes), "river_cells": len(rivers), "sea_cells": len(sea),
                        "water_surface_count": len(lakes) + len(sea)}
        if water.get("waterfalls", False): water_report["waterfalls"] = waterfalls
    transform = config["transform"]
    frame = Frame(tuple(transform["origin_xy_cm"]), transform.get("unit_cm", 100.0))
    sea_level_cm = sample_to_cm(config["sea_level_sample"], transform["location_z_cm"], transform["scale_xyz_cm"][2])
    caves = []
    caves_report = None
    if "caves" in config:
        caves = [Cave(item["id"], tuple(Capsule(tuple(capsule["a"]), tuple(capsule["b"]), capsule["radius_cm"])
                                      for capsule in item["capsules"]), item.get("description"))
                 for item in config["caves"]]
        cave_positions = cave_surfaces(caves, frame, ((u, v) for v in range(config["height"]) for u in range(config["width"])))
        caves_report = {"cave_count": len(caves), "capsule_count": sum(len(cave.capsules) for cave in caves),
                        "interval_count": sum(1 for surfaces in cave_positions.values() for surface in surfaces
                                               if surface.kind.value == "cave_floor")}
    ground = HeightmapGround(samples, {"scale_xyz_cm": transform["scale_xyz_cm"], "location_z_cm": transform["location_z_cm"]}, frame)
    water_positions = (water_surfaces(water_surface_inputs[0], water_surface_inputs[1], sea_level_cm, frame,
                                      water_surface_inputs[2])
                       if water_surface_inputs is not None else None)
    registry = build_surface_registry(ground, frame, cave_positions if caves else None, water_positions)
    protected = tuple(_bounds(item) for item in config.get("protected_regions", []))
    bounds = tuple(config.get("bounds_xy", [frame.origin_xy_cm[0], frame.origin_xy_cm[1], frame.origin_xy_cm[0] + (config["width"] - 1) * frame.unit_cm, frame.origin_xy_cm[1] + (config["height"] - 1) * frame.unit_cm]))
    objects, placement = place_objects(ground, config.get("placements", []), config["seed"], bounds, sea_level_cm, protected, frame=frame, registry=registry)
    registry.sources.append(ObjectSurfaceSource(objects, surface_kind=None))
    settlements_report = None
    if "settlements" in config:
        settlement_items = []
        settlement_index = 1
        for index, item in enumerate(config["settlements"]):
            records, summary = place_settlement(ground, item["center_xy"], item["radius_cm"], item["house_count"],
                                                config["seed"] + index, sea_level_cm, protected,
                                                item.get("min_spacing_cm", 500.0))
            records = [record.__class__(f"settlement-building-{settlement_index + offset:04d}", record.kind,
                                        record.position_cm, record.rotation_deg, record.scale, record.pivot_offset_cm,
                                        record.footprint_half_extent_cm, record.fixed, record.depends_on, record.protected)
                       for offset, record in enumerate(records)]
            settlement_index += len(records)
            objects.extend(records)
            settlement_items.append({"requested": summary["requested"], "placed": summary["placed"]})
        settlements_report = {"settlements": settlement_items,
                              "requested": sum(item["requested"] for item in settlement_items),
                              "placed": sum(item["placed"] for item in settlement_items)}
    tolerance_overrides = config.get("tolerance_overrides", {})
    submersion_exceptions = validate_submersion_exceptions(config.get("submersion_exceptions", []))
    before = validate_world(objects, ground, sea_level_cm, protected, tolerance_overrides,
                            registry=registry, terrain_min_z_cm=terrain_min_z_cm,
                            submersion_exceptions=submersion_exceptions)
    corrected = correct_world(objects, samples, transform, frame, sea_level_cm,
                              {record.id: resolve_tolerance(record.kind, tolerance_overrides.get(record.kind)) for record in objects},
                              protected, bool(config.get("allow_flatten", False)), registry=registry,
                              allow_lower=(bool(config["terrain_edit"].get("allow_lower", False))
                                           if "terrain_edit" in config else None),
                              allow_raise=(bool(config["terrain_edit"].get("allow_raise", False))
                                           if "terrain_edit" in config else False))
    final_objects = corrected.get("records", objects)
    after = validate_world(final_objects, ground, sea_level_cm, protected, tolerance_overrides, registry=registry,
                           terrain_min_z_cm=terrain_min_z_cm,
                           submersion_exceptions=submersion_exceptions)
    world = WorldRecord(frame, final_objects)
    write_heightmap(output / "heightmap.png", samples)
    if isinstance(stats, dict):
        stats["written_cells"] = stats.get("written_cells", 0) + config["width"] * config["height"]
    write_rgb(output / "preview.png", _preview(samples, final_objects, frame), config["width"])
    (output / "objects.json").write_text(json.dumps(world.to_dict(), indent=2) + "\n", encoding="utf-8")
    report = {"placement": placement, "before_validation": before, "after_validation": after,
              "correction": {"actions": corrected["actions"], "count": corrected["count"]}, "passed": after["passed"] and placement["unplaced"] == 0 and not corrected["unresolved"]}
    if erosion_settings is not None: report["erosion"] = dict(erosion_settings)
    if features_report is not None: report["features"] = features_report
    biomes_report = None
    if "biomes" in config:
        settings = config["biomes"] if isinstance(config["biomes"], dict) else {}
        heights_m = [[(value - 32768) * transform["scale_xyz_cm"][2] / 128 / 100 for value in row] for row in samples]
        water_mask = [[value <= config["sea_level_sample"] for value in row] for row in samples]
        distances = water_distance_m(water_mask, transform.get("unit_cm", 100.0) / 100)
        slopes = slope_deg(heights_m, (transform["scale_xyz_cm"][0] / 100, transform["scale_xyz_cm"][1] / 100))
        labels, counts = classify_cells(heights_m, slopes, distances, sea_level_cm / 100, settings.get("elevation_bands", {}), settings.get("moisture"))
        rows = [bytes(channel for label in row for channel in _COLOURS[label]) for row in labels]
        write_rgb(output / "biomes.png", rows, config["width"])
        biomes_report = {"counts": counts, "thresholds": settings.get("elevation_bands", {}), "distance_no_water_value_m": 1e9}
        report["biomes"] = biomes_report
    if settlements_report is not None: report["settlements"] = settlements_report
    if settlements_report is not None:
        report["passed"] = report["passed"] and settlements_report["placed"] == settlements_report["requested"]
    roads_report = None
    if "roads" in config:
        heights_cm = [[transform["location_z_cm"] + (value - 32768) * transform["scale_xyz_cm"][2] / 128 for value in row] for row in samples]
        roads_report = build_roads(heights_cm, config["roads"], transform.get("unit_cm", 100.0), water_cells)
        (output / "roads.json").write_text(json.dumps({"roads": roads_report}, indent=2) + "\n", encoding="utf-8")
        report["roads"] = {"road_count": len(roads_report), "total_length_cm": sum(item["length_cm"] for item in roads_report),
                            "bridge_count": sum(len(item["bridges"]) for item in roads_report),
                            "unresolved_count": sum(len(item["unresolved"]) for item in roads_report),
                            "terrain_flattening_applied": False}
        report["passed"] = report["passed"] and all(item["passed"] for item in roads_report)
    if water_report is not None: report["water"] = water_report
    if caves_report is not None:
        report["caves"] = caves_report
        (output / "caves.json").write_text(json.dumps({"caves": [
            {"id": cave.id, "description": cave.description, "capsules": [
                {"a": list(capsule.a), "b": list(capsule.b), "radius_cm": capsule.radius_cm}
                for capsule in cave.capsules]}
            for cave in caves]}, indent=2) + "\n", encoding="utf-8")
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    markdown = "# World build report\n\n" + f"- Objects requested: {placement['requested']}\n- Objects placed: {placement['placed']}\n- Before violations: {sum(before['counts'].values())}\n- After violations: {sum(after['counts'].values())}\n- Passed: {after['passed']}\n"
    if water_report is not None: markdown += "\n## Water\n\n" + "\n".join(f"- {key}: {value}" for key, value in water_report.items()) + "\n"
    if caves_report is not None: markdown += "\n## Caves\n\n" + "\n".join(f"- {key}: {value}" for key, value in caves_report.items()) + "\n"
    if roads_report is not None:
        summary = report["roads"]
        markdown += "\n## Roads\n\n" + "\n".join(f"- {key}: {value}" for key, value in summary.items()) + "\n- Terrain flattening along roads is not applied.\n"
    if biomes_report is not None:
        markdown += "\n## Biomes\n\n" + "\n".join(f"- {key}: {value}" for key, value in biomes_report["counts"].items()) + "\n"
    if settlements_report is not None:
        markdown += "\n## Settlements\n\n" + "\n".join(f"- {key}: {value}" for key, value in settlements_report.items() if key != "settlements") + "\n"
    (output / "report.md").write_text(markdown + "\nNot verified in UEFN.\n", encoding="utf-8")
    digest = hashlib.sha256((output / "heightmap.png").read_bytes()).hexdigest()
    (output / "sidecar.json").write_text(json.dumps({"config": config, "output_sha256": digest}, indent=2) + "\n", encoding="utf-8")
    state_heights = [[transform["location_z_cm"] + (value - 32768) * transform["scale_xyz_cm"][2] / 128 for value in row]
                     for row in samples]
    state_water = [[value <= config["sea_level_sample"] for value in row] for row in samples]
    state_distances_m = water_distance_m(state_water, (transform["scale_xyz_cm"][0] / 100,
                                                       transform["scale_xyz_cm"][1] / 100))
    state_slopes = slope_deg([[value / 100 for value in row] for row in state_heights],
                             (transform["scale_xyz_cm"][0] / 100, transform["scale_xyz_cm"][1] / 100))
    state_biomes, _ = classify_cells([[value / 100 for value in row] for row in state_heights],
                                     state_slopes, state_distances_m, sea_level_cm / 100, {}, None)
    (output / "terrain_state.json").write_text(json.dumps({
        "schema_version": 1, "features_revision": 0,
        "generated_features_revision": 0, "manual_revision": 0,
        "derived_stale": [], "origin_xy_cm": list(transform["origin_xy_cm"]),
        "cell_spacing_cm": list(transform["scale_xyz_cm"][:2]),
        "heights_cm": state_heights, "biome": state_biomes,
        "sea_level_cm": sea_level_cm,
        "water_distance_cm": [[value * 100 for value in row] for row in state_distances_m],
        "protected_regions": config.get("protected_regions", [])}, indent=2) + "\n", encoding="utf-8")
    return report

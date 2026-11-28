"""End-to-end offline Phase 4 world build pipeline."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from constraints import TOLERANCES_BY_KIND, validate_world
from correction import correct_world
from heightmap_png import write_grayscale8, write_heightmap, write_rgb
from hydrology import fill_depressions, flow_direction, flow_accumulation, extract_rivers, lake_mask, carve_rivers, water_surfaces
from placement import place_objects
from surface_query import HeightmapGround
from terrain_generator import generate_heightmap
from world_model import Bounds, Frame, WorldRecord
from caves import Capsule, Cave, cave_surfaces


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


def build_world(config: dict, output_dir: str | Path) -> dict:
    output = Path(output_dir)
    if output.exists() and any(output.iterdir()):
        raise ValueError("output directory must not exist or must be empty")
    output.mkdir(parents=True, exist_ok=True)
    terrain = config["terrain"]
    samples = generate_heightmap(config["width"], config["height"], config["seed"], terrain["type"], terrain.get("params"))
    water = config.get("water", {})
    water_report = None
    if water.get("enabled", False):
        filled = fill_depressions(samples, config["transform"].get("unit_cm", 100.0))
        directions = flow_direction(filled)
        accumulation = flow_accumulation(filled, directions)
        rivers = extract_rivers(accumulation, int(water.get("river_threshold_cells", 999999999)))
        lakes, lake_levels = lake_mask(samples, filled, float(water.get("sea_level_sample", config["sea_level_sample"])), config["transform"].get("unit_cm", 100.0))
        samples = carve_rivers(samples, rivers, int(water.get("river_depth_samples", 0)))
        sea = {(r, c) for r, row in enumerate(samples) for c, value in enumerate(row)
               if value < float(water.get("sea_level_sample", config["sea_level_sample"])) and (r in (0, len(samples)-1) or c in (0, len(row)-1))}
        mask = [[255 if (r, c) in lakes or (r, c) in rivers or (r, c) in sea else 0 for c in range(config["width"])] for r in range(config["height"])]
        write_grayscale8(output / "water_mask.png", [bytes(row) for row in mask], config["width"])
        water_report = {"lake_cells": len(lakes), "river_cells": len(rivers), "sea_cells": len(sea),
                        "water_surface_count": len(lakes) + len(sea)}
    transform = config["transform"]
    frame = Frame(tuple(transform["origin_xy_cm"]), transform.get("unit_cm", 100.0))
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
    protected = tuple(_bounds(item) for item in config.get("protected_regions", []))
    bounds = tuple(config.get("bounds_xy", [frame.origin_xy_cm[0], frame.origin_xy_cm[1], frame.origin_xy_cm[0] + (config["width"] - 1) * frame.unit_cm, frame.origin_xy_cm[1] + (config["height"] - 1) * frame.unit_cm]))
    objects, placement = place_objects(ground, config.get("placements", []), config["seed"], bounds, config["sea_level_sample"], protected, frame=frame)
    before = validate_world(objects, ground, config["sea_level_sample"], protected)
    corrected = correct_world(objects, samples, transform, frame, config["sea_level_sample"], {record.id: TOLERANCES_BY_KIND.get(record.kind) for record in objects}, protected)
    final_objects = corrected.get("records", objects)
    after = validate_world(final_objects, ground, config["sea_level_sample"], protected)
    world = WorldRecord(frame, final_objects)
    write_heightmap(output / "heightmap.png", samples)
    write_rgb(output / "preview.png", _preview(samples, final_objects, frame), config["width"])
    (output / "objects.json").write_text(json.dumps(world.to_dict(), indent=2) + "\n", encoding="utf-8")
    report = {"placement": placement, "before_validation": before, "after_validation": after,
              "correction": {"actions": corrected["actions"], "count": corrected["count"]}, "passed": after["passed"]}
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
    (output / "report.md").write_text(markdown + "\nNot verified in UEFN.\n", encoding="utf-8")
    digest = hashlib.sha256((output / "heightmap.png").read_bytes()).hexdigest()
    (output / "sidecar.json").write_text(json.dumps({"config": config, "output_sha256": digest}, indent=2) + "\n", encoding="utf-8")
    return report

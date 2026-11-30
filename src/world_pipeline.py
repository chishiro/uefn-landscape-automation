"""Deterministic offline integration pipeline for the existing world modules."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from asset_catalog import AssetCatalog, AssetEntry, CollisionShape, PlacementRule
from gameplay_checks import check_spawn_points, slope_grid_deg, walkable_mask
from heightmap_png import read_heightmap, read_heightmap_with_depth
from infra_plan import Segment, plan_infrastructure
from pcg_bridge import BridgeRegion, snapshot_from_grids
from pcg_plan import PlanRequest, plan
from pcg_presets import Preset, PresetLibrary, SeedPolicy
from perf_budget import ChunkSpec, LodTier, check_budget
from terrain_material import LayerRule, layer_weights
from world_build import build_world


def _status(name, status="ok", count=0, reason=None, **extra):
    result = {"status": status, "count": count}
    if reason:
        result["reason"] = reason
    result.update(extra)
    return result


def _layers(config):
    raw = config.get("layers") or [
        {"name": "base", "height_low_cm": -1e9, "height_high_cm": 1e9},
        {"name": "rock", "height_low_cm": -1e9, "height_high_cm": 1e9,
         "slope_low_deg": 18, "slope_high_deg": 90, "excluded_water": True},
        {"name": "grass", "height_low_cm": -1e9, "height_high_cm": 1e9,
         "slope_low_deg": 0, "slope_high_deg": 12, "excluded_water": True},
    ]
    return [LayerRule(name=item["name"], height_low_cm=item.get("height_low_cm", -1e9),
                      height_high_cm=item.get("height_high_cm", 1e9),
                      height_feather_cm=item.get("height_feather_cm", 0),
                      slope_low_deg=item.get("slope_low_deg", 0),
                      slope_high_deg=item.get("slope_high_deg", 180),
                      slope_feather_deg=item.get("slope_feather_deg", 0),
                      allowed_biomes=frozenset(item["allowed_biomes"]) if item.get("allowed_biomes") is not None else None,
                      excluded_water=item.get("excluded_water", False)) for item in raw]


def _pcg(config, heights, slopes, water, cell_x, cell_y):
    rows, cols = len(heights), len(heights[0])
    biome = config.get("biome", "grassland")
    labels = [[biome] * cols for _ in range(rows)]
    region = BridgeRegion(0, 0, (cols - 1) * cell_x, (rows - 1) * cell_y)
    snapshot = snapshot_from_grids(config.get("revision", 0), config.get("seed", 0), region,
                                   heights, slopes, labels,
                                   [[0 if v else 1000000 for v in row] for row in water], cell_x)
    library = PresetLibrary()
    for item in config.get("presets", [{"preset_id": "default", "name": "Default", "description": "offline", "biomes": [biome], "slope_range_deg": [0, 90], "min_water_distance_cm": 0, "density_per_km2": 1, "asset_categories": ["prop"], "spacing_cm": 100, "seed_policy": "fixed", "revision": 1}]):
        value = dict(item); value["biomes"] = frozenset(value["biomes"]); value["slope_range_deg"] = tuple(value["slope_range_deg"]); value["asset_categories"] = tuple(value["asset_categories"]); value["seed_policy"] = SeedPolicy(value["seed_policy"])
        library.add(Preset(**value))
    catalog = AssetCatalog()
    for item in config.get("assets", [{"asset_id": "default-prop", "category": "prop", "reference_path": "/offline/default", "dimensions_cm": [100, 100, 100], "pivot_cm": [0, 0, 0], "collision": "none", "placement": {"min_slope_deg": 0, "max_slope_deg": 90, "allowed_biomes": [biome], "min_water_distance_cm": 0}}]):
        value = dict(item); value["dimensions_cm"] = tuple(value["dimensions_cm"]); value["pivot_cm"] = tuple(value["pivot_cm"]); value["collision"] = CollisionShape(value["collision"]); p = value["placement"]; value["placement"] = PlacementRule(p["min_slope_deg"], p["max_slope_deg"], frozenset(p["allowed_biomes"]), p["min_water_distance_cm"])
        catalog.add(AssetEntry(**value))
    items = plan(PlanRequest(snapshot, library, catalog, config.get("seed", 0), config.get("revision", 0), config.get("density_per_km2"), config.get("min_spacing_cm", 0), [BridgeRegion(**x) for x in config.get("protected_regions", [])], config.get("existing", [])))
    return items


def run_pipeline(config: dict, output_dir: str) -> dict:
    if config.get("apply", False) and config.get("revision") is None:
        raise ValueError("apply=true requires revision")
    output = Path(output_dir)
    world_config = dict(config.get("world", config))
    world_config.setdefault("placements", [])
    report = {"steps": {}}
    build_report = build_world(world_config, output, backend=config.get("backend", "python"))
    report["steps"]["build"] = _status("build", count=1, passed=build_report.get("passed"))
    heights_samples, _ = read_heightmap(output / "heightmap.png")
    transform = world_config["transform"]
    heights = [[transform["location_z_cm"] + (v - 32768) * transform["scale_xyz_cm"][2] / 128 for v in row] for row in heights_samples]
    cell_x, cell_y = transform["scale_xyz_cm"][:2]
    slopes = slope_grid_deg(heights, cell_x, cell_y)
    water_path = output / "water_mask.png"
    if water_path.exists():
        water_samples, _, _ = read_heightmap_with_depth(water_path, True); water = [[bool(v) for v in row] for row in water_samples]; water_reason = None
    else:
        water = [[False] * len(heights[0]) for _ in heights]; water_reason = "world output did not provide water_mask.png; used all-False mask"
    report["steps"]["terrain"] = _status("terrain", count=len(heights) * len(heights[0]), reason=water_reason)
    weights = layer_weights(heights, slopes, [[world_config.get("biome", "grassland")] * len(heights[0]) for _ in heights], water, _layers(config))
    report["steps"]["materials"] = _status("materials", count=len(weights))
    walkable = walkable_mask(heights, water, cell_x, cell_y, config.get("max_slope_deg", 35))
    spawns = check_spawn_points(walkable, config.get("spawn_points", []))
    bad_spawns = sum(not x["walkable"] for x in spawns)
    report["steps"]["spawn"] = _status("spawn", "fail" if bad_spawns else "ok", len(spawns), "one or more spawn points are not walkable" if bad_spawns else None, walkable=sum(x["walkable"] for x in spawns))
    segments = [Segment(x["segment_id"], x["kind"], [tuple(p) for p in x["points"]], x["width_cm"]) for x in config.get("segments", [])]
    accepted = plan_infrastructure(segments, slopes, cell_x, cell_y, config.get("max_infrastructure_slope_deg", 35), config.get("revision", 0), config.get("revision", 0))
    report["steps"]["infrastructure"] = _status("infrastructure", count=len(accepted), requested=len(segments))
    placements = _pcg(config, heights, slopes, water, cell_x, cell_y)
    report["steps"]["pcg"] = _status("pcg", count=len(placements))
    budget = config.get("budget", {}); objects = [dict(x_cm=p.x_cm, y_cm=p.y_cm, bytes_per_instance=budget.get("bytes_per_instance", 64)) for p in placements]
    tiers = [LodTier(x["name"], x["max_distance_cm"], x["instance_multiplier"]) for x in budget.get("tiers", [{"name": "near", "max_distance_cm": 1000000, "instance_multiplier": 1.0}])]
    checked = check_budget(objects, ChunkSpec(budget.get("chunk_size_cm", 10000)), tuple(budget.get("viewpoint_xy", [0, 0])), tiers, budget.get("max_objects_per_chunk", 100000), budget.get("max_memory_bytes_estimate", 10**9))
    report["steps"]["budget"] = _status("budget", "ok" if checked["verdict"] == "pass" else "fail", len(objects), "; ".join(checked["reasons"]) if checked["reasons"] else None, estimate=checked["estimate"])
    report["counts"] = {name: step.get("count", 0) for name, step in report["steps"].items()}
    (output / "pipeline.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return report

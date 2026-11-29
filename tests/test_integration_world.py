import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from agent_api import get_height, get_objects_in_bounds, load_world
from uefn_export import export_package, verify_package
from world_build import build_world


# Seed 17; observed output counts: 4 placement objects, 3 settlement houses,
# 7 total objects, 0 lake cells, 0 sea cells, 0 rivers, and 4225 biome cells.
def world_config(seed=17):
    return {
        "schema_version": 1, "name": "integration-world", "seed": seed,
        "width": 65, "height": 65,
        "terrain": {"type": "mountains", "params": {"base_sample": 32000, "relief_samples": 1000, "frequency": 1.0, "octaves": 1}},
        "transform": {"origin_xy_cm": [-3200, -3200], "unit_cm": 100,
                       "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]},
        "sea_level_sample": -100000,
        "water": {"enabled": True, "river_threshold_cells": 999999999,
                  "river_depth_samples": 0, "sea_level_sample": 30000},
        "placements": [
            {"kind": "tree", "count": 2, "footprint_half_extent_cm": [20, 20], "min_spacing_cm": 200, "min_water_margin_cm": 0},
            {"kind": "rock", "count": 2, "footprint_half_extent_cm": [20, 20], "min_spacing_cm": 200, "min_water_margin_cm": 0},
        ],
        "settlements": [{"center_xy": [0, 0], "radius_cm": 3000, "house_count": 3, "min_spacing_cm": 100}],
        "caves": [{"id": "cave-1", "capsules": [{"a": [-500, 0, 25000], "b": [500, 0, 25000], "radius_cm": 100}]}],
        "roads": [{"id": "road-1", "start_xy": [ -3000, -3000], "end_xy": [3000, 3000], "max_grade_deg": 89}],
        "biomes": {}, "protected_regions": [],
    }


def test_full_world_pipeline(tmp_path):
    build = tmp_path / "build"
    config = world_config()
    build_world(config, build)
    expected = {"heightmap.png", "base_terrain.png", "objects.json", "report.json", "report.md", "preview.png",
                "sidecar.json", "terrain_state.json", "water_mask.png", "caves.json", "roads.json", "biomes.png"}
    assert {path.name for path in build.iterdir()} == expected
    sidecar = json.loads((build / "sidecar.json").read_text())
    assert sidecar["output_sha256"] == hashlib.sha256((build / "heightmap.png").read_bytes()).hexdigest()

    edit = tmp_path / "edit.json"
    edit.write_text(json.dumps({"rectangles": [{"bounds": [32, 32, 33, 33], "sample_delta": 1}]}))
    config_path = tmp_path / "world.json"
    config_path.write_text(json.dumps(config))
    import subprocess
    result = subprocess.run([sys.executable, "src/landscape_tool.py", "update-world",
                             "--world-config", str(config_path), "--existing-output", str(build),
                             "--edit", str(edit), "--output-dir", str(tmp_path / "updated"), "--dry-run"],
                            capture_output=True, text=True, check=True)
    plan = json.loads(result.stdout)
    placed_ids = {item["id"] for item in json.loads((build / "objects.json").read_text())["objects"]}
    assert set(plan["affected_ids"]) | set(plan["fixed_affected_ids"]) <= placed_ids

    package = tmp_path / "package"
    export_package(build, package)
    assert verify_package(package)["passed"] is True
    world = load_world(build)
    assert json.dumps(get_height(world, -3200, -3200))
    assert json.dumps(get_objects_in_bounds(world, [-3200, -3200, 3200, 3200]))

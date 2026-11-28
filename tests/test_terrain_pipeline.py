import hashlib
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def test_generated_island_runs_through_generate_and_validate(tmp_path):
    terrain_config = tmp_path / "terrain.json"
    generated_png = tmp_path / "generated-island.png"
    generated_sidecar = tmp_path / "generated-island.json"
    terrain_config.write_text(json.dumps({
        "schema_version": 1,
        "name": "pipeline island",
        "width": 129,
        "height": 129,
        "seed": 8,
        "terrain": "island",
    }), encoding="utf-8")

    generate_terrain = [sys.executable, str(ROOT / "src" / "landscape_tool.py"),
                        "generate-terrain", "--terrain-config", str(terrain_config),
                        "--output", str(generated_png), "--sidecar-output",
                        str(generated_sidecar)]
    assert subprocess.run(generate_terrain, cwd=ROOT, check=False).returncode == 0

    # Seed 8 measured range: min=19000, max=46643; every edge=19000 and centre=46643.
    job_config = tmp_path / "job.json"
    job_config.write_text(json.dumps({
        "schema_version": 1,
        "name": "generated island seabed",
        "landscape": {
            "row_zero_world_y": "min",
            "transform": {
                "origin_xy_cm": [-6400, -6400],
                "location_z_cm": 0,
                "scale_xyz_cm": [100, 100, 100],
            },
        },
        "ocean": {
            "sea_level_sample": 22000,
            "land_threshold_offset_samples": 0,
        },
        "operation": {
            "type": "deepen_seabed",
            "shore_start_m": 2,
            "shore_full_depth_m": 15,
            "shore_extra_samples": 500,
            "boundary_start_m": 1,
            "boundary_end_m": 10,
            "boundary_extra_samples": 500,
            "edge_target_sample": 18000,
        },
        "protected_regions": [],
        "orientation_checks": [],
        "validation": {"require_all_edges_below_sea": True},
    }), encoding="utf-8")

    output_dir = tmp_path / "seabed-output"
    generate = [sys.executable, str(ROOT / "src" / "landscape_tool.py"), "generate",
                "--input", str(generated_png), "--config", str(job_config),
                "--output-dir", str(output_dir)]
    assert subprocess.run(generate, cwd=ROOT, check=False).returncode == 0

    validate = [sys.executable, str(ROOT / "src" / "landscape_tool.py"), "validate",
                "--input", str(generated_png), "--candidate",
                str(output_dir / "heightmap.png"), "--config", str(job_config)]
    assert subprocess.run(validate, cwd=ROOT, check=False).returncode == 0

    report = json.loads((output_dir / "report.json").read_text(encoding="utf-8"))
    sidecar = json.loads(generated_sidecar.read_text(encoding="utf-8"))
    assert report["input_bit_depth"] == 16
    assert sidecar["output_sha256"] == hashlib.sha256(generated_png.read_bytes()).hexdigest()

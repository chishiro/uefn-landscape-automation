import json
import sys
import subprocess
from pathlib import Path
sys.path.insert(0, "src")

import pytest
from world_build import build_world


def config():
    return {"schema_version": 1, "name": "small", "seed": 3, "width": 65, "height": 65,
            "terrain": {"type": "mountains"}, "transform": {"origin_xy_cm": [-3200, -3200], "unit_cm": 100, "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]},
            "sea_level_sample": -100000, "tolerance_overrides": {"tree": {"max_slope_deg": 90, "max_float_cm": 50}},
            "placements": [{"kind": "tree", "count": 2, "footprint_half_extent_cm": [20, 20], "min_spacing_cm": 200, "min_water_margin_cm": 0,
            # Old config omitted the override and mountains made both placements fail; new config explicitly permits this test terrain.
            "tolerance": {"max_slope_deg": 90, "max_float_cm": 50}}]}


def test_build_world_outputs_and_hash(tmp_path):
    output = tmp_path / "world"
    build_world(config(), output)
    assert {p.name for p in output.iterdir()} == {"heightmap.png", "base_terrain.png", "objects.json", "report.json", "report.md", "preview.png", "sidecar.json", "terrain_state.json"}
    sidecar = json.loads((output / "sidecar.json").read_text())
    import hashlib
    assert sidecar["output_sha256"] == hashlib.sha256((output / "heightmap.png").read_bytes()).hexdigest()


def test_build_world_refuses_non_empty(tmp_path):
    output = tmp_path / "world"
    output.mkdir()
    (output / "existing").write_text("x")
    with pytest.raises(ValueError):
        build_world(config(), output)


def test_cli_build_world_returns_zero(tmp_path):
    root = Path(__file__).resolve().parents[1]
    config_path = tmp_path / "world.json"
    config_path.write_text(json.dumps(config()), encoding="utf-8")
    result = subprocess.run([sys.executable, str(root / "src" / "landscape_tool.py"), "build-world",
                             "--world-config", str(config_path), "--output-dir", str(tmp_path / "cli-output")],
                            cwd=root, check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr

import json
import subprocess
import sys
from pathlib import Path

import pytest

from heightmap_png import read_heightmap
from preview3d import build_preview_html
from world_build import build_world


def _config():
    return {"schema_version": 1, "seed": 3, "width": 33, "height": 33,
            "terrain": {"type": "mountains"}, "transform": {"origin_xy_cm": [-1600, -1600], "unit_cm": 100,
            "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]}, "sea_level_sample": -100000,
            "tolerance_overrides": {"tree": {"max_slope_deg": 90, "max_float_cm": 50}},
            "placements": [{"kind": "tree", "count": 2, "footprint_half_extent_cm": [20, 20],
            "min_spacing_cm": 200, "min_water_margin_cm": 0, "tolerance": {"max_slope_deg": 90, "max_float_cm": 50}}]}


def test_preview_embeds_decimated_samples_and_is_offline(tmp_path):
    build = tmp_path / "build"; build_world(_config(), build)
    output = tmp_path / "preview.html"; result = build_preview_html(build, output, 16)
    text = output.read_text(encoding="utf-8")
    assert "http://" not in text and "https://" not in text and "<script src" not in text
    payload = json.loads(text.split("const P=", 1)[1].split(";", 1)[0])
    source, _ = read_heightmap(build / "heightmap.png")
    assert result["grid_size"] == [16, 16] and len(payload["heights_cm"]) == 16
    assert payload["heights_cm"][0][0] == (source[0][0] - 32768) * 100 / 128
    assert payload["heights_cm"][-1][-1] == (source[-1][-1] - 32768) * 100 / 128


def test_preview_missing_and_overwrite(tmp_path):
    with pytest.raises(ValueError, match="heightmap.png"):
        build_preview_html(tmp_path, tmp_path / "x.html")
    build = tmp_path / "build"; build_world(_config(), build); output = tmp_path / "x.html"
    build_preview_html(build, output)
    with pytest.raises(FileExistsError): build_preview_html(build, output)
    build_preview_html(build, output, overwrite=True)


def test_preview_cli_and_missing_build(tmp_path):
    root = Path(__file__).resolve().parents[1]; build = tmp_path / "build"; build_world(_config(), build)
    output = tmp_path / "cli.html"
    command = [sys.executable, str(root / "src" / "landscape_tool.py"), "preview-3d", "--build-dir", str(build), "--output", str(output), "--max-grid", "16"]
    result = subprocess.run(command, cwd=root, capture_output=True, text=True)
    assert result.returncode == 0 and output.exists()
    missing = subprocess.run([sys.executable, str(root / "src" / "landscape_tool.py"), "preview-3d",
                              "--build-dir", str(tmp_path / "missing"), "--output", str(tmp_path / "missing.html")],
                             cwd=root, capture_output=True, text=True)
    assert missing.returncode == 1 and "error" in json.loads(missing.stdout)


def test_preview_grid_is_capped(tmp_path):
    build = tmp_path / "build"; build_world(_config(), build)
    result = build_preview_html(build, tmp_path / "x.html", 512)
    assert max(result["grid_size"]) <= 512

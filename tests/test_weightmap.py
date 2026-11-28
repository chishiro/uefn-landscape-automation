import hashlib, json, subprocess, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from biomes import BIOMES
from heightmap_png import write_rgb
from uefn_checklist import write_editor_checklist
from uefn_export import export_package
from weightmap import export_weightmaps, weightmap_layers
from world_build import build_world

def test_layers_and_unassigned():
    result = weightmap_layers([["water", "grassland"], ["x", "water"]], ("water", "grassland"))
    assert result["layers"]["water"] == [[255, 0], [0, 255]]
    assert result["unassigned_count"] == 1

def test_non_rectangular():
    with pytest.raises(ValueError): weightmap_layers([["water"], ["water", "beach"]], BIOMES)

def test_export_hashes_and_refusal(tmp_path):
    manifest = export_weightmaps([["water", "beach"], ["water", "beach"]], ("water", "beach"), tmp_path)
    for name, info in manifest["files"].items():
        assert info["sha256"] == hashlib.sha256((tmp_path / name).read_bytes()).hexdigest()
    with pytest.raises(ValueError): export_weightmaps([["water"]], ("water",), tmp_path)

def test_checklist_manifest_and_refusal(tmp_path):
    package = tmp_path / "package"; package.mkdir()
    (package / "manifest.json").write_text(json.dumps({"files": {}}), encoding="utf-8")
    write_editor_checklist(package)
    manifest = json.loads((package / "manifest.json").read_text())
    assert manifest["files"]["UEFN_EDITOR_CHECKLIST.md"]["sha256"]
    assert "no uefn check was performed by the tool" in (package / "UEFN_EDITOR_CHECKLIST.md").read_text().lower()
    with pytest.raises(ValueError): write_editor_checklist(package)

def _config(with_biomes):
    config = {"seed": 3, "width": 5, "height": 5, "terrain": {"type": "mountains"}, "transform": {"origin_xy_cm": [0, 0], "unit_cm": 100, "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]}, "sea_level_sample": -100000, "placements": []}
    if with_biomes: config["biomes"] = {}
    return config

def test_cli_weightmaps_requires_biomes(tmp_path):
    for enabled, code in ((False, 1), (True, 0)):
        build = tmp_path / str(enabled); build_world(_config(enabled), build)
        out = tmp_path / (str(enabled) + "-out")
        result = subprocess.run([sys.executable, "src/landscape_tool.py", "export-weightmaps", "--build-dir", str(build), "--output-dir", str(out)], capture_output=True, text=True)
        assert result.returncode == code

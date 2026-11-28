import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, "src")
from config_roundtrip import apply_placement_overrides, export_config, verify_roundtrip
from world_build import build_world


def config():
    return {"schema_version": 1, "name": "roundtrip", "seed": 3, "width": 33, "height": 33,
            "terrain": {"type": "mountains"},
            "transform": {"origin_xy_cm": [-1600, -1600], "unit_cm": 100,
                           "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]},
            "sea_level_sample": -100000,
            "tolerance_overrides": {"tree": {"max_slope_deg": 90, "max_float_cm": 50}},
            "placements": [{"kind": "tree", "count": 2, "footprint_half_extent_cm": [20, 20],
                            "min_spacing_cm": 200, "min_water_margin_cm": 0,
                            "tolerance": {"max_slope_deg": 90, "max_float_cm": 50}}]}


def build(tmp_path):
    root = tmp_path / "build"
    build_world(config(), root)
    return root


def test_export_and_roundtrip_hashes(tmp_path):
    root = build(tmp_path)
    exported = tmp_path / "saved.json"
    assert export_config(root, exported) == json.loads((root / "sidecar.json").read_text())["config"]
    result = verify_roundtrip(root, tmp_path / "scratch")
    assert result["passed"] is True
    assert all(result[name] for name in ("heightmap.png", "objects.json", "report.json", "report.md"))


def test_export_refuses_overwrite_and_missing_sidecar(tmp_path):
    root = build(tmp_path)
    output = tmp_path / "saved.json"
    export_config(root, output)
    with pytest.raises(ValueError):
        export_config(root, output)
    missing = tmp_path / "missing"
    missing.mkdir()
    with pytest.raises(ValueError, match="missing"):
        export_config(missing, tmp_path / "other.json")


def test_roundtrip_refuses_existing_scratch_and_preserves_build(tmp_path):
    root = build(tmp_path)
    before = {path.name: hashlib.sha256(path.read_bytes()).digest() for path in root.iterdir()}
    scratch = tmp_path / "existing"
    scratch.mkdir()
    with pytest.raises(ValueError, match="must not exist"):
        verify_roundtrip(root, scratch)
    after = {path.name: hashlib.sha256(path.read_bytes()).digest() for path in root.iterdir()}
    assert before == after


def test_apply_overrides_copies_and_builds(tmp_path):
    original = config()
    overrides = [{"kind": "tree", "count": 0}]
    changed = apply_placement_overrides(original, overrides)
    assert changed is not original
    assert original["placements"][0]["count"] == 2
    assert changed["placements"] == overrides
    output = tmp_path / "changed"
    report = build_world(changed, output)
    assert report["placement"]["requested"] == 0


def test_cli_roundtrip_commands(tmp_path):
    root = build(tmp_path)
    exported = tmp_path / "cli.json"
    cli = Path(__file__).resolve().parents[1] / "src" / "landscape_tool.py"
    result = subprocess.run([sys.executable, str(cli), "export-config", "--build-dir", str(root),
                             "--output", str(exported)], capture_output=True, text=True)
    assert result.returncode == 0
    scratch = tmp_path / "cli-scratch"
    result = subprocess.run([sys.executable, str(cli), "verify-config-roundtrip", "--build-dir", str(root),
                             "--scratch-dir", str(scratch)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    for path in scratch.iterdir():
        path.unlink()
    scratch.rmdir()
    scratch.mkdir()
    result = subprocess.run([sys.executable, str(cli), "verify-config-roundtrip", "--build-dir", str(root),
                             "--scratch-dir", str(scratch)], capture_output=True, text=True)
    assert result.returncode == 1

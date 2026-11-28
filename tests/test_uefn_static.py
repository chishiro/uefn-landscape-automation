import json
import hashlib
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from heightmap_png import write_grayscale8
from uefn_export import export_package
from uefn_static import validate_package_static, write_landscape_settings
from world_build import build_world


def _config():
    return {"seed": 3, "width": 33, "height": 33, "terrain": {"type": "mountains"},
            "transform": {"origin_xy_cm": [-1600, -1600], "unit_cm": 100,
                          "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]},
            "sea_level_sample": -100000,
            "placements": [{"kind": "tree", "count": 2, "footprint_half_extent_cm": [20, 20],
                            "min_spacing_cm": 200, "min_water_margin_cm": 0}]}


def _package(tmp_path):
    build = tmp_path / "build"
    package = tmp_path / "package"
    build_world(_config(), build)
    export_package(build, package)
    objects = json.loads((package / "objects.json").read_text())
    if not objects["objects"]:
        objects["objects"].append({"id": "synthetic-tree", "kind": "tree",
                                    "position_cm": [-100, -100, 0], "rotation_deg": [0, 0, 0],
                                    "scale": [1, 1, 1], "pivot_offset_cm": [0, 0, 0],
                                    "footprint_half_extent_cm": [20, 20], "fixed": False,
                                    "depends_on": [], "protected": False, "height_cm": 10})
        (package / "objects.json").write_text(json.dumps(objects), encoding="utf-8")
        manifest = json.loads((package / "manifest.json").read_text())
        path = package / "objects.json"
        manifest["files"]["objects.json"] = {"size": path.stat().st_size,
                                               "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        (package / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return package


def _errors(package):
    return [item for item in validate_package_static(package)["findings"] if item["severity"] == "error"]


def test_clean_33_package_has_only_dimension_warning(tmp_path):
    package = _package(tmp_path)
    result = validate_package_static(package)
    assert not _errors(package)
    assert any(item["check"] == "dimension_check" and item["severity"] == "warning" for item in result["findings"])


def test_corruptions_are_errors(tmp_path):
    package = _package(tmp_path)
    write_grayscale8(package / "heightmap.png", [bytes([1] * 33) for _ in range(33)], 33)
    assert any(item["check"] == "heightmap_16bit_grayscale" for item in _errors(package))
    package = _package(tmp_path / "objects")
    (package / "objects.json").write_text("{", encoding="utf-8")
    assert _errors(package)
    package = _package(tmp_path / "dependency")
    data = json.loads((package / "objects.json").read_text())
    data["objects"][0]["depends_on"] = ["missing-id"]
    (package / "objects.json").write_text(json.dumps(data), encoding="utf-8")
    assert any(item["check"] == "object_dependency" for item in _errors(package))


def test_outside_object_and_bad_obj_are_errors(tmp_path):
    package = _package(tmp_path)
    data = json.loads((package / "objects.json").read_text())
    data["objects"][0]["position_cm"][0] = 999999
    (package / "objects.json").write_text(json.dumps(data), encoding="utf-8")
    assert any(item["check"] == "object_extent" for item in _errors(package))
    package = _package(tmp_path / "obj")
    (package / "bad.obj").write_text("v 0 0 0\nf 1 2 99\n", encoding="utf-8")
    assert any(item["check"] == "obj_geometry" for item in _errors(package))


def test_settings_updates_manifest_and_refuses_overwrite(tmp_path):
    package = _package(tmp_path)
    settings = write_landscape_settings(package)
    assert settings["heightmap"] == {"width": 33, "height": 33}
    manifest = json.loads((package / "manifest.json").read_text())
    assert manifest["files"]["landscape_settings.json"]["sha256"]
    with pytest.raises(ValueError):
        write_landscape_settings(package)


def test_cli_and_validation_are_read_only(tmp_path):
    package = _package(tmp_path)
    before = {path.name: path.read_bytes() for path in package.iterdir()}
    command = [sys.executable, "src/landscape_tool.py", "validate-uefn-static", "--package-dir", str(package)]
    assert subprocess.run(command, capture_output=True, text=True).returncode == 0
    assert {path.name: path.read_bytes() for path in package.iterdir()} == before
    (package / "report.json").write_text("broken", encoding="utf-8")
    assert subprocess.run(command, capture_output=True, text=True).returncode == 1

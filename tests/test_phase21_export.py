import json
import hashlib
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from uefn_export import export_package
from uefn_static import validate_package_static
from world_build import build_world


def test_export_includes_sidecar_and_meshes_and_static_detects_missing(tmp_path):
    build = tmp_path / "build"; package = tmp_path / "package"
    build_world({"seed": 1, "width": 9, "height": 9, "terrain": {"type": "plains"}, "transform": {"origin_xy_cm": [0, 0], "unit_cm": 100, "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]}, "sea_level_sample": -100000, "placements": []}, build)
    (build / "meshes").mkdir(); (build / "meshes" / "bridge.obj").write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
    manifest = export_package(build, package)
    assert "sidecar.json" in manifest["files"] and "meshes/bridge.obj" in manifest["files"]
    assert all(len(item["sha256"]) == 64 for item in manifest["files"].values())
    (package / "meshes" / "bridge.obj").unlink()
    assert any(item["severity"] == "error" for item in validate_package_static(package)["findings"])

import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from world_build import build_world
from uefn_export import export_package, verify_package

def _config():
    return {"seed": 3, "width": 33, "height": 33, "terrain": {"type": "mountains"}, "transform": {"origin_xy_cm": [-1600,-1600], "unit_cm": 100, "location_z_cm": 0, "scale_xyz_cm": [100,100,100]}, "sea_level_sample": -100000, "placements": [{"kind":"tree","count":2,"footprint_half_extent_cm":[20,20],"min_spacing_cm":200,"min_water_margin_cm":0}]}
def test_export_and_verify(tmp_path):
    build=tmp_path/"build"; package=tmp_path/"package"; build_world(_config(),build)
    manifest=export_package(build,package); assert manifest["verified_in_uefn"] is False
    assert verify_package(package)["passed"]
    (package/"report.md").write_text("changed")
    result=verify_package(package); assert not result["passed"] and result["files"]["report.md"]["status"] == "mismatch"
def test_export_refuses_nonempty(tmp_path):
    build=tmp_path/"build"; package=tmp_path/"package"; build_world(_config(),build); package.mkdir(); (package/"x").write_text("x")
    import pytest
    with pytest.raises(ValueError): export_package(build,package)

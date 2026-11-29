import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from world_build import build_world


def _config(**extra):
    value = {"seed": 3, "width": 9, "height": 9, "terrain": {"type": "plains"},
             "transform": {"origin_xy_cm": [0, 0], "unit_cm": 100, "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]},
             "sea_level_sample": -100000, "placements": []}
    value.update(extra); return value


def test_placement_shortfall_is_not_pass(tmp_path):
    report = build_world(_config(placements=[{"kind": "tree", "count": 2, "min_height_cm": 999999}]), tmp_path / "world")
    assert report["passed"] is False


def test_settlement_shortfall_is_not_pass(tmp_path):
    report = build_world(_config(settlements=[{"center_xy": [0, 0], "radius_cm": 0, "house_count": 2}]), tmp_path / "world")
    assert report["passed"] is False


def test_road_failure_is_not_pass(tmp_path):
    report = build_world(_config(roads=[{"id": "r", "start_xy": [0, 0], "end_xy": [8, 8], "max_grade_deg": 0}]), tmp_path / "world")
    assert report["passed"] is False

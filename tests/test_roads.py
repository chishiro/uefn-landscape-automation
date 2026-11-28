import json
import sys
sys.path.insert(0, "src")

import pytest
from roads import RoadSpec, bridge_segments, build_roads, road_gradient_report, route_road
from world_build import build_world


def test_flat_diagonal_route():
    heights = [[0] * 3 for _ in range(3)]
    path = route_road(heights, 100, (0, 0), (2, 2), 12)
    # Three diagonal cells are the expected shortest 8-connected path.
    assert len(path) == 3
    assert road_gradient_report(path, heights, 100)["length_cm"] == pytest.approx(200 * 2 ** 0.5)


def test_water_detour_and_blocked_water():
    heights = [[0] * 5 for _ in range(5)]
    water = {(2, 0), (2, 1), (2, 2)}
    path = route_road(heights, 100, (0, 1), (4, 1), 12, water)
    assert all(cell not in water for cell in path)
    with pytest.raises(ValueError):
        route_road(heights, 100, (0, 1), (4, 1), 12, {(u, v) for u in range(1, 4) for v in range(5)})


def test_grade_limit_uses_ridge_gap():
    heights = [[0, 0, 0, 0, 0], [0, 100, 100, 100, 0], [0, 0, 0, 0, 0]]
    path = route_road(heights, 100, (0, 1), (4, 1), 20)
    assert path[0] == (0, 1) and path[-1] == (4, 1)
    assert road_gradient_report(path, heights, 100)["max_grade_deg"] <= 20
    with pytest.raises(ValueError):
        route_road([[0, 1000]], 100, (0, 0), (1, 0), 10)


def test_bridge_segments_and_long_unresolved_span():
    heights = [[0] * 5]
    result = bridge_segments([(0, 0), (1, 0), (2, 0), (3, 0), (4, 0)], heights, 100, 12, {(1, 0), (2, 0)})
    assert len(result["bridges"]) == 1 and result["bridges"][0]["kind"] == "bridge_deck"
    path = [(u, 0) for u in range(63)]
    result = bridge_segments(path, [[0] * 63], 100, 12, set(path[1:-1]))
    assert result["unresolved"]


def test_build_roads_reports_grade_failure():
    result = build_roads([[0, 1000]], [RoadSpec("r", (0, 0), (1, 0), 10)], 100, set())[0]
    assert result["passed"] is False
    assert result["max_grade_deg_measured"] is None and result["unresolved"]


def _config(roads_marker=False):
    config = {"schema_version": 1, "name": "small", "seed": 3, "width": 9, "height": 9,
              "terrain": {"type": "mountains"}, "transform": {"origin_xy_cm": [0, 0], "unit_cm": 100,
              "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]}, "sea_level_sample": -100000, "placements": []}
    if roads_marker:
        config["roads"] = [{"id": "main", "start_xy": [0, 0], "end_xy": [8, 8], "max_grade_deg": 90}]
    return config


def test_build_world_roads_is_opt_in(tmp_path):
    plain = tmp_path / "plain"
    with_roads = tmp_path / "roads"
    build_world(_config(), plain)
    build_world(_config(True), with_roads)
    assert "roads.json" not in {p.name for p in plain.iterdir()}
    assert "roads.json" in {p.name for p in with_roads.iterdir()}
    report = json.loads((with_roads / "report.json").read_text())
    assert report["roads"]["road_count"] == 1
    assert "## Roads" in (with_roads / "report.md").read_text()

import sys

sys.path.insert(0, "src")

from world_build import build_world


def config():
    return {"schema_version": 1, "name": "small", "seed": 3, "width": 65, "height": 65,
            "terrain": {"type": "mountains"},
            "transform": {"origin_xy_cm": [-3200, -3200], "unit_cm": 100, "location_z_cm": 0,
                          "scale_xyz_cm": [100, 100, 100]},
            "sea_level_sample": -100000,
            "tolerance_overrides": {"tree": {"max_slope_deg": 90, "max_float_cm": 50}},
            "placements": [{"kind": "tree", "count": 2, "footprint_half_extent_cm": [20, 20],
                            "min_spacing_cm": 200, "min_water_margin_cm": 0,
                            "tolerance": {"max_slope_deg": 90, "max_float_cm": 50}}]}


def test_build_world_stats_and_output_bytes(tmp_path):
    with_stats = tmp_path / "with-stats"
    without_stats = tmp_path / "without-stats"
    stats = {}
    build_world(config(), with_stats, stats=stats)
    build_world(config(), without_stats)

    assert stats == {"evaluated_cells": 65 * 65, "visited_cells": 65 * 65,
                     "written_cells": 65 * 65}
    assert (with_stats / "heightmap.png").read_bytes() == (without_stats / "heightmap.png").read_bytes()


def test_build_world_accepts_old_call_signature(tmp_path):
    build_world(config(), tmp_path / "world")

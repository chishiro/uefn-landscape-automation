import json, subprocess, sys
from pathlib import Path
from world_audit import audit_diff
from seam_check import check_seams
from seed_search import search_seeds
from terrain_suitability import rank_regions

def test_audit_limits_and_protection():
    result = audit_diff({"add": {"a": {"x_cm": 1, "y_cm": 1}}}, {"max_changed_objects": 0}, [{"bounds": [0,0,2,2]}])
    assert result["verdict"] == "fail" and "a" in result["protected_region_hits"]

def test_suitability_deterministic_and_compact():
    args = dict(height_cm=[[0]*4 for _ in range(4)], slope_deg=[[0]*4 for _ in range(4)], water_mask=[[False]*4 for _ in range(4)], road_mask_or_none=None, cell_x_cm=100, cell_y_cm=100, window_cells=2, max_slope_deg=1, max_relief_cm=1, top_n=2)
    a = rank_regions(**args); assert a == rank_regions(**args); assert len(a) == 2 and all("height" not in x for x in a)

def test_seam_mismatch_counted():
    assert check_seams([1, 2], [1, 4], [0, 0], 1)["mismatches_above_tolerance"] == 1

def test_seed_search_budget_stop():
    result = search_seeds(lambda s: s, [1,2,3], lambda x: {"passed": True, "metrics": {"x": x}}, 2, 10, 2)
    assert result["evaluations"] == 2 and result["stop_reason"] == "max_evaluations"

def test_cli_actions(tmp_path):
    root = Path(__file__).parents[1]; env = {**__import__("os").environ, "PYTHONPATH": str(root / "src")}
    requests = {
      "audit": {"diff": {"add": {"a": {"owner": "GENERATED"}}}},
      "seam": {"tile_a_edge": [1,2], "tile_b_edge": [1,2], "offset_xy_cm": [0,0], "tolerance_cm": 0},
      "suitability": {"height_cm": [[0]*2 for _ in range(2)], "slope_deg": [[0]*2 for _ in range(2)], "water_mask": [[False]*2 for _ in range(2)], "road_mask_or_none": None, "cell_x_cm": 100, "cell_y_cm": 100, "window_cells": 1, "max_slope_deg": 1, "max_relief_cm": 1, "top_n": 1},
      "seed-search": {"seeds": [1,2], "max_evaluations": 1, "max_seconds": 10, "top_n": 1, "generator": {"width": 2, "height": 2, "terrain": "plains"}}
    }
    for action, request in requests.items():
        path = tmp_path / (action + ".json"); path.write_text(json.dumps(request))
        p = subprocess.run([sys.executable, "-m", "landscape_tool", "authoring", "--action", action, "--request", str(path)], cwd=root, env=env, capture_output=True, text=True)
        assert p.returncode == 0, p.stderr + p.stdout
        assert len(p.stdout.encode()) < 20000
        json.loads(p.stdout)
    bad = tmp_path / "bad.json"; bad.write_text("{}")
    p = subprocess.run([sys.executable, "-m", "landscape_tool", "authoring", "--action", "audit", "--request", str(bad)], cwd=root, env=env, capture_output=True, text=True)
    assert p.returncode != 0 and "Traceback" not in p.stdout + p.stderr and json.loads(p.stdout)["error"]

import json
import os
import subprocess
import sys


def config(**extra):
    value = {"width": 17, "height": 17, "seed": 7, "terrain": {"type": "plains"},
             "transform": {"origin_xy_cm": [0, 0], "scale_xyz_cm": [100, 100, 100], "location_z_cm": 0},
             "sea_level_sample": 30000, "placements": [], "spawn_points": [[8, 8]], "max_slope_deg": 90}
    value.update(extra)
    return value


def run(tmp_path, value, name):
    cfg = tmp_path / f"{name}.json"; out = tmp_path / f"{name}.out"
    cfg.write_text(json.dumps(value), encoding="utf-8")
    env = os.environ.copy(); env["PYTHONPATH"] = str((__import__("pathlib").Path(__file__).parents[1] / "src"))
    result = subprocess.run([sys.executable, "-m", "landscape_tool", "pipeline", "--config", str(cfg), "--output-dir", str(out)], capture_output=True, text=True, env=env)
    return result, out


def test_phase34_artifacts_status_weights_and_determinism(tmp_path):
    first, out1 = run(tmp_path, config(), "first")
    second, out2 = run(tmp_path, config(), "second")
    assert first.returncode == second.returncode == 0
    pipeline = json.loads((out1 / "pipeline.json").read_text())
    assert pipeline["status"] == "ok"
    for name in ("pcg_plan.json", "weightmap.json", "infra_plan.json", "verification.json", "pipeline.json"):
        assert json.loads((out1 / name).read_text()) is not None
        assert (out1 / name).read_bytes() == (out2 / name).read_bytes()
    weights = json.loads((out1 / "weightmap.json").read_text())
    rows, cols = len(next(iter(weights.values()))), len(next(iter(weights.values()))[0])
    for r in range(rows):
        for c in range(cols):
            assert abs(sum(grid[r][c] for grid in weights.values()) - 1.0) <= 1e-6


def test_phase34_invalid_spawn_exit_matches_json(tmp_path):
    result, out = run(tmp_path, config(spawn_points=[[999, 999]]), "invalid")
    assert result.returncode != 0
    assert json.loads((out / "pipeline.json").read_text())["status"] == "fail"

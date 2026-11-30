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


def run(tmp_path, value, name="config.json"):
    cfg = tmp_path / name; out = tmp_path / (name + ".out")
    cfg.write_text(json.dumps(value), encoding="utf-8")
    env = os.environ.copy(); env["PYTHONPATH"] = str((__import__("pathlib").Path(__file__).parents[1] / "src"))
    result = subprocess.run([sys.executable, "-m", "landscape_tool", "pipeline", "--config", str(cfg), "--output-dir", str(out)], capture_output=True, text=True, env=env)
    return result, out


def test_pipeline_cli_artifact_and_determinism(tmp_path):
    first, out1 = run(tmp_path, config())
    assert first.returncode == 0
    artifact = out1 / "pipeline.json"
    assert artifact.exists()
    data = json.loads(artifact.read_text())
    assert all(step["status"] in {"ok", "skipped", "fail"} and (step["status"] != "skipped" or step.get("reason")) for step in data["steps"].values())
    summary = json.loads(first.stdout)
    assert all(not isinstance(v, list) or len(v) <= 50 for v in summary.values())
    second, out2 = run(tmp_path, config(), "config2.json")
    assert second.returncode == 0
    assert artifact.read_bytes() == (out2 / "pipeline.json").read_bytes()


def test_invalid_spawn_is_reported(tmp_path):
    result, out = run(tmp_path, config(spawn_points=[[999, 999]]))
    assert result.returncode != 0
    assert json.loads((out / "pipeline.json").read_text())["steps"]["spawn"]["status"] == "fail"


def test_apply_requires_revision_without_traceback(tmp_path):
    result, _ = run(tmp_path, config(apply=True))
    assert result.returncode != 0
    assert "revision" in json.loads(result.stdout)["error"]
    assert "Traceback" not in result.stdout + result.stderr

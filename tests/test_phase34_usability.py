import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "src" / "landscape_tool.py"


def _run(*args, cwd=ROOT):
    return subprocess.run([sys.executable, str(CLI), *map(str, args)], cwd=cwd,
                          capture_output=True, text=True)


def _config(tmp_path):
    config = {
        "schema_version": 1, "seed": 3, "width": 33, "height": 33,
        "terrain": {"type": "mountains"},
        "transform": {"origin_xy_cm": [-1600, -1600], "unit_cm": 100,
                       "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]},
        "sea_level_sample": -100000,
        "tolerance_overrides": {"tree": {"max_slope_deg": 90, "max_float_cm": 50}},
        "placements": [{"kind": "tree", "count": 2, "footprint_half_extent_cm": [20, 20],
                        "min_spacing_cm": 200, "min_water_margin_cm": 0,
                        "tolerance": {"max_slope_deg": 90, "max_float_cm": 50}}],
    }
    path = tmp_path / "world.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    return path


def _build(tmp_path):
    build = tmp_path / "build"
    result = _run("build-world", "--world-config", _config(tmp_path), "--output-dir", build)
    assert build.exists(), result.stdout + result.stderr
    return build


def test_agent_op_dry_run_and_revision_errors(tmp_path):
    build = _build(tmp_path)
    payload = tmp_path / "payload.json"
    payload.write_text(json.dumps({"build_dir": str(build), "request": {"schema_version": 1, "operations": []}}))
    before = {p.name: p.read_bytes() for p in build.iterdir()}
    dry = _run("agent-op", "--operation", "apply_batch", "--payload-file", payload)
    assert dry.returncode != 0 and json.loads(dry.stdout)["error"]
    missing = dry
    assert "requires revision" in json.loads(missing.stdout)["error"]
    payload.write_text(json.dumps({"build_dir": str(build), "request": {"schema_version": 1, "operations": []}, "revision": 0}))
    dry = _run("agent-op", "--operation", "apply_batch", "--payload-file", payload)
    assert dry.returncode == 0 and json.loads(dry.stdout)["status"] == "dry_run"
    assert before == {p.name: p.read_bytes() for p in build.iterdir()}
    stale = _run("agent-op", "--operation", "apply_batch", "--payload-file", payload, "--revision", 99, "--apply")
    assert stale.returncode != 0 and "revision does not match" in json.loads(stale.stdout)["error"]


def test_preview_diff_and_default_hash(tmp_path):
    build = _build(tmp_path)
    diff = tmp_path / "diff.json"
    diff.write_text(json.dumps({"add": {"a": {"x_cm": 0, "y_cm": 0, "segment_id": "a"}},
                                "update": {"b": {"x_cm": 10, "y_cm": 10, "segment_id": "b"}},
                                "remove": {"c": {"x_cm": 20, "y_cm": 20, "segment_id": "c"}},
                                "conflicts": {"d": {"x_cm": 30, "y_cm": 30, "segment_id": "d"}}}))
    with_diff = tmp_path / "with-diff.html"
    result = _run("preview-3d", "--build-dir", build, "--output", with_diff, "--max-grid", 16,
                  "--diff-plan", diff)
    assert result.returncode == 0
    text = with_diff.read_text(encoding="utf-8")
    for category in ("added", "updated", "removed", "conflict"):
        assert category in text
    default = tmp_path / "default.html"
    result = _run("preview-3d", "--build-dir", build, "--output", default, "--max-grid", 16)
    assert result.returncode == 0
    assert hashlib.sha256(default.read_bytes()).hexdigest() == "1a30447526a7b44e81de1d0ccdef0cdbd9a71e7201e9f181f652773b6f4cf961"

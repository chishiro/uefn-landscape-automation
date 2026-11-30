import json
import subprocess
import sys
from pathlib import Path

import pytest
from heightmap_png import write_heightmap
from world_audit import compare_worlds
from world_model import Frame, ObjectRecord, WorldRecord


def make_build(root, *, samples=None, objects=(), regions=(), origin=(1000, -500), unit=100, revision=0):
    root.mkdir()
    samples = samples if samples is not None else [[32768]*3 for _ in range(2)]
    config = {"width": len(samples[0]), "height": len(samples), "protected_regions": list(regions),
              "transform": {"origin_xy_cm": origin, "unit_cm": unit, "scale_xyz_cm": [100, 100, 128], "location_z_cm": 0}}
    (root / "sidecar.json").write_text(json.dumps({"config": config}))
    (root / "objects.json").write_text(json.dumps(WorldRecord(Frame(origin, unit), list(objects)).to_dict()))
    (root / "revision.json").write_text(json.dumps({"revision": revision}))
    write_heightmap(root / "heightmap.png", samples)
    return root


def obj(key, *, x=1000, fixed=False, protected=False):
    return ObjectRecord(key, "tree", (x, -500, 0), (0, 0, 0), (1, 1, 1), fixed=fixed, protected=protected)


def test_identical_and_read_only(tmp_path):
    a = make_build(tmp_path / "a", objects=[obj("tree")])
    b = make_build(tmp_path / "b", objects=[obj("tree")], revision=1)
    prior = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    result = compare_worlds(a, b, max_changed_samples=0, max_changed_objects=0, max_abs_delta_cm=0)
    assert result["passed"] and not result["verified_in_uefn"]
    assert result["terrain"]["changed_bounds_col_row"] is None
    assert result["revision"] == {"before": 0, "after": 1}
    assert prior == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


def test_signed_height_stats_and_inclusive_limits(tmp_path):
    a = make_build(tmp_path / "a")
    b = make_build(tmp_path / "b", samples=[[32768, 32778, 32768], [32768, 32768, 32748]])
    result = compare_worlds(a, b, max_changed_samples=2, max_abs_delta_cm=20)
    assert result["passed"]
    t = result["terrain"]
    assert (t["raised_samples"], t["lowered_samples"], t["max_abs_delta_cm"], t["mean_abs_delta_cm"]) == (1, 1, 20, 5)
    assert t["changed_bounds_col_row"] == [1, 0, 2, 1]
    assert compare_worlds(a, b, max_changed_samples=1, max_abs_delta_cm=19)["failures"] == ["changed_sample_limit_exceeded", "height_delta_limit_exceeded"]


def test_protection_uses_baseline_and_offline_frame(tmp_path):
    a = make_build(tmp_path / "a", regions=[[1100, -500, 1100, -500]], objects=[obj("fixed", fixed=True), obj("p", protected=True)])
    b = make_build(tmp_path / "b", samples=[[32768, 32769, 32768], [32768]*3], objects=[obj("fixed", x=1200)])
    result = compare_worlds(a, b)
    assert not result["passed"]
    assert result["terrain"]["protected_changed_samples"] == 1
    assert result["objects"]["protected_changed"]["ids"] == ["fixed", "p"]
    assert set(result["failures"]) == {"protected_terrain_changed", "fixed_or_protected_objects_changed", "terrain_protection_footprint_changed"}


def test_objects_and_bounded_ids(tmp_path):
    a = make_build(tmp_path / "a", objects=[obj("a"), obj("b"), obj("c")])
    b = make_build(tmp_path / "b", objects=[obj("b", x=1100), obj("c"), obj("d"), obj("e")])
    result = compare_worlds(a, b, limit=1, max_changed_objects=3)
    assert result["objects"] == {"changed_count": 4, "added": {"count": 2, "ids": ["d"]}, "removed": {"count": 1, "ids": ["a"]}, "updated": {"count": 1, "ids": ["b"]}, "protected_changed": {"count": 0, "ids": []}}
    assert result["failures"] == ["object_change_limit_exceeded"]


@pytest.mark.parametrize("kwargs", [{"origin": (0, 0)}, {"unit": 200}, {"samples": [[0, 1], [2, 3]]}])
def test_incompatible_grids_refused(tmp_path, kwargs):
    a = make_build(tmp_path / "a")
    b = make_build(tmp_path / "b", **kwargs)
    with pytest.raises(ValueError, match="incompatible"):
        compare_worlds(a, b)


@pytest.mark.parametrize("kwargs", [{"max_abs_delta_cm": float("nan")}, {"max_changed_samples": -1}, {"limit": 51}])
def test_invalid_limits(tmp_path, kwargs):
    with pytest.raises(ValueError):
        compare_worlds(tmp_path, tmp_path, **kwargs)


def test_pending_edit_refused(tmp_path):
    a = make_build(tmp_path / "a")
    (a / ".batch-edit-journal").touch()
    with pytest.raises(ValueError, match="unfinished"):
        compare_worlds(a, a)


def test_cli_real_builds(tmp_path):
    from world_build import build_world
    config = {"width": 17, "height": 9, "seed": 7, "terrain": {"type": "plains"}, "transform": {"origin_xy_cm": [1000, -500], "scale_xyz_cm": [100, 100, 128], "location_z_cm": 0}, "sea_level_sample": 30000, "placements": []}
    a, b = tmp_path / "a", tmp_path / "b"
    assert build_world(config, a)["passed"]
    assert build_world(dict(config, seed=8), b)["passed"]
    cli = Path(__file__).resolve().parents[1] / "src" / "landscape_tool.py"
    result = subprocess.run([sys.executable, str(cli), "compare-worlds", "--before", str(a), "--after", str(b), "--max-changed-samples", "0"], capture_output=True, text=True)
    assert result.returncode == 1 and not result.stderr
    assert json.loads(result.stdout)["terrain"]["changed_samples"] > 0
    result = subprocess.run([sys.executable, str(cli), "compare-worlds", "--before", str(a), "--after", str(a)], capture_output=True, text=True)
    assert result.returncode == 0 and json.loads(result.stdout)["passed"]

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from batch_edit import execute_batch, undo_batch
from heightmap_png import write_heightmap
from uefn_export import export_package


def _build(root):
    grid = [[32768] * 65 for _ in range(65)]
    write_heightmap(root / "heightmap.png", grid)
    write_heightmap(root / "base_terrain.png", grid)
    (root / "sidecar.json").write_text(json.dumps({"config": {
        "transform": {"origin_xy_cm": [-3200, -3200], "unit_cm": 100,
                       "scale_xyz_cm": [100, 100, 100], "location_z_cm": 0},
        "sea_level_sample": 32768, "protected_regions": []}}), encoding="utf-8")
    (root / "objects.json").write_text(json.dumps({"version": 1,
        "frame": {"origin_xy_cm": [-3200, -3200], "unit_cm": 100},
        "objects": []}), encoding="utf-8")
    (root / "terrain_state.json").write_text(json.dumps({
        "schema_version": 1, "features_revision": 0,
        "generated_features_revision": 0, "manual_revision": 0,
        "derived_stale": []}), encoding="utf-8")
    (root / "water_mask.png").write_bytes(b"water-before")
    (root / "preview.png").write_bytes(b"preview-before")


def _request(*operations):
    return {"schema_version": 1, "operations": list(operations)}


def _terrain():
    return {"op": "terrain_edit", "shape": "raise", "centre_xy": [0, 0],
            "radius_cm": 0, "amount_cm": 100}


def _noop_feature():
    return {"op": "feature_add", "feature": {"id": "zero", "kind": "mountain",
            "center_cm": [100000, 100000], "radius_cm": 1, "amount_samples": 1,
            "seed": 0, "extra": {}}}


def test_terrain_change_marks_present_derived_files_stale_and_preserves_bytes(tmp_path):
    _build(tmp_path)
    before = {name: (tmp_path / name).read_bytes() for name in ("water_mask.png", "preview.png")}
    assert execute_batch(tmp_path, _request(_terrain()))["status"] == "committed"
    state = json.loads((tmp_path / "terrain_state.json").read_text())
    assert state["derived_stale"] == ["water_mask.png", "preview.png", "sidecar.json"]
    assert {name: (tmp_path / name).read_bytes() for name in before} == before


def test_export_refuses_stale_derived_without_package(tmp_path):
    _build(tmp_path)
    execute_batch(tmp_path, _request(_terrain()))
    package = tmp_path / "package"
    try:
        export_package(tmp_path, package)
    except ValueError as exc:
        assert str(exc).startswith("stale_derived:")
        assert "water_mask.png" in str(exc)
    else:
        raise AssertionError("stale derived export was accepted")
    assert not package.exists()


def test_noop_feature_change_does_not_mark_derived_files_stale(tmp_path):
    _build(tmp_path)
    assert execute_batch(tmp_path, _request(_noop_feature()))["status"] == "committed"
    assert json.loads((tmp_path / "terrain_state.json").read_text())["derived_stale"] == []


def test_undo_restores_terrain_state_bytes(tmp_path):
    _build(tmp_path)
    before = (tmp_path / "terrain_state.json").read_bytes()
    execute_batch(tmp_path, _request(_terrain()))
    assert undo_batch(tmp_path)["status"] == "undone"
    assert (tmp_path / "terrain_state.json").read_bytes() == before


def test_rebuild_resets_derived_stale_and_export_succeeds(tmp_path):
    _build(tmp_path)
    execute_batch(tmp_path, _request(_terrain()))
    config = {"width": 9, "height": 9, "seed": 1,
              "terrain": {"type": "plains", "params": {}},
              "transform": {"origin_xy_cm": [0, 0], "unit_cm": 100,
                             "scale_xyz_cm": [100, 100, 100], "location_z_cm": 0},
              "sea_level_sample": 32768, "placements": []}
    config_path = tmp_path / "world.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    rebuilt = tmp_path / "rebuilt"
    env = dict(__import__("os").environ)
    env["PYTHONPATH"] = str(Path(__file__).parents[1] / "src")
    subprocess.run([sys.executable, "-m", "landscape_tool", "build-world",
                    "--world-config", str(config_path), "--output-dir", str(rebuilt)],
                   check=True, capture_output=True, text=True, env=env)
    assert json.loads((rebuilt / "terrain_state.json").read_text())["derived_stale"] == []
    export_package(rebuilt, tmp_path / "package")

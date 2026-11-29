import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from batch_edit import execute_batch, redo_batch, undo_batch
from heightmap_png import read_heightmap, write_heightmap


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


def _terrain():
    return {"op": "terrain_edit", "shape": "raise", "centre_xy": [0, 0],
            "radius_cm": 0, "amount_cm": 100}


def _mountain():
    return {"op": "feature_add", "feature": {"id": "peak", "kind": "mountain",
            "center_cm": [0, 0], "radius_cm": 300, "amount_samples": 100,
            "seed": 0, "extra": {}}}


def _remove():
    return {"op": "feature_remove", "id": "peak"}


def _request(*operations):
    return {"schema_version": 1, "operations": list(operations)}


def _centre(root):
    return read_heightmap(root / "heightmap.png")[0][32][32]


def test_manual_layer_survives_feature_remove(tmp_path):
    _build(tmp_path)
    execute_batch(tmp_path, _request(_terrain()))
    assert _centre(tmp_path) == 32896
    execute_batch(tmp_path, _request(_mountain()))
    assert _centre(tmp_path) != 32768
    execute_batch(tmp_path, _request(_remove()))
    assert _centre(tmp_path) == 32896


def test_same_batch_keeps_manual_edit_after_feature_regeneration(tmp_path):
    _build(tmp_path)
    execute_batch(tmp_path, _request(_terrain(), _mountain()))
    assert _centre(tmp_path) == 32896 + 100


def test_terrain_edit_undo_redo_restores_manual_layer_bytes(tmp_path):
    _build(tmp_path)
    base = (tmp_path / "heightmap.png").read_bytes()
    execute_batch(tmp_path, _request(_terrain()))
    edited = (tmp_path / "heightmap.png").read_bytes()
    manual = (tmp_path / "manual_edits.json").read_bytes()
    assert undo_batch(tmp_path)["status"] == "undone"
    assert not (tmp_path / "manual_edits.json").exists()
    assert (tmp_path / "heightmap.png").read_bytes() == base
    assert redo_batch(tmp_path)["status"] == "redone"
    assert (tmp_path / "heightmap.png").read_bytes() == edited
    assert (tmp_path / "manual_edits.json").read_bytes() == manual


def test_feature_dry_run_does_not_write_after_manual_edit(tmp_path):
    _build(tmp_path)
    execute_batch(tmp_path, _request(_terrain()))
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    result = execute_batch(tmp_path, _request(_mountain()), dry_run=True)
    assert result["status"] == "dry_run"
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()} == before


def test_recovery_restores_manual_layer_after_replace_crash(tmp_path, monkeypatch):
    _build(tmp_path)
    execute_batch(tmp_path, _request(_terrain()))
    before = (tmp_path / "manual_edits.json").read_bytes()
    import batch_edit
    original = batch_edit.os.replace
    calls = 0

    def crash_once(source, target):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("simulated crash")
        return original(source, target)

    monkeypatch.setattr(batch_edit.os, "replace", crash_once)
    failed = execute_batch(tmp_path, _request(_mountain()))
    assert failed["status"] == "rolled_back"
    monkeypatch.setattr(batch_edit.os, "replace", original)
    result = execute_batch(tmp_path, _request(_mountain()))
    assert result["recovered"] is True
    assert (tmp_path / "manual_edits.json").read_bytes() == before

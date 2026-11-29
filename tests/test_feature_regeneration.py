import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from batch_edit import execute_batch
from heightmap_png import read_heightmap, write_heightmap
from feature_regen import regenerate_full, regenerate_local
from features import Feature, FeatureSet
from world_model import Frame


def _build(root, features=None, base=True):
    grid = [[32768] * 65 for _ in range(65)]
    write_heightmap(root / "heightmap.png", grid)
    if base:
        write_heightmap(root / "base_terrain.png", grid)
    (root / "sidecar.json").write_text(json.dumps({"config": {
        "transform": {"origin_xy_cm": [-3200, -3200], "unit_cm": 100,
                       "scale_xyz_cm": [100, 100, 100], "location_z_cm": 0},
        "sea_level_sample": 32768, "protected_regions": []}}), encoding="utf-8")
    (root / "objects.json").write_text(json.dumps({"version": 1, "frame": {"origin_xy_cm": [-3200, -3200], "unit_cm": 100}, "objects": []}), encoding="utf-8")
    if features is not None:
        (root / "features.json").write_text(json.dumps({"schema_version": 1, "features": features}), encoding="utf-8")


def _mountain(fid="peak", center=(0, 0), radius=300, amount=100):
    return {"id": fid, "kind": "mountain", "center_cm": list(center),
            "radius_cm": radius, "amount_samples": amount, "seed": 0, "extra": {}}


def _request(*ops, **extra):
    return {"schema_version": 1, "operations": list(ops), **extra}


def test_feature_add_regenerates_from_base_and_reports_local(tmp_path):
    _build(tmp_path)
    result = execute_batch(tmp_path, _request({"op": "feature_add", "feature": _mountain()}))
    assert result["terrain_effect"] == "applied"
    assert result["regeneration"] in {"local", "full"}
    assert result["regenerated_cells"] > 0
    assert any(value != 32768 for row in read_heightmap(tmp_path / "heightmap.png")[0] for value in row)


def test_feature_remove_restores_base_and_unsupported_is_rejected(tmp_path):
    _build(tmp_path, [_mountain()])
    execute_batch(tmp_path, _request({"op": "feature_remove", "id": "peak"}))
    assert (tmp_path / "heightmap.png").read_bytes() == (tmp_path / "base_terrain.png").read_bytes()
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    result = execute_batch(tmp_path, _request({"op": "feature_add", "feature": {**_mountain(), "id": "bad", "kind": "unsupported"}}))
    assert result["error"]["code"] == "unsupported_feature"
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()} == before


def test_feature_revision_state_and_dry_run(tmp_path):
    _build(tmp_path)
    result = execute_batch(tmp_path, _request({"op": "feature_add", "feature": _mountain()}), dry_run=True)
    assert result["regenerated_cells"] > 0 and result["terrain_effect"] == "applied"
    assert not (tmp_path / "terrain_state.json").exists()
    execute_batch(tmp_path, _request({"op": "feature_add", "feature": _mountain()}))
    state = json.loads((tmp_path / "terrain_state.json").read_text())
    assert state["features_revision"] == 1 and state["manual_revision"] == 0


def test_local_move_matches_full_without_calling_full(monkeypatch):
    base = [[32768] * 65 for _ in range(65)]
    frame = Frame((-3200, -3200), 100)
    before = FeatureSet([Feature("peak", "mountain", (0, 0), 300, 100)])
    after = before.move("peak", (900, 700))

    def fail_full(*args, **kwargs):
        raise AssertionError("regenerate_full must not be called")

    monkeypatch.setattr("feature_regen.regenerate_full", fail_full)
    local = regenerate_local(base, before, after, frame=frame, unit_cm=100)
    expected = regenerate_full(base, after, frame=frame, unit_cm=100)
    assert local == expected


def test_manual_edit_regeneration_uses_real_build_transform():
    base = [[32768] * 5 for _ in range(5)]
    frame = Frame((-200, -200), 100)
    edit = {"shape": "raise", "centre_xy": [0, 0], "radius_cm": 0, "amount_cm": 40}
    transform = {"scale_xyz_cm": [100, 100, 40], "location_z_cm": 500}
    actual = regenerate_full(base, FeatureSet(), [edit], frame=frame, unit_cm=100, transform=transform)
    from batch_terrain import apply_terrain_edit
    expected, _ = apply_terrain_edit(base, transform, frame, edit)
    assert actual == expected

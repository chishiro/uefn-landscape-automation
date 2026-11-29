import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from batch_edit import execute_batch
from heightmap_png import read_heightmap, write_heightmap


def _build(root, protected):
    grid = [[32768] * 65 for _ in range(65)]
    write_heightmap(root / "heightmap.png", grid)
    write_heightmap(root / "base_terrain.png", grid)
    (root / "objects.json").write_text(json.dumps({
        "version": 1,
        "frame": {"origin_xy_cm": [0, 0], "unit_cm": 100},
        "objects": [],
    }), encoding="utf-8")
    (root / "sidecar.json").write_text(json.dumps({"config": {
        "transform": {"origin_xy_cm": [0, 0], "unit_cm": 100,
                       "scale_xyz_cm": [100, 100, 100], "location_z_cm": 0},
        "sea_level_sample": 32768,
        "protected_regions": [protected],
    }}), encoding="utf-8")


def _request(feature):
    return {"schema_version": 1, "operations": [{"op": "feature_add", "feature": feature}]}


def _mountain(center, radius=50):
    return {"id": "peak", "kind": "mountain", "center_cm": list(center),
            "radius_cm": radius, "amount_samples": 100, "seed": 0, "extra": {}}


def _files(root):
    return {path.name: path.read_bytes() for path in root.iterdir() if path.is_file()}


def test_feature_inside_protected_region_rejects_atomically(tmp_path):
    _build(tmp_path, [0, 0, 200, 200])
    before = _files(tmp_path)
    result = execute_batch(tmp_path, _request(_mountain((100, 100))))
    assert result["status"] == "rejected"
    assert result["error"]["code"] == "protected_terrain"
    assert _files(tmp_path) == before
    assert not list(tmp_path.glob(".batch-edit-*.tmp"))


def test_terrain_raise_inside_protected_region_rejects_atomically(tmp_path):
    _build(tmp_path, [0, 0, 200, 200])
    before = _files(tmp_path)
    result = execute_batch(tmp_path, {"schema_version": 1, "operations": [{
        "op": "terrain_edit", "shape": "raise", "centre_xy": [100, 100],
        "radius_cm": 50, "amount_cm": 100,
    }]})
    assert result["status"] == "rejected"
    assert result["error"]["code"] == "protected_terrain"
    assert _files(tmp_path) == before


def test_feature_outside_protected_region_commits(tmp_path):
    _build(tmp_path, [0, 0, 200, 200])
    result = execute_batch(tmp_path, _request(_mountain((1000, 1000))))
    assert result["status"] == "committed"


def test_feature_touching_border_preserves_protected_cells(tmp_path):
    _build(tmp_path, [0, 0, 200, 200])
    before, _ = read_heightmap(tmp_path / "heightmap.png")
    result = execute_batch(tmp_path, _request(_mountain((300, 100), radius=100)))
    after, _ = read_heightmap(tmp_path / "heightmap.png")
    assert result["status"] == "committed"
    assert all(after[row][column] == before[row][column]
               for row in range(3) for column in range(3))
    assert any(after[row][column] != before[row][column]
               for row in range(3) for column in range(3, 5))


def test_dry_run_inside_protected_region_rejects_without_writing(tmp_path):
    _build(tmp_path, [0, 0, 200, 200])
    before = _files(tmp_path)
    result = execute_batch(tmp_path, _request(_mountain((100, 100))), dry_run=True)
    assert result["status"] == "rejected"
    assert result["error"]["code"] == "protected_terrain"
    assert _files(tmp_path) == before
    assert not list(tmp_path.glob(".batch-edit-*.tmp"))

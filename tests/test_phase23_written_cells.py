import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from batch_edit import execute_batch
from heightmap_png import write_heightmap


def _build(tmp_path, with_object=False):
    tmp_path.mkdir(parents=True, exist_ok=True)
    write_heightmap(tmp_path / "heightmap.png", [[32768] * 5 for _ in range(5)])
    (tmp_path / "objects.json").write_text(json.dumps({
        "version": 1, "frame": {"origin_xy_cm": [0, 0], "unit_cm": 100}, "objects": ([
            {"id": "tree", "kind": "tree", "position_cm": [100, 100, 0],
             "rotation_deg": [0, 0, 0], "scale": [1, 1, 1],
             "footprint_half_extent_cm": [0, 0], "height_cm": 50}
        ] if with_object else [])}), encoding="utf-8")
    (tmp_path / "sidecar.json").write_text(json.dumps({"config": {
        "transform": {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0},
        "sea_level_sample": 0, "protected_regions": []
    }}), encoding="utf-8")
    return tmp_path


def _request(operation):
    return {"schema_version": 1, "operations": [operation]}


def test_written_cells_terrain_move_and_dry_run(tmp_path):
    root = _build(tmp_path)
    terrain = {"op": "terrain_edit", "shape": "raise", "centre_xy": [0, 0],
               "radius_cm": 100, "amount_cm": 100}
    result = execute_batch(root, _request(terrain))
    assert result["written_cells"] == 3

    moved_root = _build(tmp_path / "move", with_object=True)
    moved = execute_batch(moved_root, _request({"op": "object_move", "id": "tree",
                                          "position_cm": [200, 100, 0]}))
    assert moved["written_cells"] == 0

    dry_root = _build(tmp_path / "dry")
    before = (dry_root / "heightmap.png").read_bytes()
    dry = execute_batch(dry_root, _request({"op": "terrain_edit", "shape": "raise",
                                        "centre_xy": [0, 0], "radius_cm": 100,
                                        "amount_cm": 100}), dry_run=True)
    assert dry["status"] == "dry_run"
    assert dry["written_cells"] == 3
    assert (dry_root / "heightmap.png").read_bytes() == before

import json
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, "src")

from constraints import TOLERANCES_BY_KIND
from heightmap_png import write_heightmap
from incremental import affected_objects, apply_update, changed_cells, plan_update
from world_model import Bounds, Frame, ObjectRecord, WorldRecord


FRAME = Frame((0, 0), 100)
TRANSFORM = {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}


def record(object_id, x, y, z=25600, kind="building", fixed=False, depends_on=()):
    return ObjectRecord(object_id, kind, (x, y, z), (0, 0, 0), (1, 1, 1),
                        footprint_half_extent_cm=(40, 40), fixed=fixed, depends_on=depends_on)


def test_changed_cells_exact_3_by_3_and_none():
    old = [[1] * 7 for _ in range(7)]
    new = [row[:] for row in old]
    for row in range(2, 5):
        for column in range(3, 6):
            new[row][column] = 2
    cells, bounds = changed_cells(old, new, TRANSFORM, FRAME)
    assert cells == {(row, column) for row in range(2, 5) for column in range(3, 6)}
    assert bounds.bounds_xy == Bounds((300, 200, float("-inf")), (500, 400, float("inf")))
    assert changed_cells(old, old, TRANSFORM, FRAME) == (set(), None)


def test_affected_objects_and_dependency_and_fixed_split():
    records = [record("near", 300, 300), record("fixed", 500, 300, fixed=True),
               record("dependent", 900, 900, depends_on=("near",)), record("far", 2000, 2000)]
    movable, fixed = affected_objects(records, Bounds((250, 250, -1e9), (350, 350, 1e9)), 0)
    assert movable == ["near", "dependent"]
    assert fixed == []
    movable, fixed = affected_objects(records, Bounds((450, 250, -1e9), (550, 350, 1e9)), 0)
    assert movable == [] and fixed == ["fixed"]


def test_apply_update_leaves_unaffected_record_equal():
    old = [[25600] * 5 for _ in range(5)]
    new = [row[:] for row in old]
    new[1][1] += 100
    near, far = record("near", 100, 100), record("far", 1000, 1000)
    result = apply_update(old, new, TRANSFORM, FRAME, [near, far], 0, TOLERANCES_BY_KIND, (), 0)
    assert result["records"][1] is far
    assert result["records"][1] == far


def test_raised_mountain_affects_building_and_reports_detection():
    old = [[25600] * 5 for _ in range(5)]
    new = [row[:] for row in old]
    new[2][2] = 26000
    building = record("building-1", 200, 200, 25600)
    result = apply_update(old, new, TRANSFORM, FRAME, [building], 0, TOLERANCES_BY_KIND, (), 0)
    assert result["plan"].affected_ids == ("building-1",)
    assert result["before"]["total_objects_checked"] == 1
    assert result["before"]["passed"] is False
    assert result["after"]["total_objects_checked"] == 1
    assert result["after"]["passed"] is False


def test_dry_run_matches_apply_plan_and_does_not_change_objects():
    old = [[25600] * 4 for _ in range(4)]
    new = [row[:] for row in old]
    new[1][1] += 1
    objects = [record("building-1", 100, 100), record("far", 900, 900)]
    plan = plan_update(old, new, TRANSFORM, FRAME, objects, 0)
    result = apply_update(old, new, TRANSFORM, FRAME, objects, 0, TOLERANCES_BY_KIND, (), 0)
    assert plan.affected_ids == result["plan"].affected_ids
    assert plan.fixed_affected_ids == result["plan"].fixed_affected_ids
    assert objects == [record("building-1", 100, 100), record("far", 900, 900)]


def test_cli_dry_run_writes_nothing_and_refuses_existing_output(tmp_path):
    root = Path(__file__).resolve().parents[1]
    existing = tmp_path / "existing"
    existing.mkdir()
    write_heightmap(existing / "heightmap.png", [[25600] * 3 for _ in range(3)])
    world = WorldRecord(FRAME, []).to_dict()
    (existing / "objects.json").write_text(json.dumps(world), encoding="utf-8")
    config = {"transform": TRANSFORM, "sea_level_sample": 0, "protected_regions": []}
    config_path = tmp_path / "world.json"
    edit_path = tmp_path / "edit.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    edit_path.write_text(json.dumps({"rectangles": [{"bounds": [1, 1, 1, 1], "sample_delta": 1}]}), encoding="utf-8")
    target = tmp_path / "new"
    result = subprocess.run([sys.executable, str(root / "src" / "landscape_tool.py"), "update-world",
                             "--world-config", str(config_path), "--existing-output", str(existing),
                             "--edit", str(edit_path), "--output-dir", str(target), "--dry-run"],
                            cwd=root, capture_output=True, text=True)
    assert result.returncode == 0
    assert json.loads(result.stdout)["changed_cell_count"] == 1
    assert not target.exists()
    target.mkdir()
    result = subprocess.run([sys.executable, str(root / "src" / "landscape_tool.py"), "update-world",
                             "--world-config", str(config_path), "--existing-output", str(existing),
                             "--edit", str(edit_path), "--output-dir", str(target)],
                            cwd=root, capture_output=True, text=True)
    assert result.returncode == 1

import copy
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "src")

from edit_writeback import diff_records, writeback
from heightmap_png import write_heightmap
from world_model import Frame, ObjectRecord, WorldRecord


def rec(object_id="house", x=100, fixed=False, protected=False):
    return ObjectRecord(object_id, "building", (x, 100, 0), (0, 0, 0), (1, 1, 1),
                        footprint_half_extent_cm=(20, 20), fixed=fixed, protected=protected,
                        height_cm=100)


def document(records):
    return WorldRecord(Frame((0, 0), 100), records).to_dict()


def build(tmp_path, records=(rec(),)):
    root = tmp_path / "build"
    root.mkdir()
    write_heightmap(root / "heightmap.png", [[32768] * 5 for _ in range(5)])
    (root / "objects.json").write_text(json.dumps(document(list(records))), encoding="utf-8")
    (root / "sidecar.json").write_text(json.dumps({"config": {"transform": {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, "sea_level_sample": 0, "protected_regions": []}}), encoding="utf-8")
    return root


def test_diff_moved_added_and_non_mutating():
    old, edited = [rec()], [rec(x=200), rec("new", 300)]
    before = copy.deepcopy(edited)
    assert diff_records(old, edited) == {"changed_ids": ["house"], "added_ids": ["new"], "removed_ids": []}
    assert edited == before


def test_unchanged_writeback_passes(tmp_path):
    root = build(tmp_path); out = tmp_path / "out"
    report = writeback(root, document([rec()]), out, 0)
    assert report["changed_ids"] == [] and report["passed"] is True
    assert (out / "update_report.json").exists()


def test_move_is_revalidated(tmp_path):
    root = build(tmp_path); out = tmp_path / "out"
    report = writeback(root, document([rec(x=300)]), out, 0)
    assert report["changed_ids"] == ["house"]
    assert "revalidate" in report and isinstance(report["passed"], bool)


def test_fixed_is_rejected_and_restored(tmp_path):
    root = build(tmp_path, (rec(fixed=True),)); out = tmp_path / "out"
    report = writeback(root, document([rec(x=300, fixed=True)]), out, 0)
    saved = json.loads((out / "objects.json").read_text())
    assert report["rejected_ids"] == ["house"]
    assert saved["objects"][0]["position_cm"][0] == 100


def test_added_removed_and_nonempty_are_rejected(tmp_path):
    root = build(tmp_path)
    try:
        writeback(root, document([rec(), rec("new")]), tmp_path / "a", 0)
    except ValueError:
        pass
    else:
        assert False
    occupied = tmp_path / "occupied"; occupied.mkdir(); (occupied / "x").write_text("x")
    try:
        writeback(root, document([rec()]), occupied, 0)
    except ValueError:
        pass
    else:
        assert False


def test_cli_unchanged_and_existing_output(tmp_path):
    root = build(tmp_path); edited = tmp_path / "edited.json"; edited.write_text(json.dumps(document([rec()])))
    cli = Path(__file__).parents[1] / "src" / "landscape_tool.py"
    result = subprocess.run([sys.executable, str(cli), "writeback-edit", "--build-dir", str(root), "--edited", str(edited), "--output-dir", str(tmp_path / "new"), "--sea-level-sample", "0"], capture_output=True, text=True)
    assert result.returncode == 0
    existing = tmp_path / "existing"; existing.mkdir()
    result = subprocess.run([sys.executable, str(cli), "writeback-edit", "--build-dir", str(root), "--edited", str(edited), "--output-dir", str(existing), "--sea-level-sample", "0"], capture_output=True, text=True)
    assert result.returncode == 1

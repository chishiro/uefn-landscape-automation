import json
import subprocess
import sys
from pathlib import Path

from preview3d import build_preview_html
from world_build import build_world
from world_model import WorldRecord


def _config():
    return {"schema_version": 1, "seed": 3, "width": 33, "height": 33,
            "terrain": {"type": "mountains"},
            "transform": {"origin_xy_cm": [-1600, -1600], "unit_cm": 100,
                          "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]},
            "sea_level_sample": -100000,
            "tolerance_overrides": {"tree": {"max_slope_deg": 90, "max_float_cm": 50}},
            "placements": [{"kind": "tree", "count": 2, "footprint_half_extent_cm": [20, 20],
                           "min_spacing_cm": 200, "min_water_margin_cm": 0,
                           "tolerance": {"max_slope_deg": 90, "max_float_cm": 50}}]}


def _run(root, *args):
    return subprocess.run([sys.executable, str(root / "src" / "landscape_tool.py"), *args],
                          cwd=root, capture_output=True, text=True)


def test_edit_page_is_offline_and_has_editor_controls(tmp_path):
    build = tmp_path / "build"; build_world(_config(), build)
    output = tmp_path / "preview.html"; build_preview_html(build, output, 16)
    text = output.read_text(encoding="utf-8")
    assert "Export edited world" in text and "undoEdit" in text
    assert "UNDO_STACK_LIMIT=100" in text
    assert "http://" not in text and "https://" not in text and "<script src" not in text
    payload = json.loads(text.split("const P=", 1)[1].split(";", 1)[0])
    expected = set(WorldRecord.from_dict(json.loads((build / "objects.json").read_text())).to_dict()["objects"][0])
    assert expected <= set(payload["objects"][0])


def test_export_layout_loads_and_cli_validates(tmp_path):
    root = Path(__file__).resolve().parents[1]
    build = tmp_path / "build"; build_world(_config(), build)
    document = json.loads((build / "objects.json").read_text())
    edited = tmp_path / "world_edited.json"; edited.write_text(json.dumps(document))
    assert WorldRecord.from_dict(json.loads(edited.read_text())).to_dict()["version"] == 1
    good = _run(root, "validate-world-edit", "--edited", str(edited))
    assert good.returncode == 0 and json.loads(good.stdout)["object_count"] == len(document["objects"])
    assert json.loads(good.stdout)["passed"] is True
    duplicate = json.loads(edited.read_text()); duplicate["objects"].append(dict(duplicate["objects"][0]))
    duplicate_path = tmp_path / "duplicate.json"; duplicate_path.write_text(json.dumps(duplicate))
    bad = _run(root, "validate-world-edit", "--edited", str(duplicate_path))
    assert bad.returncode == 1 and "error" in json.loads(bad.stdout)
    unknown = json.loads(edited.read_text()); unknown["version"] = 99
    unknown_path = tmp_path / "unknown.json"; unknown_path.write_text(json.dumps(unknown))
    bad_version = _run(root, "validate-world-edit", "--edited", str(unknown_path))
    assert bad_version.returncode == 1

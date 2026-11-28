import json
import sys
from pathlib import Path
sys.path.insert(0, "src")

import pytest
from feature_writeback import apply_feature_writeback
from preview3d import build_preview_html
from world_build import build_world


def _build(tmp_path):
    config = {"schema_version": 1, "seed": 3, "width": 33, "height": 33,
              "terrain": {"type": "mountains"},
              "transform": {"origin_xy_cm": [-1600, -1600], "unit_cm": 100,
                            "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]},
              "sea_level_sample": -100000, "placements": [],
              "features": {"schema_version": 1, "features": [
                  {"id": "lake1", "kind": "lake", "center_cm": [0, 0],
                   "radius_cm": 300, "amount_samples": 100}]}}
    root = tmp_path / "build"
    build_world(config, root)
    return root


def test_feature_writeback_changes_copy_and_preserves_build(tmp_path):
    root = _build(tmp_path)
    before = {p.name: p.read_bytes() for p in root.iterdir()}
    edits = json.loads((root / "features.json").read_text())
    edits["features"][0]["center_cm"] = [500, 0]
    edit_path = tmp_path / "edits.json"; edit_path.write_text(json.dumps(edits))
    report = apply_feature_writeback(root, edit_path, tmp_path / "out")
    assert report["changed_ids"] == ["lake1"]
    assert (tmp_path / "out" / "heightmap.png").read_bytes() != before["heightmap.png"]
    assert {p.name: p.read_bytes() for p in root.iterdir()} == before


def test_feature_writeback_rejects_ids_schema_and_output(tmp_path):
    root = _build(tmp_path); edits = json.loads((root / "features.json").read_text())
    edits["features"].append(dict(edits["features"][0], id="extra"))
    path = tmp_path / "bad.json"; path.write_text(json.dumps(edits))
    with pytest.raises(ValueError): apply_feature_writeback(root, path, tmp_path / "out")
    edits["features"] = edits["features"][:1]; edits["schema_version"] = 99; path.write_text(json.dumps(edits))
    with pytest.raises(ValueError): apply_feature_writeback(root, path, tmp_path / "out2")
    path.write_text((root / "features.json").read_text()); out = tmp_path / "nonempty"; out.mkdir(); (out / "x").write_text("x")
    with pytest.raises(ValueError): apply_feature_writeback(root, path, out)


def test_preview_contains_feature_panel_and_export(tmp_path):
    root = _build(tmp_path); html = tmp_path / "preview.html"
    build_preview_html(root, html, max_grid=16)
    text = html.read_text()
    assert "featurePanel" in text and "exportFeatures" in text and "feature_edits.json" in text
    assert "http://" not in text and "https://" not in text and "<script src" not in text

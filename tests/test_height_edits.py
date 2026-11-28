import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from height_edits import apply_height_edits, validate_height_edits
from heightmap_png import read_heightmap
from preview3d import build_preview_html
from world_build import build_world


def doc(full=(4, 4), rows=(0, 3), columns=(0, 3), edits=None):
    return {"schema_version": 1, "decimated_dimensions": [len(columns), len(rows)],
            "full_resolution_dimensions": list(full),
            "decimation_mapping": {"rows": list(rows), "columns": list(columns)},
            "edits": [] if edits is None else edits}


def test_validate_height_edits_rejects_bad_documents():
    for bad in (
        {"row": 9, "column": 0, "delta_cm": 1},
        {"row": 0, "column": 0, "delta_cm": float("nan")},
    ):
        with pytest.raises(ValueError): validate_height_edits(doc(edits=[bad]), [4, 4])
    with pytest.raises(ValueError): validate_height_edits({**doc(), "schema_version": 2}, [4, 4])
    with pytest.raises(ValueError): validate_height_edits(doc(full=(5, 4)), [4, 4])


def test_apply_spreads_clamps_and_does_not_mutate():
    source = [[32768] * 4 for _ in range(4)]
    result = apply_height_edits(source, doc(edits=[{"row": 0, "column": 0, "delta_cm": 100}]), 100)
    assert result[0][0] == 32896 and result[1][1] == 32896 and result[2][2] == 32768
    assert source == [[32768] * 4 for _ in range(4)]
    high = [[65535] * 4 for _ in range(4)]
    low = [[0] * 4 for _ in range(4)]
    assert max(map(max, apply_height_edits(high, doc(edits=[{"row": 0, "column": 0, "delta_cm": 100000}]), 100))) == 65535
    assert min(map(min, apply_height_edits(low, doc(edits=[{"row": 0, "column": 0, "delta_cm": -100000}]), 100))) == 0


def _config():
    return {"schema_version": 1, "seed": 3, "width": 9, "height": 9,
            "terrain": {"type": "mountains"}, "transform": {"origin_xy_cm": [-400, -400], "unit_cm": 100,
            "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]}, "sea_level_sample": -100000,
            "placements": []}


def test_cli_outputs_and_preserves_build(tmp_path):
    root = Path(__file__).resolve().parents[1]
    build = tmp_path / "build"; build_world(_config(), build)
    before = {name: hashlib.sha256((build / name).read_bytes()).hexdigest() for name in ("heightmap.png", "objects.json")}
    edits = tmp_path / "edits.json"; edits.write_text(json.dumps(doc(full=(9, 9), rows=(0, 4, 8), columns=(0, 4, 8), edits=[{"row": 1, "column": 1, "delta_cm": 50}])) )
    output = tmp_path / "out"
    command = [sys.executable, str(root / "src/landscape_tool.py"), "apply-height-edits", "--build-dir", str(build), "--edits", str(edits), "--output-dir", str(output)]
    assert subprocess.run(command, capture_output=True, text=True).returncode == 0
    assert (output / "height_edit_report.json").is_file() and (output / "height_edit_report.md").is_file()
    assert before == {name: hashlib.sha256((build / name).read_bytes()).hexdigest() for name in before}
    nonempty = tmp_path / "nonempty"; nonempty.mkdir(); (nonempty / "x").write_text("x")
    assert subprocess.run([*command[:-1], str(nonempty)], capture_output=True, text=True).returncode == 1


def test_preview_has_offline_height_brush_and_export(tmp_path):
    build = tmp_path / "build"; build_world(_config(), build)
    output = tmp_path / "preview.html"; build_preview_html(build, output, 4)
    text = output.read_text(encoding="utf-8")
    assert "brushAt" in text and "exportHeightEdits" in text and "height_edits.json" in text
    assert "http://" not in text and "https://" not in text and "<script src" not in text

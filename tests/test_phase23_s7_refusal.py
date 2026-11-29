import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from heightmap_png import write_heightmap
from uefn_export import export_package


def _build(root):
    grid = [[32768] * 65 for _ in range(65)]
    write_heightmap(root / "heightmap.png", grid)
    write_heightmap(root / "base_terrain.png", grid)
    (root / "sidecar.json").write_text(json.dumps({"config": {"transform": {"origin_xy_cm": [-3200, -3200], "unit_cm": 100, "scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, "sea_level_sample": 32768, "protected_regions": []}}))
    (root / "objects.json").write_text(json.dumps({"version": 1, "frame": {"origin_xy_cm": [-3200, -3200], "unit_cm": 100}, "objects": []}))


def _files_bytes(root):
    return {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def test_refuses_nonempty_derived_stale_without_changing_build(tmp_path):
    _build(tmp_path)
    (tmp_path / "terrain_state.json").write_text(json.dumps({"derived_stale": ["heightmap"]}))
    before = _files_bytes(tmp_path)
    package = tmp_path / "package"

    with pytest.raises(ValueError, match=r"^stale_derived"):
        export_package(tmp_path, package)

    assert _files_bytes(tmp_path) == before
    assert not package.exists()


def test_refuses_stale_terrain_without_changing_build(tmp_path):
    _build(tmp_path)
    (tmp_path / "terrain_state.json").write_text(json.dumps({"features_revision": 2, "generated_features_revision": 1}))
    before = _files_bytes(tmp_path)
    package = tmp_path / "package"

    with pytest.raises(ValueError, match=r"^stale_terrain$"):
        export_package(tmp_path, package)

    assert _files_bytes(tmp_path) == before
    assert not package.exists()


def test_refusal_does_not_write_heightmap_cells(tmp_path):
    _build(tmp_path)
    (tmp_path / "terrain_state.json").write_text(json.dumps({"derived_stale": ["heightmap"]}))
    before = (tmp_path / "heightmap.png").read_bytes()

    with pytest.raises(ValueError, match=r"^stale_derived"):
        export_package(tmp_path, tmp_path / "package")

    assert (tmp_path / "heightmap.png").read_bytes() == before

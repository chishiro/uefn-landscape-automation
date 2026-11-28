import hashlib
import json
import subprocess
import sys

import pytest

from heightmap_png import read_heightmap
from terrain_generator import generate_heightmap


def test_seed_and_range():
    first = generate_heightmap(20, 18, 4, "hills")
    assert first == generate_heightmap(20, 18, 4, "hills")
    assert first != generate_heightmap(20, 18, 5, "hills")
    assert all(0 <= value <= 65535 for row in first for value in row)


def test_invalid_inputs():
    with pytest.raises(ValueError): generate_heightmap(1, 2, 1, "plains")
    with pytest.raises(ValueError): generate_heightmap(2, 2, 1, "unknown")


def test_mountains_more_relief_than_plains():
    mountain = generate_heightmap(40, 40, 8, "mountains")
    plain = generate_heightmap(40, 40, 8, "plains")
    assert max(max(row) for row in mountain) - min(min(row) for row in mountain) > max(max(row) for row in plain) - min(min(row) for row in plain)


def test_island_has_sea_corners_and_land_centre():
    island = generate_heightmap(41, 41, 8, "island")
    assert all(island[y][x] < 22000 for y, x in ((0, 0), (0, 40), (40, 0), (40, 40)))
    assert island[20][20] > 22000


def test_cli_writes_png_sidecar_and_refuses_overwrite(tmp_path):
    config = tmp_path / "terrain.json"
    output = tmp_path / "terrain.png"
    sidecar = tmp_path / "terrain.sidecar.json"
    config.write_text(json.dumps({"schema_version": 1, "name": "test", "width": 12, "height": 10,
                                  "seed": 3, "terrain": "hills"}))
    command = [sys.executable, "src/landscape_tool.py", "generate-terrain", "--terrain-config", str(config),
               "--output", str(output), "--sidecar-output", str(sidecar)]
    assert subprocess.run(command).returncode == 0
    assert read_heightmap(output)[0]
    assert json.loads(sidecar.read_text())["output_sha256"] == hashlib.sha256(output.read_bytes()).hexdigest()
    assert subprocess.run(command).returncode == 1

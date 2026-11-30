import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from heightmap_png import read_heightmap
from terrain_generator import TERRAIN_DEFAULTS, generate_heightmap
from world_build import build_world


TEMPLATE_DIR = Path(__file__).parents[1] / "examples" / "templates"


def templates():
    return sorted(TEMPLATE_DIR.glob("*.json"))


def test_templates_parse_and_use_supported_fields():
    for path in templates():
        config = json.loads(path.read_text(encoding="utf-8"))
        assert config["seed"] == int(config["seed"])
        assert (config["width"], config["height"]) == (33, 33)
        assert config["description"]
        assert config["terrain"]["type"] in TERRAIN_DEFAULTS


@pytest.mark.parametrize("path", templates(), ids=lambda path: path.stem)
def test_template_generation_is_deterministic_and_in_range(path, tmp_path):
    config = json.loads(path.read_text(encoding="utf-8"))
    first = generate_heightmap(config["width"], config["height"], config["seed"], config["terrain"]["type"], config["terrain"].get("params"))
    second = generate_heightmap(config["width"], config["height"], config["seed"], config["terrain"]["type"], config["terrain"].get("params"))
    assert first == second
    assert len(first) == config["height"] and all(len(row) == config["width"] for row in first)
    assert all(0 <= sample <= 65535 for row in first for sample in row)
    output = tmp_path / path.stem
    report = build_world(config, output)
    assert report["passed"] is True
    generated, _ = read_heightmap(output / "heightmap.png")
    assert generated == first

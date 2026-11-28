import hashlib
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from world_build import build_world
from test_integration_world import world_config


def test_same_seed_is_byte_identical_and_different_seed_changes_heightmap(tmp_path):
    first, second, different = (tmp_path / name for name in ("first", "second", "different"))
    build_world(world_config(17), first)
    build_world(world_config(17), second)
    build_world(world_config(18), different)
    for name in ("heightmap.png", "objects.json", "report.json"):
        assert (first / name).read_bytes() == (second / name).read_bytes()
    assert hashlib.sha256((first / "heightmap.png").read_bytes()).digest() != hashlib.sha256((different / "heightmap.png").read_bytes()).digest()
    assert "timestamp" not in json.loads((first / "report.json").read_text())

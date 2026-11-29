import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from agent_api import buildable_regions
from world_model import Frame, WorldRecord


def _world(samples):
    world = WorldRecord(Frame((0, 0), 100), [])
    world._samples = samples
    from surface_query import HeightmapGround
    world._ground = HeightmapGround(samples, {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, world.frame)
    return world


def test_buildable_regions_returns_connected_plateaus():
    samples = [[32768] * 5 for _ in range(5)]
    for row in samples:
        row[2] = 40000
    regions = buildable_regions(_world(samples), 10000, 1, 100)
    assert [item["area_cm2"] for item in regions] == [50000, 50000, 50000]
    assert all(item["cell_count"] > 1 for item in regions)


def test_buildable_regions_filters_single_cell_and_is_json_safe():
    world = _world([[32768]])
    assert buildable_regions(world, 10001, 1, 1) == []
    json.dumps(buildable_regions(world, 0, 1, 0), allow_nan=False)

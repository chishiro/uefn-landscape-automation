import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from world_build import build_world
import agent_api
from test_uefn_export import _config

def test_queries_are_structured(tmp_path):
    build=tmp_path/"build"; build_world(_config(),build); world=agent_api.load_world(build)
    for result in (agent_api.get_height(world,-1600,-1600), agent_api.get_slope(world,-1600,-1600), agent_api.get_normal(world,-1600,-1600), agent_api.get_bounds(world), agent_api.get_region_summary(world,[-1600,-1600,1600,1600]), agent_api.get_objects_in_bounds(world,[-1600,-1600,1600,1600],1), agent_api.find_flat_regions(world,1,90), agent_api.find_nearest_object(world,0,0)):
        assert result["schema_version"] == 1; json.dumps(result)
    assert "error" in agent_api.get_height(world,999999,999999)

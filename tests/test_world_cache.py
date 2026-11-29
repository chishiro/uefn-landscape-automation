import json
import sys

sys.path.insert(0, "src")

import agent_api
from heightmap_png import write_heightmap
from landscape_tool import main
from world_model import Frame, ObjectRecord, WorldRecord


def _build(path, marker=0):
    path.mkdir()
    write_heightmap(path / "heightmap.png", [[32768 + marker] * 3] * 3)
    world = WorldRecord(Frame((0, 0)), [ObjectRecord("object", "ground", (0, 0, 0), (0, 0, 0), (1, 1, 1))])
    (path / "objects.json").write_text(json.dumps(world.to_dict()), encoding="utf-8")


def test_cache_reuses_and_invalidates_on_objects_change(tmp_path):
    build = tmp_path / "build"
    _build(build)
    agent_api.clear_world_cache()
    first = agent_api.load_world_cached(build)
    assert agent_api.load_world_cached(build) is first
    (build / "objects.json").write_text(json.dumps({**first.to_dict(), "objects": []}), encoding="utf-8")
    second = agent_api.load_world_cached(build)
    assert second is not first and second.objects == []


def test_cache_evicts_least_recently_used_at_four_entries(tmp_path):
    agent_api.clear_world_cache()
    builds = []
    for index in range(5):
        build = tmp_path / f"build-{index}"
        _build(build, index)
        builds.append(build)
    loaded = [agent_api.load_world_cached(build) for build in builds[:4]]
    first = agent_api.load_world_cached(builds[0])
    second = loaded[1]
    agent_api.load_world_cached(builds[4])
    assert agent_api.load_world_cached(builds[0]) is first
    assert agent_api.load_world_cached(builds[1]) is not second


def test_batch_output_is_same_with_and_without_cache(tmp_path, capsys):
    build = tmp_path / "build"
    _build(build)
    batch = tmp_path / "batch.json"
    batch.write_text(json.dumps([{"op": "get_height", "x_cm": 0, "y_cm": 0},
                                 {"op": "find_nearest_object", "x_cm": 0, "y_cm": 0}]), encoding="utf-8")
    args = ["query", "--build-dir", str(build), "--batch-file", str(batch)]
    assert main(args) == 0
    uncached = capsys.readouterr().out
    assert main(args + ["--cached"]) == 0
    assert capsys.readouterr().out == uncached

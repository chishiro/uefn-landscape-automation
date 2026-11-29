import json
import platform
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from agent_api import clear_world_cache, load_world, load_world_cached, get_height
from heightmap_png import write_heightmap
from world_model import Frame, ObjectRecord, WorldRecord


def main():
    with tempfile.TemporaryDirectory() as directory:
        build = Path(directory)
        write_heightmap(build / "heightmap.png", [[32768] * 65 for _ in range(65)])
        objects = [ObjectRecord(f"object-{i}", "ground", (i % 65 * 100, i // 65 * 100, 0), (0, 0, 0), (1, 1, 1)) for i in range(2000)]
        (build / "objects.json").write_text(json.dumps(WorldRecord(Frame((0, 0)), objects).to_dict()), encoding="utf-8")

        def uncached():
            for _ in range(500):
                get_height(load_world(build), 3200, 3200)

        def cached():
            clear_world_cache()
            for _ in range(500):
                get_height(load_world_cached(build), 3200, 3200)

        timings = []
        for function in (uncached, cached):
            runs = []
            for _ in range(3):
                start = time.perf_counter(); function(); runs.append(time.perf_counter() - start)
            timings.append(min(runs))
        print(f"machine: {platform.platform()}")
        print(f"load_world each time: {timings[0]}")
        print(f"load_world_cached each time: {timings[1]}")


if __name__ == "__main__":
    main()

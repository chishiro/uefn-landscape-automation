import json, math, platform, random, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from spatial_grid import ObjectGrid
from world_model import ObjectRecord

def records(n):
    rng = random.Random(n)
    return [ObjectRecord(f"o{i}", "ground", (rng.uniform(-2048, 2048), rng.uniform(-2048, 2048), 0), (0, 0, 0), (1, 1, 1), footprint_half_extent_cm=(20, 20)) for i in range(n)]

def main():
    rng = random.Random(20)
    for n in (500, 2000, 5000):
        rs = records(n); grid = ObjectGrid(rs)
        bounds = [(rng.uniform(-2048, 2048), rng.uniform(-2048, 2048)) for _ in range(200)]
        points = [(rng.uniform(-2048, 2048), rng.uniform(-2048, 2048)) for _ in range(200)]
        def linear():
            for x, y in bounds:
                [o for o in rs if o.bounds_xy()[0] <= x + 300 and o.bounds_xy()[2] >= x and o.bounds_xy()[1] <= y + 300 and o.bounds_xy()[3] >= y]
            for x, y in points:
                min(rs, key=lambda o: math.hypot(o.position_cm[0]-x, o.position_cm[1]-y))
        def indexed():
            for x, y in bounds: grid.query_bounds(x, y, x + 300, y + 300)
            for x, y in points: grid.nearest(x, y)
        timings = []
        for fn in (linear, indexed):
            runs = []
            for _ in range(3):
                start = time.perf_counter(); fn(); runs.append(time.perf_counter() - start)
            timings.append(min(runs))
        print(json.dumps({"objects": n, "linear_seconds": timings[0], "grid_seconds": timings[1]}))
if __name__ == "__main__": main()

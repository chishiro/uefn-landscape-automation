import platform
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from batch_terrain import repair_after_terrain
from constraints import TOLERANCES_BY_KIND
from spatial_grid import candidate_objects
from surface_query import HeightmapGround
from world_model import Frame, ObjectRecord

AREA_CM = 4096
CHANGED_BOUNDS = (1898, 1898, 2198, 2198)
QUERY_LOOPS = 200


def make_records(count, include_moving=False):
    rng = random.Random(23)
    records = [ObjectRecord(f"object_{i}", "tree", (rng.uniform(0, AREA_CM), rng.uniform(0, AREA_CM), 0),
                            (0, 0, 0), (1, 1, 1), footprint_half_extent_cm=(0, 0), fixed=True, height_cm=50)
               for i in range(count)]
    if include_moving:
        records[0] = ObjectRecord("object_0", "building", (2048, 2048, -30),
                                  (0, 0, 0), (1, 1, 1), footprint_half_extent_cm=(25, 25), height_cm=100)
    return records


def linear_candidates(records, changed_bounds):
    min_x, min_y, max_x, max_y = changed_bounds
    selected = [record for record in records
                if record.bounds_xy()[0] <= max_x and record.bounds_xy()[2] >= min_x
                and record.bounds_xy()[1] <= max_y and record.bounds_xy()[3] >= min_y]
    candidate_ids = {record.id for record in selected}
    candidate_ids.update(record.id for record in records
                         if any(dependency in candidate_ids for dependency in record.depends_on))
    return [record for record in records if record.id in candidate_ids]


def timed(function):
    values = []
    for _ in range(3):
        start = time.perf_counter()
        result = function()
        values.append(time.perf_counter() - start)
    return min(values), result


def repair_world(records):
    ground = HeightmapGround([[32768] * 65 for _ in range(65)],
                             {"scale_xyz_cm": [64, 64, 100], "location_z_cm": 0}, Frame((0, 0), 64))
    tolerances = {record.id: TOLERANCES_BY_KIND.get(record.kind) for record in records}
    return repair_after_terrain(records, ground, tolerances, 0, (), {}, max_rounds=0,
                                edited_bounds=CHANGED_BOUNDS)


print("command: python scripts/benchmark_dependency.py")
print(f"python: {sys.version.split()[0]}")
print(f"machine: {platform.platform()} ({platform.processor() or 'processor unavailable'})")
print(f"area_cm: {AREA_CM}x{AREA_CM}; changed_region_cm: 300x300; query_loops: {QUERY_LOOPS}; timing: best of three")
for count in (500, 2000, 5000):
    records = make_records(count)
    linear_seconds, linear_result = timed(lambda: [linear_candidates(records, CHANGED_BOUNDS) for _ in range(QUERY_LOOPS)])
    grid_seconds, grid_result = timed(lambda: [candidate_objects(records, CHANGED_BOUNDS, 0) for _ in range(QUERY_LOOPS)])
    linear_set = {record.id for record in linear_result[-1]}
    grid_set = {record.id for record in grid_result[-1]}
    assert linear_set == grid_set, f"candidate mismatch for {count}: {linear_set ^ grid_set}"
    print(f"{count} objects: linear_candidates={len(linear_set)}, grid_candidates={len(grid_set)}, "
          f"linear_best_seconds={linear_seconds:.9f}, grid_best_seconds={grid_seconds:.9f}, candidate_sets_equal=True")
for count in (500, 5000):
    check = repair_world(make_records(count, include_moving=True))
    if not check[1]:
        print(f"{count} objects repair: no repaired objects; timing omitted")
        continue
    seconds, result = timed(lambda: repair_world(make_records(count, include_moving=True)))
    print(f"{count} objects repair: repaired_objects={len(result[1])}, repair_best_seconds={seconds:.9f}")

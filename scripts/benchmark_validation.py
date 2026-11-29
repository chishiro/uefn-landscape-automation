"""Baseline benchmark for validation scaling."""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from constraints import validate_world
from surface_query import HeightmapGround
from world_model import Frame, ObjectRecord


def records(count: int) -> list[ObjectRecord]:
    side = 4096.0
    columns = max(1, math.ceil(count ** 0.5))
    spacing = side / max(1, columns - 1)
    return [ObjectRecord(
        id=f"object-{index}", kind="rock",
        position_cm=((index % columns) * spacing,
                     (index // columns) * spacing, 0),
        rotation_deg=(0, 0, 0), scale=(1, 1, 1), height_cm=0,
    ) for index in range(count)]


def run(count: int) -> tuple[float, int]:
    ground = HeightmapGround([[32768, 32768], [32768, 32768]],
                             {"scale_xyz_cm": [4096, 4096, 100], "location_z_cm": 0},
                             Frame((0, 0), 4096))
    objects = records(count)
    timings = []
    result = None
    for _ in range(3):
        start = time.perf_counter()
        result = validate_world(objects, ground, 0, ())
        timings.append(time.perf_counter() - start)
    return min(timings), sum(result["counts"].values())


def main() -> None:
    for count in (500, 2000, 5000):
        seconds, violations = run(count)
        print(json.dumps({"objects": count, "seconds": seconds,
                          "total_violations": violations}, separators=(",", ":")))


if __name__ == "__main__":
    main()

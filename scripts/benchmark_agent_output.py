"""Benchmark agent-facing CLI output on a small synthetic world."""
from __future__ import annotations

import contextlib
import io
import json
import platform
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from heightmap_png import write_heightmap  # noqa: E402
from landscape_tool import main  # noqa: E402


def _build(root: Path) -> tuple[Path, Path]:
    build = root / "build"
    build.mkdir()
    write_heightmap(build / "heightmap.png", [[32768] * 65 for _ in range(65)])
    objects = []
    for index in range(200):
        objects.append({
            "id": f"object-{index}", "kind": "ground",
            "position_cm": [100 + (index % 20) * 300, 100 + (index // 20) * 300, 0],
            "rotation_deg": [0, 0, 0], "scale": [1, 1, 1],
            "pivot_offset_cm": [0, 0, 0], "footprint_half_extent_cm": [50, 50],
            "fixed": False, "depends_on": [], "protected": False, "height_cm": 0,
        })
    edited = root / "edited.json"
    edited.write_text(json.dumps({"version": 1, "frame": {"origin_xy_cm": [0, 0], "unit_cm": 100},
                                  "objects": objects}), encoding="utf-8")
    (build / "objects.json").write_text(edited.read_text(encoding="utf-8"), encoding="utf-8")
    return build, edited


def _run(argv: list[str]) -> tuple[int, str, float]:
    output = io.StringIO()
    started = time.perf_counter()
    with contextlib.redirect_stdout(output):
        status = main(argv)
    return status, output.getvalue(), time.perf_counter() - started


def _case(name: str, argv: list[str], repeats: int = 3) -> dict[str, object]:
    runs = [_run(argv) for _ in range(repeats)]
    status, text, _ = min(runs, key=lambda item: item[2])
    if status != 0:
        raise RuntimeError(f"benchmark case failed: {name}: {text}")
    return {"case": name, "bytes": len(text.encode("utf-8")),
            "approx_tokens": len(text) / 4,
            "seconds_best_of_3": min(item[2] for item in runs)}


def main_benchmark() -> list[dict[str, object]]:
    with tempfile.TemporaryDirectory(prefix="phase20-agent-output-") as temporary:
        build, edited = _build(Path(temporary))
        common = ["--build-dir", str(build)]
        cases = []
        for suffix, compact in (("default", []), ("compact", ["--compact"])):
            cases.append(_case(f"query get_height ({suffix})",
                               ["query", *common, "--op", "get_height", "--x-cm", "0", "--y-cm", "0", *compact]))
            cases.append(_case(f"query get_objects_in_bounds limit 50 ({suffix})",
                               ["query", *common, "--op", "get_objects_in_bounds", "--bounds", "0,0,6400,6400", "--limit", "50", *compact]))
            cases.append(_case(f"query get_region_summary ({suffix})",
                               ["query", *common, "--op", "get_region_summary", "--bounds", "0,0,6400,6400", *compact]))
        cases.append(_case("validate-world-edit", ["validate-world-edit", "--edited", str(edited), *common]))
        return cases


if __name__ == "__main__":
    for result in main_benchmark():
        print(json.dumps(result, separators=(",", ":")))

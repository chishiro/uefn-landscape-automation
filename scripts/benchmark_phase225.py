"""Measure Phase 22-5 feature regeneration and batch-edit costs."""
from __future__ import annotations

import contextlib
import io
import json
import math
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import batch_edit  # noqa: E402
from feature_regen import regenerate_full, regenerate_local  # noqa: E402
from features import Feature, FeatureSet  # noqa: E402
from heightmap_png import write_heightmap  # noqa: E402
from world_model import Frame  # noqa: E402


def _feature(fid, center, radius=900, amount=180):
    kind = "lake" if fid == "lake" else "ridge" if fid == "ridge" else "mountain"
    return Feature(fid, kind, center, radius, amount, seed=7, extra={})


def _build(root: Path, size: int = 513) -> Path:
    build = root / "build"
    build.mkdir(parents=True)
    write_heightmap(build / "heightmap.png", [[32768] * size for _ in range(size)])
    write_heightmap(build / "base_terrain.png", [[32768] * size for _ in range(size)])
    objects = [{
        "id": f"object-{index}", "kind": "building",
        "position_cm": [-25000 + (index % 20) * 2500, -25000 + (index // 20) * 2500, 0],
        "rotation_deg": [0, 0, 0], "scale": [1, 1, 1], "pivot_offset_cm": [0, 0, 0],
        "footprint_half_extent_cm": [50, 50], "fixed": False, "depends_on": [],
        "protected": False, "height_cm": 0,
    } for index in range(200)]
    (build / "objects.json").write_text(json.dumps({
        "version": 1, "frame": {"origin_xy_cm": [-25600, -25600], "unit_cm": 100},
        "objects": objects}, indent=2) + "\n", encoding="utf-8")
    config = {"transform": {"origin_xy_cm": [-25600, -25600], "unit_cm": 100,
                             "scale_xyz_cm": [100, 100, 100], "location_z_cm": 0},
              "sea_level_sample": 32768, "protected_regions": []}
    (build / "sidecar.json").write_text(json.dumps({"config": config}, indent=2) + "\n", encoding="utf-8")
    (build / "revision.json").write_text('{"revision": 0}\n', encoding="utf-8")
    return build


def _features():
    return FeatureSet([_feature("peak", (0, 0)), _feature("ridge", (-7000, 6000), 1200, 100),
                       _feature("lake", (9000, -7000), 1000, 80)])


def _best(fn, repeats=3):
    return min(fn() for _ in range(repeats))


def _cli_case(build: Path, operations: list[dict]) -> tuple[int, int]:
    request = build.parent / f"request-{time.time_ns()}.json"
    request.write_text(json.dumps({"schema_version": 1, "operations": operations}), encoding="utf-8")
    result = subprocess.run([sys.executable, str(ROOT / "src/landscape_tool.py"), "batch-edit",
                             "--build-dir", str(build), "--request", str(request)],
                            capture_output=True, text=False, check=False)
    request.unlink()
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", "replace"))
    return 1, len(result.stdout)


def main() -> None:
    measurements = []
    with tempfile.TemporaryDirectory(prefix="phase225-") as temporary:
        temp = Path(temporary)
        base = [[32768] * 513 for _ in range(513)]
        frame = Frame((-25600, -25600), 100)
        before, after = _features(), _features().move("peak", (900, 700))
        measurements.append({"measurement": "full_regeneration_seconds_best_of_3",
                             "value": _best(lambda: _timed(lambda: regenerate_full(base, after, frame=frame, unit_cm=100)))})
        previous = regenerate_full(base, before, frame=frame, unit_cm=100)
        measurements.append({"measurement": "local_regeneration_seconds_best_of_3",
                             "value": _best(lambda: _timed(lambda: regenerate_local(base, before, after, frame=frame, unit_cm=100, previous=previous)))})
        min_x, min_y, max_x, max_y = -1000, -1000, 1900, 1700
        row_min = max(0, math.floor(frame.world_to_local(0, min_y)[1])); row_max = min(512, math.ceil(frame.world_to_local(0, max_y)[1]))
        col_min = max(0, math.floor(frame.world_to_local(min_x, 0)[0])); col_max = min(512, math.ceil(frame.world_to_local(max_x, 0)[0]))
        measurements.append({"measurement": "local_recomputed_cells", "value": (row_max - row_min + 1) * (col_max - col_min + 1)})
        measurements.append({"measurement": "total_cells", "value": 513 * 513})

        original = batch_edit.validate_world
        calls = 0
        def counted(*args, **kwargs):
            nonlocal calls
            calls += 1
            return original(*args, **kwargs)
        batch_edit.validate_world = counted
        try:
            build = _build(temp)
            (build / "features.json").write_text(json.dumps({"schema_version": 1, "features": []}), encoding="utf-8")
            ops = [{"op": "feature_add", "feature": f.to_dict() if False else {
                "id": f.id, "kind": f.kind, "center_cm": list(f.center_cm), "radius_cm": f.radius_cm,
                "amount_samples": f.amount_samples, "seed": f.seed, "extra": f.extra}} for f in _features()]
            batch_result = batch_edit.execute_batch(build, {"schema_version": 1, "operations": ops}, dry_run=True)
        finally:
            batch_edit.validate_world = original
        measurements.append({"measurement": "validate_world_calls_one_feature_add_batch", "value": calls})

        one = _build(temp / "one")
        three = _build(temp / "three")
        feature_ops = [{"op": "feature_add", "feature": {"id": f.id, "kind": f.kind, "center_cm": list(f.center_cm),
                       "radius_cm": f.radius_cm, "amount_samples": f.amount_samples, "seed": f.seed, "extra": f.extra}} for f in _features()]
        invocations, stdout = _cli_case(one, feature_ops)
        measurements += [{"measurement": "one_batch_cli_invocations", "value": invocations}, {"measurement": "one_batch_stdout_bytes", "value": stdout}]
        total_invocations, total_stdout = 0, 0
        for operation in feature_ops:
            inv, out = _cli_case(three, [operation]); total_invocations += inv; total_stdout += out
        measurements += [{"measurement": "three_separate_cli_invocations", "value": total_invocations}, {"measurement": "three_separate_stdout_bytes", "value": total_stdout}]

        small = [[32768] * 129 for _ in range(129)]
        small_before, small_after = FeatureSet([_feature("peak", (0, 0), 600)]), FeatureSet([_feature("peak", (900, 700), 600)])
        tracemalloc.start()
        regenerate_local(small, small_before, small_after, frame=Frame((-6400, -6400), 100), unit_cm=100)
        _, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
        measurements.append({"measurement": "peak_memory_bytes_tracemalloc_129x129", "value": peak})
        measurements.append({"measurement": "batch_result_json_bytes", "value": len(json.dumps(batch_result, separators=(",", ":")).encode("utf-8"))})

    for item in measurements:
        print(json.dumps(item, separators=(",", ":")))
    lines = ["# Phase 22-5 regeneration benchmark", "", f"command: python scripts/benchmark_phase225.py", f"machine: {platform.platform()}", "", "| Measurement | Value |", "| --- | ---: |"]
    lines += [f"| {item['measurement']} | {item['value']} |" for item in measurements]
    lines += ["", "## Limits", "", "- Sizes measured: 513 × 513 for regeneration and 129 × 129 for tracemalloc.", "- tracemalloc was used only at 129 × 129 because it is slow.", "- Measurements are from one machine.", "- Best-of-three applies to the regeneration timings where stated.", "- UEFN is not involved.", ""]
    (ROOT / "docs/benchmarks/phase225_regeneration.md").write_text("\n".join(lines), encoding="utf-8")


def _timed(fn):
    started = time.perf_counter(); fn(); return time.perf_counter() - started


if __name__ == "__main__":
    main()

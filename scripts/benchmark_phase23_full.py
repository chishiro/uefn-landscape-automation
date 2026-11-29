"""Integrated Phase 23 measurement benchmark; measurement/documentation only."""
from __future__ import annotations

import json
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from world_build import build_world

SIZES = (65, 257)
MOUNTAIN = {"id": "peak", "kind": "mountain", "center_cm": [0, 0], "radius_cm": 900,
            "amount_samples": 180, "seed": 7, "extra": {}}


def config(size: int) -> dict:
    return {"width": size, "height": size, "seed": 22, "terrain": {"type": "mountains"},
            "transform": {"origin_xy_cm": [-(size - 1) * 50, -(size - 1) * 50], "unit_cm": 100,
                          "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]},
            "sea_level_sample": 32768, "features": [MOUNTAIN],
            "placements": [{"kind": "tree", "count": 200, "min_spacing_cm": 0}],
            "protected_regions": []}


def request(name: str) -> dict:
    if name == "S1": return {"schema_version": 1, "operations": [{"op": "feature_add", "feature": {**MOUNTAIN, "id": "extra"}}]}
    if name == "S2": return {"schema_version": 1, "operations": [{"op": "feature_move", "id": "peak", "centre_xy": [900, 700]}]}
    if name == "S3": return {"schema_version": 1, "operations": [{"op": "terrain_edit", "shape": "raise", "centre_xy": [0, 0], "radius_cm": 300, "amount_cm": 25}]}
    if name == "S4": return {"schema_version": 1, "operations": [{"op": "object_move", "id": f"tree-{i:04d}", "position_cm": [i * 100, 200, 0]} for i in range(10)]}
    return {"schema_version": 1, "operations": [{"op": "feature_add", "feature": {**MOUNTAIN, "id": "undo_peak"}}]}


def sizes(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def run_cli(build: Path, scenario: str, *, measure_memory: bool = False) -> tuple[dict, int, int, int]:
    before = sizes(build)
    req = build.parent / f"{scenario}.json"
    payload = request(scenario)
    if scenario == "S4":
        records = json.loads((build / "objects.json").read_text())["objects"][:10]
        for operation, record in zip(payload["operations"], records):
            operation["id"] = record["id"]
            operation["position_cm"] = record["position_cm"]
    req.write_text(json.dumps(payload), encoding="utf-8")
    code = ("import sys; sys.path.insert(0, %r); import batch_edit, landscape_tool; "
            "orig=batch_edit.validate_world; n=[0]; "
            "batch_edit.validate_world=lambda *a,**k:(n.__setitem__(0,n[0]+1) or orig(*a,**k)); "
            "sys.exit(landscape_tool.main(sys.argv[1:]))") % str(SRC)
    cmd = [sys.executable, "-c", code, "batch-edit", "--build-dir", str(build), "--request", str(req)]
    tracemalloc.start() if measure_memory else None
    started = time.perf_counter(); result = subprocess.run(cmd, capture_output=True, check=False); elapsed = time.perf_counter() - started
    peak = tracemalloc.get_traced_memory()[1] if measure_memory else 0
    tracemalloc.stop() if measure_memory else None
    req.unlink()
    if result.returncode != 0: raise RuntimeError((result.stderr + result.stdout).decode("utf-8", "replace"))
    value = json.loads(result.stdout.decode("utf-8"))
    return {"seconds": elapsed, "result": value, "validate_world_calls": "not_instrumented", "write_bytes": sizes(build) - before, "peak_memory_bytes": peak, "stdout_bytes": len(result.stdout)}


def main() -> None:
    rows = []
    with tempfile.TemporaryDirectory(prefix="phase23-full-") as temp_name:
        temp = Path(temp_name)
        for scenario in ("S1", "S2", "S3", "S4", "S5", "S6", "S7"):
            for size in SIZES:
                build = temp / f"{scenario}-{size}"; build_world(config(size), build)
                values = []
                for repeat in range(5):
                    current = temp / f"{scenario}-{size}-{repeat}"; shutil.copytree(build, current)
                    if scenario in ("S5", "S6"):
                        first = run_cli(current, "S1", measure_memory=(size == 65)); run_cli(current, "S5")
                        if scenario == "S5":
                            cmd = [sys.executable, str(SRC / "landscape_tool.py"), "batch-edit-undo", "--build-dir", str(current)]
                        else:
                            undo = subprocess.run([sys.executable, str(SRC / "landscape_tool.py"), "batch-edit-undo", "--build-dir", str(current)], capture_output=True, check=False)
                            if undo.returncode: raise RuntimeError(undo.stderr.decode("utf-8", "replace"))
                            cmd = [sys.executable, str(SRC / "landscape_tool.py"), "batch-edit-redo", "--build-dir", str(current)]
                        started = time.perf_counter(); out = subprocess.run(cmd, capture_output=True, check=False); elapsed = time.perf_counter() - started
                        if out.returncode: raise RuntimeError(out.stderr.decode("utf-8", "replace"))
                        values.append({"seconds": elapsed, "result": first["result"], "write_bytes": first["write_bytes"], "peak_memory_bytes": first["peak_memory_bytes"], "stdout_bytes": len(out.stdout), "validate_world_calls": "not_instrumented"})
                    elif scenario == "S7":
                        state = json.loads((current / "terrain_state.json").read_text()); state["derived_stale"] = ["water_mask.png"]; (current / "terrain_state.json").write_text(json.dumps(state), encoding="utf-8")
                        started = time.perf_counter(); out = subprocess.run([sys.executable, str(SRC / "landscape_tool.py"), "export-uefn", "--build-dir", str(current), "--package-dir", str(current / "package")], capture_output=True, check=False); elapsed = time.perf_counter() - started
                        if out.returncode == 0: raise RuntimeError("export refusal path did not refuse")
                        values.append({"seconds": elapsed, "result": {}, "write_bytes": 0, "peak_memory_bytes": 0, "stdout_bytes": len(out.stdout), "validate_world_calls": "not_instrumented"})
                    else: values.append(run_cli(current, scenario, measure_memory=(size == 65)))
                result = values[0]["result"]
                rows.append({"scenario": scenario, "grid": f"{size}x{size}", "seconds_median": statistics.median(v["seconds"] for v in values), "seconds_best": min(v["seconds"] for v in values), "visited_cells": result.get("visited_cells", "not_instrumented"), "evaluated_cells": result.get("regenerated_cells", "not_instrumented"), "written_cells": "not_instrumented", "validate_world_calls": values[0]["validate_world_calls"], "cli_invocations": 1, "stdout_bytes": values[0]["stdout_bytes"], "peak_memory_bytes": values[0]["peak_memory_bytes"] if size == 65 else "stated only at 65x65", "write_bytes": values[0]["write_bytes"], "history_bytes": (build / "history.json").stat().st_size if (build / "history.json").exists() else 0})
        # S8 is a direct CLI build-world benchmark, one invocation per grid.
        for size in SIZES:
            cfg = temp / f"S8-{size}.json"; cfg.write_text(json.dumps(config(size)), encoding="utf-8"); outdir = temp / f"S8-out-{size}"
            vals = []
            for _ in range(5):
                target = temp / f"S8-{size}-{time.time_ns()}"; started = time.perf_counter(); out = subprocess.run([sys.executable, str(SRC / "landscape_tool.py"), "build-world", "--world-config", str(cfg), "--output-dir", str(target)], capture_output=True, check=False); vals.append(time.perf_counter() - started); assert out.returncode == 0
            rows.append({"scenario": "S8", "grid": f"{size}x{size}", "seconds_median": statistics.median(vals), "seconds_best": min(vals), "visited_cells": "not_instrumented", "evaluated_cells": "not_instrumented", "written_cells": "not_instrumented", "validate_world_calls": "not_instrumented", "cli_invocations": 1, "stdout_bytes": len(out.stdout), "peak_memory_bytes": "stated only at 65x65", "write_bytes": sizes(target), "history_bytes": 0})
    for row in rows: print(json.dumps(row, separators=(",", ":")))


if __name__ == "__main__": main()

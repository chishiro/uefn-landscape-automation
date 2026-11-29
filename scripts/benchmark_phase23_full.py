"""Integrated Phase 23 measurement benchmark; measurement/documentation only."""
from __future__ import annotations

import json
import argparse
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
import batch_edit
import constraints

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


def run_in_process(build: Path, scenario: str) -> dict:
    payload = request("S1" if scenario in ("S5", "S6") else scenario)
    if scenario == "S4":
        records = json.loads((build / "objects.json").read_text())["objects"][:10]
        for operation, record in zip(payload["operations"], records):
            operation["id"] = record["id"]
            operation["position_cm"] = record["position_cm"]
    req = build.parent / f"in-process-{scenario}.json"
    req.write_text(json.dumps(payload), encoding="utf-8")
    original = batch_edit.validate_world
    calls = [0]
    batch_edit.validate_world = lambda *a, **k: (calls.__setitem__(0, calls[0] + 1) or original(*a, **k))
    try:
        result = batch_edit.execute_batch(build, payload)
    finally:
        batch_edit.validate_world = original
        req.unlink()
    return {"result": result, "validate_world_calls": calls[0]}


def measure_history(python_path: Path, root: Path) -> int:
    code = r'''import json,sys,tempfile
from pathlib import Path
from world_build import build_world
cfg={"width":65,"height":65,"seed":22,"terrain":{"type":"mountains"},"transform":{"origin_xy_cm":[-3200,-3200],"unit_cm":100,"location_z_cm":0,"scale_xyz_cm":[100,100,100]},"sea_level_sample":32768,"features":[{"id":"peak","kind":"mountain","center_cm":[0,0],"radius_cm":900,"amount_samples":180,"seed":7,"extra":{}}],"placements":[{"kind":"tree","count":200,"min_spacing_cm":0}],"protected_regions":[]}
root=Path(sys.argv[1]); build_world(cfg,root)
for i in range(10):
 p=root.parent/f"request-{i}.json"; operation={"op":"terrain_edit","shape":"raise","centre_xy":[0,0],"radius_cm":100,"amount_cm":1}; p.write_text(json.dumps({"schema_version":1,"operations":[operation]})); result=__import__("subprocess").run([sys.executable,str(Path(sys.argv[2])/"landscape_tool.py"),"batch-edit","--build-dir",str(root),"--request",str(p)],capture_output=True); p.unlink(); assert result.returncode == 0, result.stderr
print((root/"history.json").stat().st_size)
'''
    out = subprocess.run([sys.executable, "-c", code, str(root), str(python_path)], env={**__import__("os").environ, "PYTHONPATH": str(python_path)}, capture_output=True, text=True, check=False)
    if out.returncode: raise RuntimeError(out.stderr or out.stdout)
    return int(out.stdout.strip())


RESULTS_FILE = Path(tempfile.gettempdir()) / "phase23_full_results.jsonl"


def measure_scenario(scenario: str, size: int) -> dict:
    rows = []
    with tempfile.TemporaryDirectory(prefix="phase23-full-") as temp_name:
        temp = Path(temp_name)
        if scenario != "S8":
            build = temp / f"{scenario}-{size}"; build_world(config(size), build)
            values = []
            for repeat in range(5):
                current = temp / f"{scenario}-{size}-{repeat}"; shutil.copytree(build, current)
                probe = None
                if scenario in ("S1", "S2", "S3", "S4", "S5", "S6"):
                    probe_dir = temp / f"{scenario}-{size}-{repeat}-probe"
                    shutil.copytree(current, probe_dir)
                    probe = run_in_process(probe_dir, scenario)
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
                        values.append({"seconds": elapsed, "result": first["result"], "write_bytes": first["write_bytes"], "peak_memory_bytes": first["peak_memory_bytes"], "stdout_bytes": len(out.stdout), "validate_world_calls": probe["validate_world_calls"], "probe_result": probe["result"], "written_cells": probe["result"].get("written_cells", "not_instrumented")})
                elif scenario == "S7":
                        state = json.loads((current / "terrain_state.json").read_text()); state["derived_stale"] = ["water_mask.png"]; (current / "terrain_state.json").write_text(json.dumps(state), encoding="utf-8")
                        started = time.perf_counter(); out = subprocess.run([sys.executable, str(SRC / "landscape_tool.py"), "export-uefn", "--build-dir", str(current), "--package-dir", str(current / "package")], capture_output=True, check=False); elapsed = time.perf_counter() - started
                        if out.returncode == 0: raise RuntimeError("export refusal path did not refuse")
                        values.append({"seconds": elapsed, "result": {}, "write_bytes": 0, "peak_memory_bytes": 0, "stdout_bytes": len(out.stdout), "validate_world_calls": 0, "written_cells": "not_applicable"})
                else:
                        cli = run_cli(current, scenario, measure_memory=(size == 65))
                        values.append({**cli, **probe, "probe_result": probe["result"], "written_cells": probe["result"].get("written_cells", "not_instrumented")})
            result = values[0]["result"]
            probe_result = values[0].get("probe_result", {})
            rows.append({"scenario": scenario, "grid": f"{size}x{size}", "seconds_median": statistics.median(v["seconds"] for v in values), "seconds_best": min(v["seconds"] for v in values), "visited_cells": "not_applicable" if scenario == "S7" else probe_result.get("visited_cells", "not_instrumented"), "evaluated_cells": "not_applicable" if scenario == "S7" else probe_result.get("regenerated_cells", "not_instrumented"), "written_cells": values[0].get("written_cells", "not_instrumented"), "validate_world_calls": values[0]["validate_world_calls"], "cli_invocations": 1, "stdout_bytes": values[0]["stdout_bytes"], "peak_memory_bytes": values[0]["peak_memory_bytes"] if size == 65 else "stated only at 65x65", "write_bytes": values[0]["write_bytes"], "history_bytes": (build / "history.json").stat().st_size if (build / "history.json").exists() else 0})
        else:
            cfg = temp / f"S8-{size}.json"; cfg.write_text(json.dumps(config(size)), encoding="utf-8"); outdir = temp / f"S8-out-{size}"
            vals = []; world_build_module = __import__("world_build"); original_validate = world_build_module.validate_world
            original_generate = world_build_module.generate_heightmap; original_write = world_build_module.write_heightmap
            calls = [0]; evaluated = [0]; visited = [0]; written = [0]; written_base_terrain = [0]
            world_build_module.validate_world = lambda *a, **k: (calls.__setitem__(0, calls[0] + 1) or original_validate(*a, **k))

            def probe_generate(*args, **kwargs):
                result = original_generate(*args, **kwargs)
                cells = sum(len(row) for row in result)
                evaluated[0] += cells; visited[0] += cells
                return result

            def probe_write(path, samples):
                count = sum(len(row) for row in samples)
                if Path(path).name == "base_terrain.png":
                    written_base_terrain[0] += count
                elif Path(path).name == "heightmap.png":
                    written[0] += count
                return original_write(path, samples)

            world_build_module.generate_heightmap = probe_generate
            world_build_module.write_heightmap = probe_write
            try:
                for _ in range(5):
                    calls[0] = 0; evaluated[0] = 0; visited[0] = 0; written[0] = 0; written_base_terrain[0] = 0
                    probe_dir = temp / f"S8-probe-{size}-{time.time_ns()}"
                    build_world(config(size), probe_dir)
                    last_calls = calls[0]; last_evaluated = evaluated[0]; last_visited = visited[0]
                    last_written = written[0]; last_written_base_terrain = written_base_terrain[0]
                    target = temp / f"S8-{size}-{time.time_ns()}"; started = time.perf_counter(); out = subprocess.run([sys.executable, str(SRC / "landscape_tool.py"), "build-world", "--world-config", str(cfg), "--output-dir", str(target)], capture_output=True, check=False); vals.append(time.perf_counter() - started); assert out.returncode == 0
            finally:
                world_build_module.validate_world = original_validate
                world_build_module.generate_heightmap = original_generate
                world_build_module.write_heightmap = original_write
            rows.append({"scenario": "S8", "grid": f"{size}x{size}", "seconds_median": statistics.median(vals), "seconds_best": min(vals), "visited_cells": last_visited, "evaluated_cells": last_evaluated, "written_cells": last_written, "written_cells_base_terrain": last_written_base_terrain, "validate_world_calls": last_calls, "cli_invocations": 1, "stdout_bytes": len(out.stdout), "peak_memory_bytes": "stated only at 65x65", "write_bytes": sizes(target), "history_bytes": 0})
    return rows[0]


def measure_legacy_history() -> dict:
    old_root = Path(tempfile.mkdtemp(prefix="phase23-old-"))
    old_git = old_root / "repo.git"; old_worktree = old_root / "checkout"
    subprocess.run(["git", "clone", "--bare", str(ROOT), str(old_git)], check=True, capture_output=True)
    subprocess.run(["git", "--git-dir", str(old_git), "worktree", "add", "--detach", str(old_worktree), "6b90500"], check=True, capture_output=True)
    temp = Path(tempfile.mkdtemp(prefix="phase23-history-"))
    try:
        current_history = measure_history(SRC, temp / "history-current")
        legacy_history = measure_history(old_worktree / "src", temp / "history-legacy")
    finally:
        subprocess.run(["git", "--git-dir", str(old_git), "worktree", "remove", "--force", str(old_worktree)], check=True, capture_output=True)
        shutil.rmtree(old_root)
        shutil.rmtree(temp)
    return {"history_measurement":{"current_commit":"452ea58","current_bytes":current_history,"legacy_commit":"6b90500","legacy_bytes":legacy_history}}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", choices=[f"S{i}" for i in range(1, 9)])
    parser.add_argument("--grid", type=int, choices=SIZES)
    parser.add_argument("--legacy-history", action="store_true")
    args = parser.parse_args()
    if args.legacy_history:
        print(json.dumps(measure_legacy_history(), separators=(",", ":")))
        return
    if not args.scenario or args.grid is None:
        parser.error("--scenario and --grid are required unless --legacy-history is used")
    row = measure_scenario(args.scenario, args.grid)
    with RESULTS_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, separators=(",", ":")) + "\n")
    print(json.dumps(row, separators=(",", ":")))


if __name__ == "__main__": main()

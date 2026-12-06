#!/usr/bin/env python3
"""Deterministic measured baseline for the landscape_tool processing path."""
from __future__ import annotations
import json, statistics, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from landscape_tool import analyze, generate, validate  # noqa: E402

SIZE = 512
SEED = 20261206
SCRATCH = ROOT / "scratchpad"

def source():
    return [[28000 + ((x * 17 + y * 31 + SEED) % 9000)
             for x in range(SIZE)] for y in range(SIZE)]

def config():
    return {"ocean": {"sea_level_sample": 32000, "land_threshold_offset_samples": 500},
            "landscape": {"transform": {"scale_xyz_cm": [100, 100, 100]}},
            "operation": {"shore_extra_samples": 1200, "shore_start_m": 2,
                          "shore_full_depth_m": 30, "boundary_extra_samples": 900,
                          "boundary_start_m": 2, "boundary_end_m": 20,
                          "edge_target_sample": 27000},
            "protected_regions": [], "validation": {"require_all_edges_below_sea": False}}

def once(src, cfg):
    t = time.perf_counter(); land, dist, mask = analyze(src, cfg); td = time.perf_counter()-t
    t = time.perf_counter(); out = generate(src, cfg, land, dist, mask); tg = time.perf_counter()-t
    t = time.perf_counter(); report = validate(src, out, cfg, land, mask); tv = time.perf_counter()-t
    return td, tg, tv, out, report

def main():
    SCRATCH.mkdir(exist_ok=True)
    src, cfg = source(), config()
    runs = [once(src, cfg) for _ in range(3)]
    payload = {"seed": SEED, "width": SIZE, "height": SIZE, "status": "measured",
               "medians_seconds": {k: statistics.median(row[i] for row in runs)
                                    for i, k in enumerate(("distance", "generate", "validate"))},
               "runs_seconds": [{"distance": r[0], "generate": r[1], "validate": r[2]} for r in runs],
               "report": runs[0][4]}
    (SCRATCH / "baseline_landscape.json").write_text(json.dumps(payload, indent=2)+"\n")
    (SCRATCH / "baseline_landscape_arrays.json").write_text(json.dumps({"source": src, "output": runs[0][3]}))
    print(json.dumps(payload, indent=2))

if __name__ == "__main__": main()

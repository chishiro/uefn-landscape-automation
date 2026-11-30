"""Integrated Phase 33 pipeline measurement (offline synthetic fixtures)."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TEMPLATES = ("mountain", "forest")


def _config(name: str, size: int) -> dict:
    value = json.loads((ROOT / "examples" / "templates" / f"{name}.json").read_text(encoding="utf-8"))
    value["width"] = size
    value["height"] = size
    return value


def _run_in_process(config: dict, output: Path) -> tuple[dict, bytes]:
    sys.path.insert(0, str(SRC))
    from world_pipeline import run_pipeline
    report = run_pipeline(config, str(output))
    return report, (output / "heightmap.png").read_bytes()


def _timed_in_process(config: dict, output: Path, repeats: int) -> tuple[float, dict, bytes]:
    times: list[float] = []
    report = {}
    heightmap = b""
    for index in range(repeats):
        run_dir = output / f"run-{index}"
        run_dir.mkdir(parents=True)
        started = time.perf_counter()
        report, heightmap = _run_in_process(config, run_dir)
        times.append(time.perf_counter() - started)
    return min(times), report, heightmap


def _measure_memory_in_process(config: dict, output: Path) -> int:
    sys.path.insert(0, str(SRC))
    from world_pipeline import run_pipeline
    tracemalloc.start()
    try:
        run_pipeline(config, str(output))
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def _timed_cli(config_path: Path, output: Path, repeats: int) -> tuple[float, bytes, bytes]:
    times: list[float] = []
    stdout = b""
    heightmap = b""
    command = [sys.executable, str(SRC / "landscape_tool.py"), "pipeline",
               "--config", str(config_path)]
    for index in range(repeats):
        run_dir = output / f"run-{index}"
        run_dir.mkdir(parents=True)
        started = time.perf_counter()
        result = subprocess.run(command + ["--output-dir", str(run_dir)], capture_output=True, check=False)
        times.append(time.perf_counter() - started)
        if result.returncode != 0:
            raise RuntimeError(result.stderr.decode(errors="replace"))
        stdout, heightmap = result.stdout, (run_dir / "heightmap.png").read_bytes()
    return min(times), stdout, heightmap


def _line(label: str, fixture: str, size: int, mode: str, metric: str, value: object) -> str:
    return f"{label}|{fixture}|{size}|{mode}|{metric}|{value}"


def _max_abs_difference(left: Path, right: Path) -> int:
    sys.path.insert(0, str(SRC))
    from heightmap_png import read_heightmap
    left_samples, _ = read_heightmap(left)
    right_samples, _ = read_heightmap(right)
    return max((abs(a - b) for left_row, right_row in zip(left_samples, right_samples)
                for a, b in zip(left_row, right_row)), default=0)


def measure(sizes: list[int], repeats: int) -> list[str]:
    lines = ["label|fixture|size|mode|metric|value"]
    with tempfile.TemporaryDirectory(prefix="phase33-integrated-") as scratch:
        scratch_path = Path(scratch)
        for fixture in TEMPLATES:
            for size in sizes:
                config = _config(fixture, size)
                config_path = scratch_path / f"{fixture}-{size}.json"
                config_path.write_text(json.dumps(config), encoding="utf-8")
                case = scratch_path / f"{fixture}-{size}"
                # Warm-up is excluded from all reported measurements.
                _run_in_process(config, case / "warm-in")
                _timed_in_process(config, case / "in-process", repeats)
                _timed_cli(config_path, case / "cli-warm", 1)
                in_time, report, first_bytes = _timed_in_process(config, case / "in-process-measured", repeats)
                peak = _measure_memory_in_process(config, case / "memory-measured")
                cli_time, stdout, cli_bytes = _timed_cli(config_path, case / "cli-measured", repeats)
                _run_in_process(config, case / "agreement")
                pipeline_bytes = (case / "in-process-measured" / "run-0" / "pipeline.json").stat().st_size
                max_diff = _max_abs_difference(case / "in-process-measured" / "run-0" / "heightmap.png", case / "agreement" / "heightmap.png")
                cli_diff = _max_abs_difference(case / "in-process-measured" / "run-0" / "heightmap.png", case / "cli-measured" / "run-0" / "heightmap.png")
                steps = len(report["steps"])
                lines.extend([
                    _line("measured", fixture, size, "in-process", "wall_seconds_best_of_" + str(repeats), f"{in_time:.9f}"),
                    _line("measured", fixture, size, "in-process", "peak_memory_bytes_tracemalloc", peak),
                    _line("measured", fixture, size, "in-process", "numeric_agreement_max_abs_difference", max_diff),
                    _line("measured", fixture, size, "in-process", "operation_count_pipeline_steps", steps),
                    _line("measured", fixture, size, "in-process", "output_bytes_pipeline_json", pipeline_bytes),
                    _line("proxy", fixture, size, "in-process", "token_count", "not measured"),
                    _line("measured", fixture, size, "cli", "wall_seconds_best_of_" + str(repeats), f"{cli_time:.9f}"),
                    _line("proxy", fixture, size, "cli", "peak_memory", "not measured"),
                    _line("measured", fixture, size, "cli", "numeric_agreement_max_abs_difference", cli_diff),
                    _line("measured", fixture, size, "cli", "operation_count_cli_invocations", repeats),
                    _line("measured", fixture, size, "cli", "output_bytes_cli_stdout", len(stdout)),
                    _line("proxy", fixture, size, "cli", "token_count", "not measured"),
                ])
    return lines


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[33, 65])
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1 or any(size < 1 for size in args.sizes):
        parser.error("sizes and repeats must be positive")
    print("\n".join(measure(args.sizes, args.repeats)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

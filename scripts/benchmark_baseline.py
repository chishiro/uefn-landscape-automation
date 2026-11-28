#!/usr/bin/env python3
"""Measure the existing landscape implementation on synthetic heightmaps."""
from __future__ import annotations

import argparse
import copy
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from heightmap_png import write_heightmap  # noqa: E402
from landscape_tool import main  # noqa: E402


def _machine_info() -> dict[str, str | int | None]:
    total_memory = None
    try:
        if hasattr(os, "sysconf"):
            total_memory = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (OSError, ValueError):
        total_memory = None
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "total_memory_bytes": total_memory,
    }


def _make_config(size: int, template: dict) -> dict:
    config = copy.deepcopy(template)
    config["name"] = f"Synthetic baseline {size}"
    config["landscape"]["transform"]["origin_xy_cm"] = [-(size - 1) * 50, -(size - 1) * 50]
    config["protected_regions"] = []
    config["orientation_checks"] = []
    return config


def _make_heightmap(size: int) -> list[list[int]]:
    center = (size - 1) / 2
    radius = size * 0.20
    radius_squared = radius * radius
    water, land = 28000, 40000
    return [
        [land if (x - center) ** 2 + (y - center) ** 2 <= radius_squared else water
         for x in range(size)]
        for y in range(size)
    ]


def _output_bytes(output_dir: Path) -> int:
    names = ("heightmap.png", "preview.png", "difference.png", "report.json", "report.md")
    return sum((output_dir / name).stat().st_size for name in names)


def _run_one(size: int, template: dict) -> dict:
    with tempfile.TemporaryDirectory(prefix="baseline_") as temp_name:
        temp = Path(temp_name)
        source = temp / "heightmap.png"
        config_path = temp / "config.json"
        output_dir = temp / "output"
        write_heightmap(source, _make_heightmap(size))
        config_path.write_text(json.dumps(_make_config(size, template), indent=2) + "\n", encoding="utf-8")

        tracemalloc.start()
        generate_started = time.perf_counter()
        generate_code = main(["generate", "--input", str(source), "--config", str(config_path),
                              "--output-dir", str(output_dir)])
        generate_seconds = time.perf_counter() - generate_started
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        if generate_code != 0:
            raise RuntimeError(f"generate returned {generate_code}")

        validate_started = time.perf_counter()
        validate_code = main(["validate", "--input", str(source), "--candidate",
                              str(output_dir / "heightmap.png"), "--config", str(config_path)])
        validate_seconds = time.perf_counter() - validate_started
        if validate_code != 0:
            raise RuntimeError(f"validate returned {validate_code}")
        report = json.loads((output_dir / "report.json").read_text(encoding="utf-8"))
        return {
            "size": size,
            "generate_seconds": generate_seconds,
            "generate_peak_bytes": peak,
            "output_bytes": _output_bytes(output_dir),
            "validate_seconds": validate_seconds,
            "status": "ok",
            "orientation_status": report["orientation"]["status"],
        }


def _single_size(size: int) -> None:
    template = json.loads((REPO_ROOT / "examples" / "demo_config.json").read_text(encoding="utf-8"))
    try:
        print(json.dumps(_run_one(size, template), separators=(",", ":")))
    except Exception as exc:  # recordable by the parent process
        print(json.dumps({"size": size, "status": "error", "error": f"{type(exc).__name__}: {exc}"}))
        raise


def _run_parent(sizes: list[int], repeat: int, timeout: float) -> list[dict]:
    results = []
    script = Path(__file__).resolve()
    for iteration in range(repeat):
        for size in sizes:
            command = [sys.executable, str(script), "--single-size", str(size)]
            try:
                completed = subprocess.run(command, cwd=REPO_ROOT, capture_output=True, text=True,
                                           timeout=timeout, check=False)
                lines = [line for line in completed.stdout.splitlines() if line.strip()]
                result = json.loads(lines[-1]) if lines else {"size": size}
                if completed.returncode != 0 and result.get("status") == "ok":
                    result = {"size": size, "status": "error", "error": completed.stderr.strip()}
                if completed.returncode != 0 and result.get("status") != "error":
                    result["status"] = "error"
                    result["error"] = completed.stderr.strip() or "subprocess failed"
            except subprocess.TimeoutExpired:
                result = {"size": size, "status": "timeout", "error": f"timeout after {timeout:g} seconds"}
            result["repeat"] = iteration + 1
            results.append(result)
    return results


def main_cli() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="docs/benchmarks/baseline.json")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--timeout-seconds", type=float, default=900)
    parser.add_argument("--single-size", type=int)
    args = parser.parse_args()
    if args.single_size is not None:
        _single_size(args.single_size)
        return 0
    if args.repeat < 1 or args.timeout_seconds <= 0:
        parser.error("--repeat must be positive and --timeout-seconds must be greater than zero")
    results = _run_parent([512, 1024, 2048], args.repeat, args.timeout_seconds)
    payload = {"schema_version": 1, "machine": _machine_info(), "results": results}
    output = Path(args.output)
    if not output.is_absolute():
        output = REPO_ROOT / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main_cli())

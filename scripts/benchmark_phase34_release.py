"""Measure the documented Phase 34 release pipeline on synthetic data."""
from __future__ import annotations

import platform
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMMAND = [
    sys.executable,
    "src/landscape_tool.py",
    "pipeline",
    "--config",
    "examples/templates/mountain.json",
]


def main() -> None:
    samples = []
    for index in range(3):
        with tempfile.TemporaryDirectory(prefix=f"phase34-release-{index}-") as directory:
            started = time.perf_counter()
            result = subprocess.run(
                COMMAND + ["--output-dir", str(Path(directory) / "output")],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            elapsed = time.perf_counter() - started
            if result.returncode != 0:
                raise SystemExit(result.stderr or result.stdout)
            samples.append(elapsed)
    print(f"python_version: {platform.python_version()}")
    print(f"platform: {platform.platform()}")
    print(f"samples_seconds: {', '.join(f'{value:.6f}' for value in samples)}")
    print(f"median_seconds: {statistics.median(samples):.6f}")
    print(f"min_seconds: {min(samples):.6f}")
    print(f"max_seconds: {max(samples):.6f}")


if __name__ == "__main__":
    main()

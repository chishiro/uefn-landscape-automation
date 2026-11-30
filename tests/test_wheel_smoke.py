"""Opt-in smoke test for the built Python 3.11 wheel and installed CLI."""

import os
import json
from pathlib import Path
import subprocess
import sys

import pytest


pytestmark = pytest.mark.skipif(
    os.environ.get("UEFN_WHEEL_SMOKE") != "1",
    reason="set UEFN_WHEEL_SMOKE=1 to run the wheel smoke test",
)


def _run(command: list[str], *, cwd: Path, label: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True,
            timeout=300,
        )
    except subprocess.TimeoutExpired as exc:
        pytest.fail(f"{label} timed out after 300 seconds: {' '.join(command)}")
    except subprocess.CalledProcessError as exc:
        output = (exc.stdout or "") + (exc.stderr or "")
        if "Could not fetch" in output or "Temporary failure" in output or "No matching distribution" in output:
            output = "Build/install appears to require network access. " + output
        pytest.fail(f"{label} failed: {' '.join(command)}\n{output}")


def test_clean_wheel_install_and_cli_help(tmp_path: Path) -> None:
    repository = Path(__file__).resolve().parents[1]
    wheel_dir = tmp_path / "wheel"
    wheel_dir.mkdir()
    _run(
        [sys.executable, "-m", "pip", "wheel", ".", "-w", str(wheel_dir), "--no-deps"],
        cwd=repository,
        label="wheel build",
    )
    wheels = list(wheel_dir.glob("*.whl"))
    assert wheels, "wheel build produced no wheel"

    venv_dir = tmp_path / "venv"
    _run([sys.executable, "-m", "venv", str(venv_dir)], cwd=tmp_path, label="venv creation")
    venv_python = venv_dir / ("Scripts" if os.name == "nt" else "bin") / (
        "python.exe" if os.name == "nt" else "python"
    )
    cli_path = venv_dir / ("Scripts" if os.name == "nt" else "bin") / ("uefn-landscape.exe" if os.name == "nt" else "uefn-landscape")
    _run(
        [str(venv_python), "-m", "pip", "install", "--no-deps", str(wheels[0])],
        cwd=tmp_path,
        label="wheel installation",
    )

    help_result = _run(
        [str(cli_path), "--help"], cwd=tmp_path, label="installed CLI help"
    )
    assert "generate" in help_result.stdout.lower()
    _run(
        [str(cli_path), "pipeline", "--help"],
        cwd=tmp_path,
        label="installed pipeline help",
    )
    source = tmp_path / "source.png"
    config = tmp_path / "config.json"
    output = tmp_path / "generated"
    from src.heightmap_png import write_heightmap
    write_heightmap(source, [[30000, 30000], [30000, 30000]])
    config.write_text(json.dumps({"schema_version": 1, "landscape": {"row_zero_world_y": "min", "transform": {"origin_xy_cm": [0, 0], "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]}}, "ocean": {"sea_level_sample": 30000, "land_threshold_offset_samples": 0}, "operation": {"type": "deepen_seabed", "shore_start_m": 0, "shore_full_depth_m": 1, "shore_extra_samples": 1, "boundary_start_m": 0, "boundary_end_m": 1, "boundary_extra_samples": 1, "edge_target_sample": 29999}, "orientation_checks": [], "protected_regions": [], "validation": {"require_all_edges_below_sea": False}}), encoding="utf-8")
    _run([str(cli_path), "generate", "--input", str(source), "--config", str(config), "--output-dir", str(output)], cwd=tmp_path, label="clean-venv generate")
    candidate = output / "heightmap.png"
    assert candidate.exists()
    _run([str(cli_path), "validate", "--input", str(source), "--candidate", str(candidate), "--config", str(config)], cwd=tmp_path, label="clean-venv validate")

import subprocess
import sys
from pathlib import Path


def test_phase33_measure_output():
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, str(root / "scripts" / "benchmark_phase33_integrated.py"), "--sizes", "33", "--repeats", "1"],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert lines[0] == "label|fixture|size|mode|metric|value"
    assert any(line.startswith("measured|mountain|33|in-process|numeric_agreement_max_abs_difference|0") for line in lines)
    assert any(line.startswith("measured|forest|33|in-process|numeric_agreement_max_abs_difference|0") for line in lines)
    assert any("|token_count|not measured" in line for line in lines)

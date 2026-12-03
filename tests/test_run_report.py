import json
import subprocess
import sys
from pathlib import Path

from run_report import build_report


ROOT = Path(__file__).parents[1]


def test_real_pipeline_report(tmp_path):
    source = tmp_path / "demo.png"
    output = tmp_path / "output"
    subprocess.run([sys.executable, str(ROOT / "scripts/make_demo_heightmap.py"), "--output", str(source)], check=True)
    subprocess.run([sys.executable, str(ROOT / "src/landscape_tool.py"), "generate", "--input", str(source), "--config", str(ROOT / "examples/demo_config.json"), "--output-dir", str(output)], check=True)
    report = build_report(output)
    assert "| Name | Status |" in report
    assert "## Steps" in report
    assert "UEFN editor and runtime, official MCP, real-machine performance, 4096x4096 remeasurement, formal Python 3.11 wheel outside CI: not verified" in report


def test_missing_files_are_not_present(tmp_path):
    report = build_report(tmp_path)
    assert "not present" in report

import json
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from heightmap_png import write_heightmap
from scripts.make_demo_heightmap import make


def test_existing_cli_commands_work_with_65x65_demo(tmp_path):
    root = Path(__file__).parents[1]
    source = tmp_path / "demo.png"
    samples = make(65)
    # The documented demo config assumes a coast at the map boundary; make(65)
    # is intentionally neutral at this small size, so shape this test-only
    # synthetic input into a small island without touching repository assets.
    for row in range(65):
        for column in range(65):
            if (column - 32) ** 2 + (row - 32) ** 2 < 20 ** 2:
                samples[row][column] += 3500
            else:
                samples[row][column] -= 2000
    write_heightmap(source, samples)
    config = root / "examples" / "demo_config.json"
    output = tmp_path / "generated"
    generated = subprocess.run([sys.executable, str(root / "src/landscape_tool.py"), "generate", "--input", str(source), "--config", str(config), "--output-dir", str(output)], cwd=root, capture_output=True, text=True)
    assert generated.returncode == 0, generated.stderr
    validated = subprocess.run([sys.executable, str(root / "src/landscape_tool.py"), "validate", "--input", str(source), "--candidate", str(output / "heightmap.png"), "--config", str(config)], cwd=root, capture_output=True, text=True)
    assert validated.returncode == 0, validated.stderr
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"schema_version": 1, "jobs": [{"name": "demo", "input": str(source), "config": str(config)}]}))
    batched = subprocess.run([sys.executable, str(root / "src/landscape_tool.py"), "batch", "--manifest", str(manifest), "--output-root", str(tmp_path / "batch")], cwd=root, capture_output=True, text=True)
    assert batched.returncode == 0, batched.stderr
    report = json.loads((output / "report.json").read_text())
    assert {"statistics", "orientation", "operation", "row_zero_world_y"} <= set(report)

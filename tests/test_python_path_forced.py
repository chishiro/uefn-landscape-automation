import json
import subprocess
import sys
from pathlib import Path


def test_pipeline_with_optional_backends_blocked(tmp_path):
    root = Path(__file__).resolve().parents[1]
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"width": 5, "height": 5, "seed": 3, "terrain": {"type": "plains"}, "backend": "python", "transform": {"origin_xy_cm": [0, 0], "scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, "sea_level_sample": 30000, "placements": [], "spawn_points": [[2, 2]], "max_slope_deg": 90}), encoding="utf-8")
    script = "import sys; sys.modules['numpy'] = None; sys.modules['scipy'] = None; from landscape_tool import main; raise SystemExit(main(sys.argv[1:]))"
    out = tmp_path / "pipeline"
    result = subprocess.run([sys.executable, "-c", script, "pipeline", "--config", str(config), "--output-dir", str(out)], cwd=root / "src", capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert (out / "pipeline.json").exists()

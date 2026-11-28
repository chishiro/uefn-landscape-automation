import json
from pathlib import Path

from heightmap_png import write_heightmap
from landscape_tool import load_config, main


ROOT = Path(__file__).resolve().parents[1]
PRESETS = ROOT / "examples" / "presets"


def test_presets_load_with_empty_protection_and_orientation():
    for path in sorted(PRESETS.glob("*.json")):
        config = load_config(path)
        assert config["orientation_checks"] == []
        assert config["protected_regions"] == []


def test_presets_listing(capsys):
    assert main(["presets"]) == 0
    assert capsys.readouterr().out.splitlines() == ["gentle_shelf", "steep_shelf"]


def test_invalid_preset_name_returns_one():
    assert main(["generate", "--input", "missing.png", "--preset", "../x", "--dry-run"]) == 1
    assert main(["generate", "--input", "missing.png", "--preset", "has space", "--dry-run"]) == 1


def test_generate_dry_run_with_preset(tmp_path):
    source = [[32000 if (u - 16) ** 2 + (v - 16) ** 2 < 49 else 29000
               for u in range(33)] for v in range(33)]
    input_path = tmp_path / "input.png"
    write_heightmap(input_path, source)
    assert main(["generate", "--input", str(input_path), "--preset", "gentle_shelf",
                 "--dry-run"]) == 0


def test_generate_with_preset_records_config_source(tmp_path, capsys):
    source = [[32000 if (u - 16) ** 2 + (v - 16) ** 2 < 49 else 29000
               for u in range(33)] for v in range(33)]
    input_path = tmp_path / "input.png"
    output_dir = tmp_path / "generated"
    write_heightmap(input_path, source)
    assert main(["generate", "--input", str(input_path), "--preset", "gentle_shelf",
                 "--output-dir", str(output_dir)]) == 0
    report = json.loads((output_dir / "report.json").read_text(encoding="utf-8"))
    assert report["config_source"] == "preset:gentle_shelf"
    assert "- Warning: preset configurations use synthetic transform and sea-level values. Do not use them for a real island without replacing them with measured values." in (output_dir / "report.md").read_text(encoding="utf-8")


def test_generate_with_config_records_config_source(tmp_path):
    source = [[32000 if (u - 16) ** 2 + (v - 16) ** 2 < 49 else 29000
               for u in range(33)] for v in range(33)]
    input_path = tmp_path / "input.png"
    config_path = tmp_path / "config.json"
    output_dir = tmp_path / "generated"
    write_heightmap(input_path, source)
    config = json.loads((ROOT / "examples" / "demo_config.json").read_text())
    config["landscape"]["transform"]["origin_xy_cm"] = [-1600, -1600]
    config_path.write_text(json.dumps(config), encoding="utf-8")
    assert main(["generate", "--input", str(input_path), "--config", str(config_path),
                 "--output-dir", str(output_dir)]) == 0
    report = json.loads((output_dir / "report.json").read_text(encoding="utf-8"))
    assert report["config_source"] == "config"


def test_validate_accepts_preset(tmp_path):
    source = [[32000 if (u - 16) ** 2 + (v - 16) ** 2 < 7 ** 2 else 29000
               for u in range(33)] for v in range(33)]
    input_path = tmp_path / "input.png"
    output_dir = tmp_path / "generated"
    write_heightmap(input_path, source)

    assert main(["generate", "--input", str(input_path), "--preset", "gentle_shelf",
                 "--output-dir", str(output_dir)]) == 0
    assert main(["validate", "--input", str(input_path), "--preset", "gentle_shelf",
                 "--candidate", str(output_dir / "heightmap.png")]) == 0

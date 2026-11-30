from pathlib import Path


ROOT = Path(__file__).parents[1]


def test_stage_label_evidence_files_exist():
    evidence = {
        "34A": ["tests/test_phase34_safety.py"],
        "34B": ["tests/test_phase34_integration.py"],
        "34C": ["tests/test_phase34_usability.py"],
        "34D": ["tests/test_phase24_stage_d_rest.py", "tests/test_wheel_smoke.py"],
        "34E": ["tests/test_phase33_pipeline_e2e.py"],
        "35A": ["tests/test_phase35_authoring.py"],
        "35B": ["tests/test_phase35_authoring.py"],
        "35C": ["tests/test_phase35_authoring.py"],
        "35D": ["tests/test_phase35_authoring.py"],
        "35E": ["tests/test_phase35_health_asset.py"],
        "35F": ["tests/test_phase35_health_asset.py"],
        "35G": ["tests/test_phase35_incremental_pcg_cli.py"],
        "35H": ["tests/test_phase35_integration.py"],
    }
    assert all(all((ROOT / path).is_file() for path in paths) for paths in evidence.values())


def test_phase34_release_benchmark_record_exists():
    text = (ROOT / "docs/benchmarks/phase34_release.md").read_text(encoding="utf-8")
    assert "measured" in text
    assert "not a UEFN measurement" in text

from pathlib import Path


DOC = Path(__file__).parents[1] / "docs" / "benchmarks" / "phase23_full.md"


def test_phase23_full_benchmark_doc_exists_and_names_scenarios() -> None:
    assert DOC.exists()
    text = DOC.read_text(encoding="utf-8")
    assert "python scripts/benchmark_phase23_full.py" in text
    for scenario in ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"):
        assert scenario in text

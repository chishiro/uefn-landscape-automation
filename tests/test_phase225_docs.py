from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_phase225_benchmark_and_readme_assets_exist():
    benchmark = ROOT / "docs/benchmarks/phase225_regeneration.md"
    assert benchmark.exists()
    assert "Limits" in benchmark.read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "docs/images/phase225_before.png" in readme
    assert "docs/images/phase225_after.png" in readme
    assert "Synthetic feature build before a mountain move" in readme
    assert "Synthetic feature build after a mountain move" in readme
    assert (ROOT / "docs/images/phase225_before.png").exists()
    assert (ROOT / "docs/images/phase225_after.png").exists()

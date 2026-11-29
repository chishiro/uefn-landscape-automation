from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
SVG_NAMES = [
    "workflow-before-after.svg",
    "incremental-measured.svg",
    "system-architecture.svg",
]


def test_readme_diagrams_are_svg_and_referenced():
    readme = README.read_text(encoding="utf-8")
    assert "```mermaid" not in readme
    for name in SVG_NAMES:
        svg = ROOT / "docs" / "images" / name
        assert svg.exists()
        assert "<title>" in svg.read_text(encoding="utf-8")
        assert f"docs/images/{name}" in readme


def test_incremental_svg_keeps_exact_measured_values():
    svg = (ROOT / "docs" / "images" / "incremental-measured.svg").read_text(encoding="utf-8")
    for value in ("0.2470134000031976", "0.08665900000778493", "263169", "840"):
        assert value in svg

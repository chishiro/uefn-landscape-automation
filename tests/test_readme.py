from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"


def test_readme_links_images_and_limits():
    text = README.read_text(encoding="utf-8")
    assert len(text.splitlines()) < 300
    assert not re.search(r"\b(?:Infinity|TODO)\b", text)
    for url in re.findall(r"https?://[^)\s]+", text):
        assert "github.com" in url or "claude.com" in url
    for target in re.findall(r"\[[^]]+\]\(([^)]+)\)", text):
        if target.startswith(("http://", "https://", "#")):
            continue
        assert (ROOT / target.split("#", 1)[0]).exists(), target
    for alt, target in re.findall(r"!\[([^]]*)\]\(([^)]+)\)", text):
        assert alt.strip(), target
        assert (ROOT / target.split("#", 1)[0]).exists(), target


def test_measured_chart_lists_all_sources():
    svg = (ROOT / "docs/images/performance-measured.svg").read_text(encoding="utf-8")
    sources = ("phase20_spatial_grid.md", "phase20_world_cache.md", "phase23_placement.md", "phase23_caves.md", "phase23_dependency.md")
    for name in sources:
        assert name in svg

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

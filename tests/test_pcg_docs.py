from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "docs" / "specs" / "pcg-integration.md"
README = ROOT / "README.md"

OFFICIAL_URLS = (
    "https://dev.epicgames.com/documentation/fortnite/procedural-content-generation-framework-for-fortnite",
    "https://dev.epicgames.com/documentation/fortnite/working-with-pcg-and-llms-using-uefn-mcp-for-fortnite",
    "https://dev.epicgames.com/documentation/fortnite/uefn-mcp",
    "https://dev.epicgames.com/documentation/fortnite/python-scripting-with-uefn-mcp",
)


def test_pcg_integration_spec_and_links_exist():
    assert SPEC.is_file()
    spec = SPEC.read_text(encoding="utf-8")
    assert "not checked on a real UEFN machine" in spec
    for url in OFFICIAL_URLS:
        assert url in spec

    readme = README.read_text(encoding="utf-8")
    assert "docs/specs/pcg-integration.md" in readme

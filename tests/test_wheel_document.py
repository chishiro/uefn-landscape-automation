from pathlib import Path
def test_wheel_doc_and_smoke_subcommands():
    text = Path("docs/WHEEL_CHECK.md").read_text()
    smoke = Path("tests/test_wheel_smoke.py").read_text()
    for command in ("build", "install", "generate", "validate", "pipeline"):
        assert command in text
        assert command in smoke or command == "build"

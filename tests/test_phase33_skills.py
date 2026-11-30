import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from heightmap_png import write_heightmap
from landscape_tool import main


ROOT = Path(__file__).parents[1]
SKILLS = [ROOT / "skills/landscape-automation/SKILL.md", ROOT / "skills/landscape-automation/AGENTS_SKILL.md"]
COMMANDS = {"generate", "validate", "batch-edit", "pipeline", "query", "export-uefn"}


def test_skill_files_and_frontmatter_exist():
    assert all(path.is_file() for path in SKILLS)
    text = SKILLS[0].read_text(encoding="utf-8")
    assert text.startswith("---\n") and re.search(r"^name:\s*\S+", text, re.M)
    assert re.search(r"^description:\s*.+", text, re.M)


def test_skill_commands_are_real_subcommands():
    text = "\n".join(path.read_text(encoding="utf-8") for path in SKILLS)
    named = set(re.findall(r"landscape_tool\.py\s+([a-z][a-z-]+)", text))
    if "export-uefn" in text:
        named.add("export-uefn")
    assert named == COMMANDS
    for command in named:
        result = subprocess.run([sys.executable, str(ROOT / "src/landscape_tool.py"), command, "--help"], cwd=ROOT, capture_output=True, text=True)
        assert result.returncode == 0, (command, result.stderr)


def test_compact_response_contract(tmp_path, capsys):
    build = tmp_path / "build"
    build.mkdir()
    write_heightmap(build / "heightmap.png", [[32768, 32768], [32768, 32768]])
    (build / "objects.json").write_text(json.dumps({"version": 1, "frame": {"origin_xy_cm": [0, 0], "unit_cm": 100}, "objects": []}), encoding="utf-8")
    assert main(["query", "--build-dir", str(build), "--op", "get_height", "--x-cm", "0", "--y-cm", "0", "--compact"]) == 0
    output = capsys.readouterr().out
    value = json.loads(output)
    assert len(output.encode()) < 20000

    def check_lists(item):
        if isinstance(item, dict):
            for child in item.values():
                check_lists(child)
        elif isinstance(item, list):
            assert len(item) <= 50
            for child in item:
                check_lists(child)

    check_lists(value)


def test_skill_safety_words():
    text = "\n".join(path.read_text(encoding="utf-8").lower() for path in SKILLS)
    for word in ("dry-run", "revision", "protected"):
        assert word in text

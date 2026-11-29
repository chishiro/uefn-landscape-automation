import re
from pathlib import Path


def test_agent_skills_commands_are_parser_subcommands_and_have_no_urls():
    guide = Path("docs/AGENT_SKILLS.md").read_text(encoding="utf-8")
    assert "http://" not in guide and "https://" not in guide
    parser_source = Path("src/landscape_tool.py").read_text(encoding="utf-8")
    subcommands = set(re.findall(r'commands\.add_parser\("([^"]+)"', parser_source))
    for block in re.findall(r"```(?:text|shell|bash)?\n(.*?)```", guide, re.DOTALL):
        for line in block.splitlines():
            match = re.match(r"(?:python -m landscape_tool|landscape_tool)\s+([A-Za-z0-9-]+)", line.strip())
            if match:
                assert match.group(1) in subcommands, match.group(1)

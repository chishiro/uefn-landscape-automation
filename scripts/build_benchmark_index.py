"""Build the deterministic index of recorded benchmark documents."""

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
BENCHMARKS = ROOT / "docs" / "benchmarks"
OUTPUT = BENCHMARKS / "INDEX.md"


def extract(path: Path) -> tuple[str, list[str], str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    title = next((line[2:].strip() for line in lines if line.startswith("# ")), path.stem)
    evidence = [line.strip()[:200] for line in lines if re.search(r"measured|estimate|\bCI\b", line, re.IGNORECASE)][:5]
    joined = "\n".join(evidence).lower()
    label = "measured" if "measured" in joined else "estimate" if "estimate" in joined else "not labelled"
    return title, evidence, label


def build() -> str:
    rows = []
    for path in sorted(BENCHMARKS.glob("*.md")):
        if path.name == OUTPUT.name:
            continue
        title, evidence, label = extract(path)
        escaped_title = title.replace("|", "\\|")
        rows.append(f"| [{path.name}]({path.name}) | {escaped_title} | {len(evidence)} | {label} |")
    return """# Benchmark index

Generated from the recorded benchmark documents. This index does not run benchmarks or add measurements.

| document | title | evidence_lines_count | label |
| --- | --- | ---: | --- |
""" + "\n".join(rows) + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(build(), encoding="utf-8", newline="\n")

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import build_benchmark_index as index  # noqa: E402


def test_index_has_one_sorted_row_per_source_and_is_deterministic():
    sources = sorted(index.BENCHMARKS.glob("*.md"))
    sources = [path for path in sources if path.name != "INDEX.md"]
    first = index.build()
    second = index.build()
    assert first == second
    rows = [line for line in first.splitlines() if line.startswith("| [")]
    assert len(rows) == len(sources)
    names = [re.search(r"\[([^]]+)\]", row).group(1) for row in rows]
    assert names == [path.name for path in sources]


def test_evidence_numbers_are_from_source_documents():
    for source in index.BENCHMARKS.glob("*.md"):
        if source.name == "INDEX.md":
            continue
        _, evidence, _ = index.extract(source)
        source_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", source.read_text(encoding="utf-8")))
        for line in evidence:
            assert set(re.findall(r"\b\d+(?:\.\d+)?\b", line)) <= source_numbers

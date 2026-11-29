"""Render a small chart from the exact values printed in benchmark files."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/images/performance-measured.svg"

def number(text, key):
    match = re.search(rf"{re.escape(key)}=([0-9.]+)", text)
    if not match:
        raise ValueError(f"missing {key}")
    return match.group(1)

def main():
    values = []
    specs = [("Spatial grid 5000", "phase20_spatial_grid.md", r"\| 5000 \| ([0-9.]+) \| ([0-9.]+)"),
             ("World cache", "phase20_world_cache.md", r"each time: ([0-9.]+).*?each time: ([0-9.]+)"),
             ("Placement median 5000", "phase23_placement.md", r"requested=5000.*?linear_median_seconds=([0-9.]+).*?grid_median_seconds=([0-9.]+)"),
             ("Caves", "phase23_caves.md", r"old_full_median_seconds=([0-9.]+).*?bounded_median_seconds=([0-9.]+)"),
             ("Dependency candidates 5000", "phase23_dependency.md", r"5000 objects:.*linear_best_seconds=([0-9.]+), grid_best_seconds=([0-9.]+)")]
    for label, source, pattern in specs:
        text = (ROOT / "docs/benchmarks" / source).read_text(encoding="utf-8")
        old, new = re.search(pattern, text, re.S).groups()
        values.append((label, source, float(old), float(new)))
    w, h, left, top, row = 900, 520, 250, 45, 88
    maxv = max(v[2] for v in values)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="#f4f7fb"/><text x="20" y="25" fill="#174a8b" font-family="sans-serif" font-size="18">Measured performance (seconds; lower is better)</text>']
    for i, (label, source, old, new) in enumerate(values):
        y = top + i * row; svg += [f'<text x="20" y="{y+25}" fill="#174a8b" font-family="sans-serif" font-size="14">{label}</text>']
        for j, (value, color, name) in enumerate(((old, "#c94c5b", "old"), (new, "#398a5a", "new"))):
            width = max(3, 470 * value / maxv); yy = y + j * 22
            svg.append(f'<rect x="{left}" y="{yy}" width="{width:.2f}" height="16" fill="{color}"/><text x="{left+width+6:.2f}" y="{yy+13}" fill="#174a8b" font-family="sans-serif" font-size="12">{value:g} ({name}; {source})</text>')
    svg.append('<text x="20" y="505" fill="#174a8b" font-family="sans-serif" font-size="13">Measured on one machine; see source files</text></svg>')
    OUT.write_text("\n".join(svg), encoding="utf-8")

if __name__ == "__main__": main()

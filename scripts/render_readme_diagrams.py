"""Render the README's explanatory diagrams as dependency-free SVG files."""

from html import escape
from pathlib import Path


WIDTH = 1000
PADDING = 16
BG = "#f7f9fc"
TEXT = "#172033"
MUTED = "#4b5872"
ACCENT = "#2d6cdf"
ACCENT_2 = "#4a9b71"


def text(x: float, y: float, value: str, *, size: int = 18, weight: str = "400", fill: str = TEXT) -> str:
    return f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" font-size="{size}px" font-weight="{weight}" fill="{fill}">{escape(value)}</text>'


def estimate_text_width(value: str, size: int) -> float:
    return len(value) * 0.56 * size


def wrap_lines(value: str, size: int, max_width: float) -> list[str]:
    words = value.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and estimate_text_width(candidate, size) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines or [""]


def multiline_text(x: float, y: float, value: str, *, size: int, max_width: float,
                   weight: str = "400", fill: str = TEXT, anchor: str | None = None) -> str:
    lines = wrap_lines(value, size, max_width)
    anchor_attr = f' text-anchor="{anchor}"' if anchor else ""
    tspans = "".join(
        f'<tspan x="{x}" dy="{0 if i == 0 else size * 1.2}px">{escape(line)}</tspan>'
        for i, line in enumerate(lines)
    )
    return f'<text x="{x}" y="{y}"{anchor_attr} font-family="Arial, Helvetica, sans-serif" font-size="{size}px" font-weight="{weight}" fill="{fill}">{tspans}</text>'


def shell(title: str, height: int, body: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}">
  <title>{escape(title)}</title>
  <rect width="100%" height="100%" fill="{BG}"/>
  {body}
</svg>
'''


def workflow() -> str:
    lanes = [
        ("Manual", ["Manual terrain editing", "Object placement", "Collision checking", "Manual correction", "Repeated validation"], 82, ACCENT),
        ("This tool", ["Natural language or JSON", "CLI or Batch Edit API", "Procedural world engine", "Spatial constraint engine", "Validation", "UEFN export package"], 208, ACCENT_2),
    ]
    body = [text(40, 42, "Concept diagram: manual workflow vs this tool (not measured)", size=24, weight="700")]
    for label, steps, y, color in lanes:
        body.append(text(40, y, label, size=19, weight="700", fill=color))
        box_w = 145 if len(steps) == 5 else 120
        gap = 18 if len(steps) == 5 else 16
        for index, step in enumerate(steps):
            x = 150 + index * (box_w + gap)
            lines = wrap_lines(step, 14, box_w - 2 * PADDING)
            height = max(54, 18 + len(lines) * 18)
            top = y - height / 2
            body.append(f'<rect x="{x}" y="{top}" width="{box_w}" height="{height}" rx="8" fill="#ffffff" stroke="{color}" stroke-width="2"/>')
            body.append(multiline_text(x + box_w / 2, y - (len(lines) - 1) * 9 + 5, step, size=14, max_width=box_w - 2 * PADDING, fill=TEXT, anchor="middle"))
            if index < len(steps) - 1:
                body.append(f'<path d="M {x + box_w + 3} {y - 1} H {x + box_w + gap - 3}" stroke="{color}" stroke-width="2" fill="none" marker-end="url(#{"arrow-blue" if color == ACCENT else "arrow-green"})"/>')
    body.insert(1, '<defs><marker id="arrow-blue" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#2d6cdf"/></marker><marker id="arrow-green" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#4a9b71"/></marker></defs>')
    return shell("Concept diagram: manual workflow vs this tool (not measured)", 300, "\n  ".join(body))


def incremental() -> str:
    body = [text(40, 42, "Measured: full vs changed-region regeneration (513 x 513, best of three)", size=22, weight="700")]
    rows = [("Seconds", [("Full", "0.2470134000031976", 600, ACCENT), ("Changed region", "0.08665900000778493", 210, ACCENT_2)]), ("Cells evaluated", [("Full", "263169", 600, ACCENT), ("Changed region", "840", 2, ACCENT_2)])]
    y = 78
    for heading, values in rows:
        body.append(text(40, y, heading, size=18, weight="700"))
        for label, value, width, color in values:
            y += 25
            body.append(text(190, y, label, size=15, fill=MUTED))
            bar_y = y + 7
            body.append(f'<rect x="190" y="{bar_y}" width="600" height="22" rx="4" fill="#e2e8f2"/><rect x="190" y="{bar_y}" width="{width}" height="22" rx="4" fill="{color}"/>')
            value_x = 190 + width + 12
            value_y = bar_y + 22 / 2 + 0.35 * 15
            body.append(text(value_x, value_y, value, size=15, fill=TEXT))
            y += 57
        y += 10
    body.append(text(40, 410, "Source: docs/benchmarks/phase225_regeneration.md. One machine; synthetic fixture.", size=15, fill=MUTED))
    return shell("Measured: full vs changed-region regeneration (513 x 513, best of three)", 430, "\n  ".join(body))


def architecture() -> str:
    layers = [
        ("External users", "Claude Code, Codex, human, 3D editor"),
        ("Interfaces", "CLI landscape_tool.py, Python agent_api.py, Batch Edit batch_edit.py"),
        ("Engines", "world_build.py, terrain_generator.py, features.py, placement.py, hydrology.py, caves.py"),
        ("Checks", "surface_registry.py, spatial_grid.py, constraints.py, correction.py"),
        ("Output and history", "uefn_export.py, history, journal recovery"),
    ]
    body = [text(40, 42, "Concept diagram: component layers (names are existing modules)", size=24, weight="700")]
    for i, (label, modules) in enumerate(layers):
        y = 65 + i * 67
        lines = wrap_lines(modules, 15, 920 - 245 - PADDING)
        height = max(48, 18 + len(lines) * 18)
        body.append(f'<rect x="40" y="{y}" width="920" height="{height}" rx="7" fill="#ffffff" stroke="{ACCENT}" stroke-width="2"/>')
        body.append(text(58, y + height / 2 + 6, label, size=16, weight="700", fill=ACCENT))
        body.append(multiline_text(245, y + height / 2 - (len(lines) - 1) * 9 + 5, modules, size=15, max_width=920 - 245 - PADDING, fill=TEXT))
    return shell("Concept diagram: component layers (names are existing modules)", 405, "\n  ".join(body))


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    output = root / "docs" / "images"
    output.mkdir(parents=True, exist_ok=True)
    (output / "workflow-before-after.svg").write_text(workflow(), encoding="utf-8")
    (output / "incremental-measured.svg").write_text(incremental(), encoding="utf-8")
    (output / "system-architecture.svg").write_text(architecture(), encoding="utf-8")


if __name__ == "__main__":
    main()

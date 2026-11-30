from pathlib import Path
import re
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
SVG_NAMES = [
    "workflow-before-after.svg",
    "incremental-measured.svg",
    "system-architecture.svg",
    "performance-measured.svg",
]
PADDING = 16
SVG_NS = "{http://www.w3.org/2000/svg}"


def estimate(value: str, size: float) -> float:
    return len(value) * 0.56 * size


def number(value: str) -> float:
    return float(re.sub(r"px$", "", value))


def test_readme_svg_text_fits_boxes_and_canvas():
    for name in SVG_NAMES:
        root = ET.parse(ROOT / "docs/images" / name).getroot()
        view_width = float(root.attrib["viewBox"].split()[2])
        rects = []
        for rect in root.findall(f"{SVG_NS}rect"):
            if "x" not in rect.attrib or "y" not in rect.attrib:
                continue
            rects.append((
                number(rect.attrib["x"]), number(rect.attrib["y"]),
                number(rect.attrib["width"]), number(rect.attrib["height"]),
            ))

        for element in root.findall(f"{SVG_NS}text"):
            size = number(element.attrib.get("font-size", "16"))
            lines = [element.text or ""]
            lines = [line.text or "" for line in element.findall(f"{SVG_NS}tspan")] or lines
            width = max(estimate(line, size) for line in lines)
            x = number(element.attrib.get("x", "0"))
            anchor = element.attrib.get("text-anchor")
            left = x - width / 2 if anchor == "middle" else x - width if anchor == "end" else x
            right = left + width
            assert right <= view_width, (name, element.text, right, view_width)

            y = number(element.attrib.get("y", "0"))
            containing = [
                (rx, ry, rw, rh) for rx, ry, rw, rh in rects
                if rx <= x <= rx + rw and ry <= y <= ry + rh
            ]
            if containing:
                _, _, rw, _ = min(containing, key=lambda rect: rect[2])
                assert width <= rw - 2 * PADDING, (name, element.text, width, rw - 2 * PADDING)

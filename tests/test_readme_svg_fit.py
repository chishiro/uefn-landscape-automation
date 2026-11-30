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


def test_incremental_svg_text_boxes_do_not_overlap_bars_or_each_other():
    root = ET.parse(ROOT / "docs/images/incremental-measured.svg").getroot()
    texts = []
    for element in root.findall(f"{SVG_NS}text"):
        size = number(element.attrib.get("font-size", "16"))
        value = element.text or ""
        width = estimate(value, size)
        x = number(element.attrib.get("x", "0"))
        anchor = element.attrib.get("text-anchor")
        left = x - width / 2 if anchor == "middle" else x - width if anchor == "end" else x
        y = number(element.attrib.get("y", "0"))
        texts.append((left, y - size, left + width, y, value))

    bars = []
    for element in root.findall(f"{SVG_NS}rect"):
        if element.attrib.get("height") == "22" and element.attrib.get("fill") != "#e2e8f2":
            bars.append(tuple(number(element.attrib[key]) for key in ("x", "y", "width", "height")))

    def overlaps(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

    for index, first in enumerate(texts):
        for second in texts[index + 1:]:
            assert not overlaps(first, second), ("text overlap", first[4], second[4])
        for x, y, width, height in bars:
            bar = (x, y, x + width, y + height, "bar")
            assert not overlaps(first, bar), ("text crosses bar", first[4], bar)


def test_incremental_value_labels_are_aligned_and_clear_of_their_bars():
    root = ET.parse(ROOT / "docs/images/incremental-measured.svg").getroot()
    value_text = {
        "0.2470134000031976": (190, 600),
        "0.08665900000778493": (190, 210),
        "263169": (190, 600),
        "840": (190, 2),
    }
    bars_by_y = {}
    for element in root.findall(f"{SVG_NS}rect"):
        if element.attrib.get("height") == "22":
            bar = tuple(number(element.attrib[key]) for key in ("x", "y", "width", "height"))
            bars_by_y.setdefault(bar[1], []).append(bar)

    labels = [element for element in root.findall(f"{SVG_NS}text") if (element.text or "") in value_text]
    assert len(labels) == len(value_text)
    for element in labels:
        value = element.text or ""
        x = number(element.attrib["x"])
        y = number(element.attrib["y"])
        size = number(element.attrib.get("font-size", "16"))
        expected_bar_x, expected_width = value_text[value]
        candidates = [bar for bars in bars_by_y.values() for bar in bars
                      if bar[0] == expected_bar_x and bar[2] == expected_width]
        bar = min(candidates, key=lambda candidate: abs((candidate[1] + candidate[3] / 2) - (y - 0.35 * size)))
        bar_x, bar_y, bar_width, bar_height = bar
        assert x >= bar_x + bar_width + 12, (value, x, bar_x + bar_width)
        vertical_center = y - size / 2
        tolerance = 0.35 * size
        assert bar_y - tolerance <= vertical_center <= bar_y + bar_height + tolerance, (value, vertical_center, bar)


def test_incremental_value_columns_are_aligned_by_measurement():
    root = ET.parse(ROOT / "docs/images/incremental-measured.svg").getroot()
    labels = {element.text: element for element in root.findall(f"{SVG_NS}text")
              if (element.text or "") in {"0.2470134000031976", "0.08665900000778493", "263169", "840"}}
    assert number(labels["0.2470134000031976"].attrib["x"]) == number(labels["0.08665900000778493"].attrib["x"])
    assert number(labels["263169"].attrib["x"]) == number(labels["840"].attrib["x"])
    assert number(labels["0.08665900000778493"].attrib["y"]) > number(labels["0.2470134000031976"].attrib["y"])
    assert number(labels["840"].attrib["y"]) > number(labels["263169"].attrib["y"])

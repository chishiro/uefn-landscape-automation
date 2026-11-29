"""Render before/after Phase 22-5 synthetic heightmap previews."""
from __future__ import annotations
import sys
import tempfile
import math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from feature_regen import regenerate_full
from features import Feature, FeatureSet
from heightmap_png import write_heightmap, write_rgb
from terrain_generator import generate_heightmap
from world_model import Frame

GRID_SIZE = 1024
TERRAIN_SEED = 22
TERRAIN_PRESET = "mountains"
PREVIEW_SIZE = 1024
FEATURE_RADIUS_CM = 180
# About one third of the shared before-terrain 2nd–98th-percentile range
# (~20,194 samples), so the example peak remains readable at full extent.
EXAMPLE_AMOUNT_SAMPLES = 7000

def _features():
    return FeatureSet([Feature("peak", "mountain", (0, 0), 900, EXAMPLE_AMOUNT_SAMPLES, seed=7),
                       Feature("ridge", "ridge", (-7000, 6000), 1200, 100, seed=7),
                       Feature("lake", "lake", (9000, -7000), 1000, 80, seed=7)])


def _hillshade(samples, r, c):
    north = samples[r - 1][c] if r else samples[r][c]
    south = samples[r + 1][c] if r + 1 < len(samples) else samples[r][c]
    west = samples[r][c - 1] if c else samples[r][c]
    east = samples[r][c + 1] if c + 1 < len(samples[r]) else samples[r][c]
    dx, dy = (east - west) / 2.0, (south - north) / 2.0
    normal_length = max(1.0, (dx * dx + dy * dy + 1_000_000.0) ** 0.5)
    return max(0.35, min(1.35, (-dx - dy + 1000.0) / normal_length))


def _marker_centers(frame):
    def pixel(center):
        x, y = center
        return (int(round((y - frame.origin_xy_cm[1]) / frame.unit_cm)),
                int(round((x - frame.origin_xy_cm[0]) / frame.unit_cm)))
    return pixel((0, 0)), pixel((900, 700))


def _draw_cross(rows, center):
    r, c = center
    sample = rows[min(PREVIEW_SIZE - 1, max(0, r))][3 * min(PREVIEW_SIZE - 1, max(0, c)):3 * min(PREVIEW_SIZE - 1, max(0, c)) + 3]
    light = sum(sample) / 3 >= 145
    colour = bytes((55, 55, 55) if light else (255, 255, 255))
    for dr in range(-4, 5):
        for dc in range(-4, 5):
            if abs(dr) <= 1 or abs(dc) <= 1:
                rr, cc = r + dr, c + dc
                if 0 <= rr < PREVIEW_SIZE and 0 <= cc < PREVIEW_SIZE:
                    rows[rr][3 * cc:3 * cc + 3] = colour


def _render_preview(path, samples, low, high, changed=None, difference=None, crop=None, markers=()):
    height, width = len(samples), len(samples[0])
    span = max(1, high - low)
    pixels = []
    for out_r in range(PREVIEW_SIZE):
        r = crop[0] + out_r * (crop[2] - crop[0]) // PREVIEW_SIZE if crop else out_r
        r = min(height - 1, r)
        rendered = []
        for out_c in range(PREVIEW_SIZE):
            c = crop[1] + out_c * (crop[3] - crop[1]) // PREVIEW_SIZE if crop else out_c
            c = min(width - 1, c)
            value = samples[r][c]
            t = max(0.0, min(1.0, (value - low) / span))
            hillshade = _hillshade(samples, r, c)
            base = (int(105 + 125 * t), int(125 + 115 * t), int(145 + 100 * t))
            if difference is not None:
                delta = difference[r][c]
                base = ((220, 55, 55) if delta > 0 else (55, 95, 220)
                        if delta < 0 else (int(35 + 200 * t),) * 3)
            rendered.append(bytes(max(0, min(255, int(channel * hillshade))) for channel in base))
        pixels.append(b"".join(rendered))
    if changed:
        r0, c0, r1, c1 = changed
        rows = [bytearray(row) for row in pixels]
        for out_r in range(PREVIEW_SIZE):
            r = crop[0] + out_r * (crop[2] - crop[0]) // PREVIEW_SIZE if crop else out_r
            for out_c in range(PREVIEW_SIZE):
                c = crop[1] + out_c * (crop[3] - crop[1]) // PREVIEW_SIZE if crop else out_c
                if r0 <= r <= r1 and c0 <= c <= c1 and (r in (r0, r1) or c in (c0, c1)):
                    for rr in range(max(0, out_r - 1), min(PREVIEW_SIZE, out_r + 2)):
                        for cc in range(max(0, out_c - 1), min(PREVIEW_SIZE, out_c + 2)):
                            rows[rr][3 * cc:3 * cc + 3] = bytes((255, 235, 30))
        for marker in markers:
            if crop:
                r, c = marker
                if not (crop[0] <= r < crop[2] and crop[1] <= c < crop[3]):
                    continue
                marker = ((r - crop[0]) * PREVIEW_SIZE // (crop[2] - crop[0]),
                          (c - crop[1]) * PREVIEW_SIZE // (crop[3] - crop[1]))
            _draw_cross(rows, marker)
        pixels = [bytes(row) for row in rows]
    write_rgb(path, pixels, PREVIEW_SIZE)


def main():
    with tempfile.TemporaryDirectory(prefix="phase225-render-"):
        base = generate_heightmap(GRID_SIZE, GRID_SIZE, TERRAIN_SEED, TERRAIN_PRESET)
        frame = Frame((-25600, -25600), 100)
        features = _features()
        moved = features.move("peak", (900, 700))
        out = ROOT / "docs/images"; out.mkdir(parents=True, exist_ok=True)
        rendered = {}
        for name, fs in (("phase225_before.png", features), ("phase225_after.png", moved)):
            samples = regenerate_full(base, fs, frame=frame, unit_cm=100)
            write_heightmap(Path(tempfile.gettempdir()) / name, samples)
            rendered[name] = samples
        before, after = rendered["phase225_before.png"], rendered["phase225_after.png"]
        ordered = sorted(value for row in before for value in row)
        low = ordered[math.floor(0.02 * (len(ordered) - 1))]
        high = ordered[math.floor(0.98 * (len(ordered) - 1))]
        difference = [[after[r][c] - before[r][c] for c in range(GRID_SIZE)] for r in range(GRID_SIZE)]
        changed = (min(r for r, row in enumerate(difference) if any(row)), min(c for row in difference for c, v in enumerate(row) if v), max(r for r, row in enumerate(difference) if any(row)), max(c for row in difference for c, v in enumerate(row) if v))
        old_center, new_center = _marker_centers(frame)
        _render_preview(out / "phase225_before.png", before, low, high, changed=changed, markers=(old_center,))
        _render_preview(out / "phase225_after.png", after, low, high, changed=changed, markers=(old_center, new_center))
        _render_preview(out / "phase225_difference.png", before, low, high, difference=difference, changed=changed)
        margin = math.ceil(2 * FEATURE_RADIUS_CM / frame.unit_cm)
        closeup = (max(0, changed[0] - margin), max(0, changed[1] - margin), min(GRID_SIZE, changed[2] + margin + 1), min(GRID_SIZE, changed[3] + margin + 1))
        _render_preview(out / "phase225_closeup.png", after, low, high, changed=changed, crop=closeup, markers=(old_center, new_center))
if __name__ == "__main__": main()

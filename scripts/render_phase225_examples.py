"""Render before/after Phase 22-5 synthetic heightmap previews."""
from __future__ import annotations
import sys
import tempfile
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
CLOSEUP_PADDING = 80

def _features():
    return FeatureSet([Feature("peak", "mountain", (0, 0), 900, 180, seed=7),
                       Feature("ridge", "ridge", (-7000, 6000), 1200, 100, seed=7),
                       Feature("lake", "lake", (9000, -7000), 1000, 80, seed=7)])


def _hillshade(samples, r, c):
    north = samples[r - 1][c] if r else samples[r][c]
    south = samples[r + 1][c] if r + 1 < len(samples) else samples[r][c]
    west = samples[r][c - 1] if c else samples[r][c]
    east = samples[r][c + 1] if c + 1 < len(samples[r]) else samples[r][c]
    dx, dy = (east - west) / 2.0, (south - north) / 2.0
    normal_length = max(1.0, (dx * dx + dy * dy + 1_000_000.0) ** 0.5)
    return max(0.55, min(1.15, (-dx - dy + 1000.0) / normal_length))


def _render_preview(path, samples, low, high, changed=None, difference=None, crop=None):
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
                    rows[out_r][3 * out_c:3 * out_c + 3] = bytes((255, 235, 30))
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
        low = min(value for row in before for value in row)
        high = max(value for row in before for value in row)
        difference = [[after[r][c] - before[r][c] for c in range(GRID_SIZE)] for r in range(GRID_SIZE)]
        changed = (min(r for r, row in enumerate(difference) if any(row)), min(c for row in difference for c, v in enumerate(row) if v), max(r for r, row in enumerate(difference) if any(row)), max(c for row in difference for c, v in enumerate(row) if v))
        _render_preview(out / "phase225_before.png", before, low, high, changed=changed)
        _render_preview(out / "phase225_after.png", after, low, high, changed=changed)
        _render_preview(out / "phase225_difference.png", before, low, high, difference=difference, changed=changed)
        closeup = (max(0, changed[0] - CLOSEUP_PADDING), max(0, changed[1] - CLOSEUP_PADDING), min(GRID_SIZE, changed[2] + CLOSEUP_PADDING + 1), min(GRID_SIZE, changed[3] + CLOSEUP_PADDING + 1))
        _render_preview(out / "phase225_closeup.png", after, low, high, changed=changed, crop=closeup)
if __name__ == "__main__": main()

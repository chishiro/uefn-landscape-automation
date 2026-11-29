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

def _features():
    return FeatureSet([Feature("peak", "mountain", (0, 0), 900, 180, seed=7),
                       Feature("ridge", "ridge", (-7000, 6000), 1200, 100, seed=7),
                       Feature("lake", "lake", (9000, -7000), 1000, 80, seed=7)])


def _render_preview(path, samples, water_mask=None, changed=None, difference=None):
    low, high = min(map(min, samples)), max(map(max, samples))
    span = max(1, high - low)
    pixels = []
    for r, row in enumerate(samples):
        rendered = []
        for c, value in enumerate(row):
            t = (value - low) / span
            shade = max(0.55, min(1.15, 0.72 + 0.35 * t + (0.08 if r and c and samples[r - 1][c] < value and samples[r][c - 1] < value else -0.04)))
            base = (int(55 + 155 * t), int(90 + 125 * t), int(130 + 95 * t))
            if water_mask is not None and water_mask[r][c]:
                base = (45, 120, 205)
            contour = (value // 20 != samples[r - 1][c] // 20 if r else False) or (value // 20 != samples[r][c - 1] // 20 if c else False)
            if contour:
                base = (35, 55, 75)
            if difference is not None and difference[r][c]:
                base = (220, 75, 55)
            rendered.append(bytes(max(0, min(255, int(channel * shade))) for channel in base))
        pixels.append(b"".join(rendered))
    if changed:
        r0, c0, r1, c1 = changed
        rows = [bytearray(row) for row in pixels]
        for c in range(max(0, c0), min(len(samples[0]), c1 + 1)):
            for r in (max(0, r0), min(len(samples) - 1, r1)):
                rows[r][3 * c:3 * c + 3] = bytes((255, 235, 30))
        for r in range(max(0, r0), min(len(samples), r1 + 1)):
            for c in (max(0, c0), min(len(samples[0]) - 1, c1)):
                rows[r][3 * c:3 * c + 3] = bytes((255, 235, 30))
        pixels = [bytes(row) for row in rows]
    legend = bytearray(pixels[-1])
    for c in range(len(samples[0])):
        t = c / max(1, len(samples[0]) - 1)
        legend[3 * c:3 * c + 3] = bytes((int(55 + 155 * t), int(90 + 125 * t), int(130 + 95 * t)))
    pixels[-1] = bytes(legend)
    write_rgb(path, pixels, len(samples[0]))


def main():
    with tempfile.TemporaryDirectory(prefix="phase225-render-"):
        base = generate_heightmap(GRID_SIZE, GRID_SIZE, TERRAIN_SEED, TERRAIN_PRESET)
        frame = Frame((-25600, -25600), 100)
        features = _features()
        manual_edit = {"feature_id": "peak", "new_center": (900, 700)}
        moved = features.move(manual_edit["feature_id"], manual_edit["new_center"])
        out = ROOT / "docs/images"; out.mkdir(parents=True, exist_ok=True)
        rendered = {}
        for name, fs in (("phase225_before.png", features), ("phase225_after.png", moved)):
            samples = regenerate_full(base, fs, frame=frame, unit_cm=100)
            write_heightmap(Path(tempfile.gettempdir()) / name, samples)
            rendered[name] = samples
            _render_preview(out / name, samples)
        difference = [[rendered["phase225_before.png"][r][c] != rendered["phase225_after.png"][r][c] for c in range(GRID_SIZE)] for r in range(GRID_SIZE)]
        changed = (min(r for r, row in enumerate(difference) if any(row)), min(c for row in difference for c, v in enumerate(row) if v), max(r for r, row in enumerate(difference) if any(row)), max(c for row in difference for c, v in enumerate(row) if v))
        _render_preview(out / "phase225_difference.png", rendered["phase225_after.png"], difference=difference, changed=changed)
if __name__ == "__main__": main()

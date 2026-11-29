"""Render before/after Phase 22-5 synthetic heightmap previews."""
from __future__ import annotations
import json
import sys
import tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from feature_regen import regenerate_full
from features import Feature, FeatureSet
from heightmap_png import write_heightmap, write_rgb
from world_build import _preview
from world_model import Frame

def _features():
    return FeatureSet([Feature("peak", "mountain", (0, 0), 900, 180, seed=7),
                       Feature("ridge", "ridge", (-7000, 6000), 1200, 100, seed=7),
                       Feature("lake", "lake", (9000, -7000), 1000, 80, seed=7)])


def main():
    with tempfile.TemporaryDirectory(prefix="phase225-render-"):
        base = [[32768] * 513 for _ in range(513)]
        frame = Frame((-25600, -25600), 100)
        features = _features()
        moved = features.move("peak", (900, 700))
        out = ROOT / "docs/images"; out.mkdir(parents=True, exist_ok=True)
        for name, fs in (("phase225_before.png", features), ("phase225_after.png", moved)):
            samples = regenerate_full(base, fs, frame=frame, unit_cm=100)
            write_heightmap(Path(tempfile.gettempdir()) / name, samples)
            write_rgb(out / name, _preview(samples, [], frame), 513)
if __name__ == "__main__": main()

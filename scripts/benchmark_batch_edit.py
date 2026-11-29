"""Small standard-library batch edit benchmark."""
import json
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from heightmap_png import write_heightmap


def build(root):
    write_heightmap(root / "heightmap.png", [[32768] * 65 for _ in range(65)])
    objects = [{"id": f"o{i}", "kind": "building", "position_cm": [i * 100, 100, 0], "rotation_deg": [0, 0, 0], "scale": [1, 1, 1], "footprint_half_extent_cm": [0, 0], "height_cm": 50} for i in range(200)]
    (root / "objects.json").write_text(json.dumps({"version": 1, "frame": {"origin_xy_cm": [0, 0], "unit_cm": 100}, "objects": objects}))
    (root / "sidecar.json").write_text(json.dumps({"config": {"transform": {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, "sea_level_sample": 0, "protected_regions": []}}))


def main():
    rows = []
    for separate in (False, True):
        samples = []
        for _ in range(3):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory); build(root)
                operations = [{"op": "object_move", "id": f"o{i}", "position_cm": [i * 100, 200, 0]} for i in range(10)]
                requests = [{"schema_version": 1, "operations": [op]} for op in operations] if separate else [{"schema_version": 1, "operations": operations}]
                start = time.perf_counter(); output = b""; calls = 0
                for request in requests:
                    path = root / "request.json"; path.write_text(json.dumps(request))
                    result = subprocess.run([sys.executable, "src/landscape_tool.py", "batch-edit", "--build-dir", str(root), "--request", str(path)], capture_output=True)
                    output += result.stdout; calls += 1
                samples.append((time.perf_counter() - start, calls, len(output), "not instrumented"))
        best = min(samples)
        rows.append(("10 separate" if separate else "one batch", *best))
    print("command: python scripts/benchmark_batch_edit.py")
    print(f"machine: {platform.platform()}")
    print("case | wall-clock seconds (best of 3) | CLI invocations | stdout bytes | validate_world calls")
    for row in rows:
        print(" | ".join(map(str, row)))


if __name__ == "__main__":
    main()

"""Measure Taubin smoothing on the standard Phase 16 capsule cave."""
import time
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mesh3d import cave_voxel_boundary, mesh_stats, taubin_smooth, voxelise_capsule


def main():
    solid = voxelise_capsule((0, 160, 160), (630, 160, 160), 60, 10, (0, 0, 0), (640, 320, 320))
    mesh = cave_voxel_boundary(solid, 10, (0, 0, 0))
    baseline = mesh_stats(mesh)["volume"]
    print("iterations,vertices,faces,volume_cm3,boundary_edges,wall_time_s,volume_change_percent")
    for iterations in (0, 5, 20, 50):
        started = time.perf_counter()
        result = taubin_smooth(mesh, iterations)
        elapsed = time.perf_counter() - started
        stats = mesh_stats(result)
        change = (stats["volume"] - baseline) / baseline * 100
        print(f"{iterations},{stats['vertex_count']},{stats['face_count']},{stats['volume']:.6f},{stats['boundary_edge_count']},{elapsed:.9f},{change:.6f}")


if __name__ == "__main__":
    main()

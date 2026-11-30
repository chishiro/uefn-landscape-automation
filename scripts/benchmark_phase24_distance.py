"""Measured reference/optimized coast distance benchmark."""
import random
import time
import tracemalloc
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from shore_distance import euclidean_distance_to_land, euclidean_distance_to_land_fast


def measure(function, land):
    times = []
    peak = 0
    for _ in range(3):
        tracemalloc.start()
        started = time.perf_counter()
        function(land, 1.0, 1.0)
        times.append(time.perf_counter() - started)
        _, current_peak = tracemalloc.get_traced_memory()
        peak = max(peak, current_peak)
        tracemalloc.stop()
    return min(times), peak


def main():
    rng = random.Random(24)
    for size in (257, 513):
        land = [[rng.random() < 0.2 for _ in range(size)] for _ in range(size)]
        land[0][0] = True
        ref_time, ref_peak = measure(euclidean_distance_to_land, land)
        fast_time, fast_peak = measure(euclidean_distance_to_land_fast, land)
        print(f"{size}x{size} reference_best_seconds={ref_time:.9f} reference_peak_bytes={ref_peak} optimized_best_seconds={fast_time:.9f} optimized_peak_bytes={fast_peak}")


if __name__ == "__main__":
    main()

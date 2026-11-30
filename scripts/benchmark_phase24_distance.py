"""Measured reference/optimized coast distance benchmark."""
import random
import time
import tracemalloc
import importlib.util
import platform
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from shore_distance import euclidean_distance_to_land, euclidean_distance_to_land_fast

def dependency_version(module_name):
    if importlib.util.find_spec(module_name) is None:
        return "unavailable"
    try:
        module = __import__(module_name)
        return getattr(module, "__version__", "unavailable")
    except Exception:
        return "unavailable"


def measure_time(function, land):
    times = []
    for _ in range(3):
        started = time.perf_counter()
        function(land, 1.0, 1.0)
        times.append(time.perf_counter() - started)
    return min(times)


def measure_peak(function, land):
    tracemalloc.start()
    function(land, 1.0, 1.0)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak


def main():
    print(f"phase24 environment python={sys.version.split()[0]} numpy={dependency_version('numpy')} scipy={dependency_version('scipy')} machine={platform.platform()}")
    rng = random.Random(24)
    for size in (257, 513):
        land = [[rng.random() < 0.2 for _ in range(size)] for _ in range(size)]
        land[0][0] = True
        ref_time = measure_time(euclidean_distance_to_land, land)
        fast_time = measure_time(euclidean_distance_to_land_fast, land)
        ref_peak = measure_peak(euclidean_distance_to_land, land)
        fast_peak = measure_peak(euclidean_distance_to_land_fast, land)
        print(f"{size}x{size} time reference_best_seconds={ref_time:.9f} optimized_best_seconds={fast_time:.9f}")
        print(f"{size}x{size} peak_memory reference_peak_bytes={ref_peak} optimized_peak_bytes={fast_peak}")


if __name__ == "__main__":
    main()

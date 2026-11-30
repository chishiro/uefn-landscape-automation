import time
import sys
import platform
import importlib.util
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from backend import fbm_grid, normals_grid, value_noise_grid

def dependency_version(module_name):
    if importlib.util.find_spec(module_name) is None:
        return "unavailable"
    try:
        module = __import__(module_name)
        return getattr(module, "__version__", "unavailable")
    except Exception:
        return "unavailable"


def main():
    print(f"phase24 environment python={sys.version.split()[0]} numpy={dependency_version('numpy')} scipy={dependency_version('scipy')} machine={platform.platform()}")
    heights = [[(r * 37 + c * 19) / 10.0 for c in range(513)] for r in range(513)]
    cases = [("normals", lambda n, b: normals_grid(heights[:n], (100, 125), b)),
             ("value_noise", lambda n, b: value_noise_grid(n, n, 7, .03125, b)),
             ("fbm", lambda n, b: fbm_grid(n, n, 7, 4, 2.0, .5, .03125, b))]
    for name, fn in cases:
        for size in (257, 513):
            for backend in ("python", "numpy"):
                try:
                    case_heights = [[(r * 37 + c * 19) / 10.0 for c in range(size)] for r in range(size)]
                    if name == "normals":
                        fn_for_size = lambda n, b, h=case_heights: normals_grid(h, (100, 125), b)
                    else:
                        fn_for_size = fn
                    times = []
                    for _ in range(3):
                        start = time.perf_counter(); fn_for_size(size, backend); times.append(time.perf_counter() - start)
                    print(f"{name} backend={backend} size={size} best={min(times):.9f}")
                except RuntimeError:
                    print(f"{name} backend={backend} size={size} unavailable")
if __name__ == "__main__": main()

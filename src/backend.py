"""Optional numerical backend selection."""
from __future__ import annotations

import importlib


def height_cm_grid(samples, location_z, scale_z, backend="python"):
    """Convert a 2-D sample grid to centimetres using the selected backend."""
    selected = select_backend(backend)
    if selected == "python":
        from coords import sample_to_cm
        return [[sample_to_cm(sample, location_z, scale_z) for sample in row]
                for row in samples]

    numpy = importlib.import_module("numpy")
    values = numpy.asarray(samples, dtype=float)
    return (float(location_z) + (values - 32768.0) * float(scale_z) / 128.0).tolist()


def slope_degrees_grid(heights, cell_cm, backend="python"):
    """Compute central-difference slope degrees for a 2-D height grid."""
    selected = select_backend(backend)
    if selected == "python":
        from biomes import slope_deg
        return slope_deg(heights, cell_cm)

    numpy = importlib.import_module("numpy")
    values = numpy.asarray(heights, dtype=float)
    if isinstance(cell_cm, (int, float)):
        sx = sy = float(cell_cm)
    else:
        sx, sy = map(float, cell_cm)
    padded = numpy.pad(values, ((1, 1), (1, 1)), mode="edge")
    dx = (padded[1:-1, 2:] - padded[1:-1, :-2]) / (2.0 * sx)
    dy = (padded[2:, 1:-1] - padded[:-2, 1:-1]) / (2.0 * sy)
    return numpy.degrees(numpy.arctan(numpy.hypot(dx, dy))).tolist()


def select_backend(requested: str) -> str:
    """Select ``auto``, standard-library ``python``, or optional ``numpy``."""
    if requested not in {"auto", "python", "numpy"}:
        raise ValueError("backend must be one of: auto, python, numpy")
    if requested == "python":
        return "python"
    try:
        importlib.import_module("numpy")
        available = True
    except ImportError:
        available = False
    if requested == "numpy":
        if not available:
            raise RuntimeError("NumPy backend requested, but numpy is not installed")
        return "numpy"
    return "numpy" if available else "python"

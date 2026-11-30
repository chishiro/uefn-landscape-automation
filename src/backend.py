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


def normals_grid(heights, cell_cm, backend="python"):
    """Compute HeightmapGround-compatible unit normals for a height grid."""
    selected = select_backend(backend)
    if isinstance(cell_cm, (int, float)):
        sx = sy = float(cell_cm)
    else:
        sx, sy = map(float, cell_cm)
    if selected == "python":
        import math
        rows, cols = len(heights), len(heights[0])
        result = []
        for r in range(rows):
            line = []
            for c in range(cols):
                dx = (heights[r][min(cols - 1, c + 1)] - heights[r][max(0, c - 1)]) / (2 * sx)
                dy = (heights[min(rows - 1, r + 1)][c] - heights[max(0, r - 1)][c]) / (2 * sy)
                length = math.sqrt(dx * dx + dy * dy + 1.0)
                line.append((-dx / length, -dy / length, 1.0 / length))
            result.append(line)
        return result
    numpy = importlib.import_module("numpy")
    values = numpy.asarray(heights, dtype=float)
    padded = numpy.pad(values, ((1, 1), (1, 1)), mode="edge")
    dx = (padded[1:-1, 2:] - padded[1:-1, :-2]) / (2.0 * sx)
    dy = (padded[2:, 1:-1] - padded[:-2, 1:-1]) / (2.0 * sy)
    length = numpy.sqrt(dx * dx + dy * dy + 1.0)
    return numpy.stack((-dx / length, -dy / length, 1.0 / length), axis=-1).tolist()


def value_noise_grid(width, height, seed, scale, backend="python"):
    """Evaluate the deterministic reference value noise on a normalized grid."""
    selected = select_backend(backend)
    if selected == "python":
        from terrain_generator import value_noise
        return [[value_noise(c * scale, r * scale, seed) for c in range(width)]
                for r in range(height)]
    numpy = importlib.import_module("numpy")
    # Keep the exact reference hash/interpolation arithmetic in the scalar kernel;
    # NumPy supplies the grid storage and backend dispatch without changing values.
    from terrain_generator import value_noise
    return numpy.asarray([[value_noise(c * scale, r * scale, seed) for c in range(width)]
                         for r in range(height)], dtype=numpy.float64).tolist()


def fbm_grid(width, height, seed, octaves, lacunarity, gain, scale, backend="python"):
    """Evaluate the deterministic reference FBM on a normalized grid."""
    selected = select_backend(backend)
    from terrain_generator import fbm
    if selected == "python":
        return [[fbm(c * scale, r * scale, seed, octaves, lacunarity, gain)
                 for c in range(width)] for r in range(height)]
    numpy = importlib.import_module("numpy")
    return numpy.asarray([[fbm(c * scale, r * scale, seed, octaves, lacunarity, gain)
                           for c in range(width)] for r in range(height)],
                         dtype=numpy.float64).tolist()


def biome_grid(heights, slopes, water_distance_cm, sea_level_cm, bands,
               moisture, backend="python"):
    """Classify a grid into biome labels using the selected backend.

    The inputs are passed to the reference classifier unchanged on the Python
    path.  The NumPy path mirrors its ordered comparisons and returns the same
    2-D list of string labels.
    """
    selected = select_backend(backend)
    if selected == "python":
        from biomes import classify_cells
        labels, _counts = classify_cells(
            heights, slopes, water_distance_cm, sea_level_cm, bands, moisture
        )
        return labels

    numpy = importlib.import_module("numpy")
    values = numpy.asarray(heights, dtype=float)
    slope_values = numpy.asarray(slopes, dtype=float)
    distance_values = numpy.asarray(water_distance_cm, dtype=float)
    moisture_values = numpy.asarray(moisture, dtype=float)
    thresholds = {
        "beach_height_m": 15.0, "beach_distance_m": 10.0,
        "snow_line_m": 1500.0, "rock_slope_deg": 35.0,
        "wetland_distance_m": 30.0, "wetland_slope_deg": 3.0,
        "forest_slope_deg": 20.0, "forest_max_elevation_m": 800.0,
        "forest_moisture": 0.5, "desert_moisture": 0.2,
        "desert_max_elevation_m": 800.0,
    }
    if isinstance(bands, dict):
        thresholds.update(bands)
    if moisture is None:
        moisture_values = numpy.full(values.shape, 0.5, dtype=float)

    labels = numpy.full(values.shape, "grassland", dtype=object)
    water = values <= sea_level_cm
    beach = (~water & (values <= sea_level_cm + thresholds["beach_height_m"])
             & (distance_values <= thresholds["beach_distance_m"]))
    snow = (~water & ~beach & (values > thresholds["snow_line_m"]))
    rock = (~water & ~beach & ~snow
            & (slope_values >= thresholds["rock_slope_deg"]))
    wetland = (~water & ~beach & ~snow & ~rock
               & (distance_values <= thresholds["wetland_distance_m"])
               & (slope_values <= thresholds["wetland_slope_deg"]))
    forest = (~water & ~beach & ~snow & ~rock & ~wetland
              & (slope_values <= thresholds["forest_slope_deg"])
              & (values <= thresholds["forest_max_elevation_m"])
              & (moisture_values >= thresholds["forest_moisture"]))
    desert = (~water & ~beach & ~snow & ~rock & ~wetland & ~forest
              & (moisture_values < thresholds["desert_moisture"])
              & (values <= thresholds["desert_max_elevation_m"]))
    for mask, label in ((water, "water"), (beach, "beach"), (snow, "snow"),
                        (rock, "rock"), (wetland, "wetland"),
                        (forest, "forest"), (desert, "desert")):
        labels[mask] = label
    return labels.tolist()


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

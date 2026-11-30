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
    xs = numpy.arange(width, dtype=numpy.float64)[None, :] * scale
    ys = numpy.arange(height, dtype=numpy.float64)[:, None] * scale
    return _value_noise_numpy(xs, ys, seed, numpy).tolist()


def fbm_grid(width, height, seed, octaves, lacunarity, gain, scale, backend="python"):
    """Evaluate the deterministic reference FBM on a normalized grid."""
    selected = select_backend(backend)
    from terrain_generator import fbm
    if selected == "python":
        return [[fbm(c * scale, r * scale, seed, octaves, lacunarity, gain)
                 for c in range(width)] for r in range(height)]
    numpy = importlib.import_module("numpy")
    xs = numpy.arange(width, dtype=numpy.float64)[None, :] * scale
    ys = numpy.arange(height, dtype=numpy.float64)[:, None] * scale
    total = numpy.zeros((height, width), dtype=numpy.float64)
    amplitude_total = 0.0
    frequency, amplitude = 1.0, 1.0
    for octave in range(octaves):
        total += _value_noise_numpy(xs * frequency, ys * frequency,
                                    seed + octave * 0x51ED270B, numpy) * amplitude
        amplitude_total += amplitude
        frequency *= lacunarity
        amplitude *= gain
    return (total / amplitude_total).tolist()


def _fbm_grid_axes(width, height, seed, octaves, lacunarity, gain,
                   x_scale, y_scale, backend="python"):
    """Evaluate FBM with independent normalized X and Y scales."""
    selected = select_backend(backend)
    from terrain_generator import fbm
    if selected == "python":
        return [[fbm(c * x_scale, r * y_scale, seed, octaves, lacunarity, gain)
                 for c in range(width)] for r in range(height)]
    numpy = importlib.import_module("numpy")
    xs = numpy.arange(width, dtype=numpy.float64)[None, :] * x_scale
    ys = numpy.arange(height, dtype=numpy.float64)[:, None] * y_scale
    return _fbm_numpy_from_axes(xs, ys, seed, octaves, lacunarity, gain, numpy).tolist()


def anisotropic_fbm_grid(width, height, seed, octaves, lacunarity, gain,
                         x_scale, y_scale, backend="python"):
    """Evaluate FBM with separate X and Y coordinate scales."""
    return _fbm_grid_axes(width, height, seed, octaves, lacunarity, gain,
                          x_scale, y_scale, backend)


def stretched_fbm_grid(width, height, seed, octaves, lacunarity, gain,
                       scale, x_stretch, backend="python"):
    """Evaluate desert FBM with its X coordinate stretched."""
    y_scale = scale * (width - 1) / (height - 1)
    return _fbm_grid_axes(width, height, seed, octaves, lacunarity, gain,
                          scale * x_stretch, y_scale, backend)


def ridged_value_noise_grid(width, height, seed, octaves, frequency,
                            x_scale, y_scale, backend="python"):
    """Evaluate the cliffs ridged-value-noise formula on a grid."""
    selected = select_backend(backend)
    from terrain_generator import value_noise
    if selected == "python":
        result = []
        for r in range(height):
            row = []
            for c in range(width):
                ridged = 0.0
                frequency_step, amplitude, amplitude_total = 1.0, 1.0, 0.0
                for octave in range(octaves):
                    ridged += (1.0 - abs(value_noise(
                        c * x_scale * frequency * frequency_step,
                        r * y_scale * frequency * frequency_step,
                        seed + octave * 0x51ED270B))) * amplitude
                    amplitude_total += amplitude
                    frequency_step *= 2.0
                    amplitude *= 0.5
                row.append(ridged / amplitude_total * 2.0 - 1.0)
            result.append(row)
        return result
    numpy = importlib.import_module("numpy")
    xs = numpy.arange(width, dtype=numpy.float64)[None, :] * x_scale * frequency
    ys = numpy.arange(height, dtype=numpy.float64)[:, None] * y_scale * frequency
    return _ridged_numpy_from_axes(xs, ys, seed, octaves, numpy).tolist()


def terrain_noise_rows_numpy(width, height, seed, octaves, frequency,
                             row_start, row_stop, *, ridged=False, x_stretch=1.0):
    """Use the generator's normalized axes and global row indices, only for requested rows."""
    select_backend("numpy")
    numpy = importlib.import_module("numpy")
    xs = numpy.arange(width, dtype=numpy.float64)[None, :] * (1.0 / (width - 1)) * frequency
    ys = numpy.arange(row_start, row_stop, dtype=numpy.float64)[:, None] * (1.0 / (height - 1)) * frequency
    if ridged:
        return _ridged_numpy_from_axes(xs, ys, seed, octaves, numpy).tolist()
    return _fbm_numpy_from_axes(xs * x_stretch, ys, seed, octaves, 2.0, 0.5, numpy).tolist()


def _ridged_numpy_from_axes(xs, ys, seed, octaves, numpy):
    ridged = numpy.zeros((ys.shape[0], xs.shape[1]), dtype=numpy.float64)
    amplitude_total = 0.0
    frequency_step, amplitude = 1.0, 1.0
    for octave in range(octaves):
        ridged += (1.0 - numpy.abs(_value_noise_numpy(
            xs * frequency_step, ys * frequency_step,
            seed + octave * 0x51ED270B, numpy))) * amplitude
        amplitude_total += amplitude
        frequency_step *= 2.0
        amplitude *= 0.5
    return ridged / amplitude_total * 2.0 - 1.0


def _fbm_numpy_from_axes(xs, ys, seed, octaves, lacunarity, gain, numpy):
    total = numpy.zeros((ys.shape[0], xs.shape[1]), dtype=numpy.float64)
    amplitude_total = 0.0
    frequency, amplitude = 1.0, 1.0
    for octave in range(octaves):
        total += _value_noise_numpy(xs * frequency, ys * frequency,
                                    seed + octave * 0x51ED270B, numpy) * amplitude
        amplitude_total += amplitude
        frequency *= lacunarity
        amplitude *= gain
    return total / amplitude_total


def _value_noise_numpy(x, y, seed, numpy):
    seed &= 0xFFFFFFFF
    x0 = numpy.floor(x).astype(numpy.int64)
    y0 = numpy.floor(y).astype(numpy.int64)
    tx = x - x0
    ty = y - y0
    tx = tx * tx * (3.0 - 2.0 * tx)
    ty = ty * ty * (3.0 - 2.0 * ty)

    def hashed(ix, iy):
        mask = numpy.uint64(0xFFFFFFFF)
        ix = numpy.asarray(ix, dtype=numpy.uint64)
        iy = numpy.asarray(iy, dtype=numpy.uint64)
        seed_value = numpy.asarray(seed, dtype=numpy.uint64)
        value = (ix * numpy.uint64(0x9E3779B1) + iy * numpy.uint64(0x85EBCA77) + seed_value * numpy.uint64(0xC2B2AE3D)) & mask
        value = value ^ (value >> numpy.uint64(16))
        value = (value * numpy.uint64(0x7FEB352D)) & mask
        value = value ^ (value >> numpy.uint64(15))
        value = (value * numpy.uint64(0x846CA68B)) & mask
        value = value ^ (value >> numpy.uint64(16))
        return value.astype(numpy.float64) / 4294967295.0 * 2.0 - 1.0

    a, b = hashed(x0, y0), hashed(x0 + 1, y0)
    c, d = hashed(x0, y0 + 1), hashed(x0 + 1, y0 + 1)
    ab = a + (b - a) * tx
    cd = c + (d - c) * tx
    return ab + (cd - ab) * ty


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
    """Select an available numerical backend."""
    if requested not in {"auto", "python", "numpy", "scipy"}:
        raise ValueError("backend must be one of: auto, python, numpy, scipy")
    if requested == "python":
        return "python"
    if requested == "scipy":
        try:
            importlib.import_module("scipy")
        except ImportError:
            raise RuntimeError("SciPy backend requested, but scipy is not installed")
        return "scipy"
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

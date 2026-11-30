"""Deterministic, dependency-free parametric terrain generation."""
from __future__ import annotations

import math
from typing import Mapping

TERRAIN_DEFAULTS = {
    "plains": {"base_sample": 32768, "relief_samples": 1800, "frequency": 2.0, "octaves": 3},
    "hills": {"base_sample": 32768, "relief_samples": 9000, "frequency": 2.5, "octaves": 4},
    "mountains": {"base_sample": 32768, "relief_samples": 24000, "frequency": 2.0, "octaves": 5},
    "valley": {"base_sample": 35000, "relief_samples": 16000, "frequency": 1.5, "octaves": 4},
    "island": {"base_sample": 48000, "relief_samples": 12000, "frequency": 2.5, "octaves": 4,
               "island_radius_fraction": 0.42, "sea_level_sample": 22000},
    "seabed": {"base_sample": 18000, "relief_samples": 3500, "frequency": 1.25, "octaves": 3},
    "coast": {"base_sample": 22000, "relief_samples": 2500, "frequency": 1.5, "octaves": 3,
              "land_ramp_samples": 26000},
    "cliffs": {"base_sample": 36000, "relief_samples": 26000, "frequency": 2.0, "octaves": 5},
    "desert": {"base_sample": 33000, "relief_samples": 6500, "frequency": 2.0, "octaves": 4,
               "x_stretch": 0.28},
    "snow": {"base_sample": 52000, "relief_samples": 8500, "frequency": 7.0, "octaves": 4},
    "volcano": {"base_sample": 18000, "relief_samples": 0, "frequency": 1.0, "octaves": 1,
                "cone_samples": 39000, "crater_samples": 12000, "crater_radius_fraction": 0.10},
    "archipelago": {"base_sample": 17000, "relief_samples": 2500, "frequency": 1.5, "octaves": 3,
                     "island_count": 6, "island_height_samples": 31000, "island_radius_fraction": 0.16},
}


def _hash_lattice(x: int, y: int, seed: int) -> float:
    """Return a stable lattice value in [-1, 1] using fixed integer mixing."""
    value = (x * 0x9E3779B1 + y * 0x85EBCA77 + seed * 0xC2B2AE3D) & 0xFFFFFFFF
    value ^= value >> 16
    value = (value * 0x7FEB352D) & 0xFFFFFFFF
    value ^= value >> 15
    value = (value * 0x846CA68B) & 0xFFFFFFFF
    value ^= value >> 16
    return (value / 4294967295.0) * 2.0 - 1.0


def _smooth(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def value_noise(x: float, y: float, seed: int) -> float:
    """Smoothly interpolated 2D value noise."""
    x0, y0 = math.floor(x), math.floor(y)
    tx, ty = _smooth(x - x0), _smooth(y - y0)
    a = _hash_lattice(x0, y0, seed)
    b = _hash_lattice(x0 + 1, y0, seed)
    c = _hash_lattice(x0, y0 + 1, seed)
    d = _hash_lattice(x0 + 1, y0 + 1, seed)
    return (a + (b - a) * tx) + ((c + (d - c) * tx) - (a + (b - a) * tx)) * ty


def fbm(x: float, y: float, seed: int, octaves: int, lacunarity: float = 2.0,
        gain: float = 0.5) -> float:
    """Fractal Brownian motion built from value noise."""
    total = amplitude_total = 0.0
    frequency, amplitude = 1.0, 1.0
    for octave in range(octaves):
        total += value_noise(x * frequency, y * frequency, seed + octave * 0x51ED270B) * amplitude
        amplitude_total += amplitude
        frequency *= lacunarity
        amplitude *= gain
    return total / amplitude_total


def _validate_generation(width: int, height: int, seed: int, terrain: str) -> None:
    if not isinstance(width, int) or isinstance(width, bool) or not 2 <= width <= 4096:
        raise ValueError("width must be an integer between 2 and 4096")
    if not isinstance(height, int) or isinstance(height, bool) or not 2 <= height <= 4096:
        raise ValueError("height must be an integer between 2 and 4096")
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("seed must be an integer")
    if terrain not in TERRAIN_DEFAULTS:
        raise ValueError(f"unknown terrain: {terrain}")
def _generate_cell(x, y, seed, terrain, effective):
    base, relief = float(effective["base_sample"]), float(effective["relief_samples"])
    frequency, octaves = float(effective["frequency"]), int(effective["octaves"])
    noise = fbm(x * frequency, y * frequency, seed, octaves)
    sample = base + noise * relief
    if terrain == "valley": sample = base + (abs(noise) * 2.0 - 1.0) * relief
    elif terrain == "island":
        radius = float(effective["island_radius_fraction"]); distance = math.hypot(x - .5, y - .5) / math.sqrt(.5 ** 2 + .5 ** 2)
        falloff = max(0.0, 1.0 - distance / radius); sea = float(effective.get("sea_level_sample", 22000))
        sample = sea - relief * .25 + (base - sea + noise * relief) * falloff
    elif terrain == "coast": sample = base + noise * relief + x * float(effective["land_ramp_samples"])
    elif terrain == "cliffs":
        ridged = 0.0; frequency_step, amplitude, amplitude_total = 1.0, 1.0, 0.0
        for octave in range(octaves):
            ridged += (1.0 - abs(value_noise(x * frequency * frequency_step, y * frequency * frequency_step, seed + octave * 0x51ED270B))) * amplitude
            amplitude_total += amplitude; frequency_step *= 2.0; amplitude *= .5
        sample = base + (ridged / amplitude_total * 2.0 - 1.0) * relief
    elif terrain == "desert": sample = base + fbm(x * frequency * float(effective["x_stretch"]), y * frequency, seed, octaves) * relief
    elif terrain == "volcano":
        distance = math.hypot(x - .5, y - .5) / math.sqrt(.5 ** 2 + .5 ** 2)
        cone = max(0.0, 1.0 - distance) * float(effective["cone_samples"]); crater_radius = float(effective["crater_radius_fraction"])
        crater = max(0.0, 1.0 - distance / crater_radius) ** 2 * float(effective["crater_samples"]); sample = base + cone - crater
    elif terrain == "archipelago":
        for island in range(int(effective["island_count"])):
            cx = (_hash_lattice(island, 17, seed) + 1.0) * .5; cy = (_hash_lattice(island, 41, seed) + 1.0) * .5
            radius = float(effective["island_radius_fraction"]); distance = math.hypot(x - cx, y - cy)
            sample += max(0.0, 1.0 - distance / radius) ** 2 * float(effective["island_height_samples"])
    return max(0, min(65535, int(round(sample))))


def generate_rows(width: int, height: int, seed: int, terrain: str, params, row_start: int, row_stop: int,
                  noise_backend: str = "python"):
    _validate_generation(width, height, seed, terrain)
    if not isinstance(row_start, int) or not isinstance(row_stop, int) or not 0 <= row_start <= row_stop <= height:
        raise ValueError("row range must be within image height")
    effective = dict(TERRAIN_DEFAULTS[terrain])
    if params is not None:
        effective.update(params)
    base, relief = float(effective["base_sample"]), float(effective["relief_samples"])
    frequency, octaves = float(effective["frequency"]), int(effective["octaves"])
    width_scale = 1.0 / (width - 1)
    height_scale = 1.0 / (height - 1)
    # The NumPy grid helpers currently accept one scalar coordinate scale.
    # The reference uses independent normalized X/Y scales, so routing is
    # exact only for square grids and ordinary FBM terrains.  Cliffs and
    # desert intentionally remain on the reference path (see task report).
    routed = (noise_backend == "numpy" and width == height
              and terrain not in {"cliffs", "desert", "volcano", "archipelago"})
    noise_grid = None
    if routed:
        from backend import fbm_grid
        noise_grid = fbm_grid(width, height, seed, octaves, 2.0, 0.5,
                              frequency / (width - 1), backend="numpy")
    result = []
    for row in range(row_start, row_stop):
        y = row * height_scale
        if noise_grid is None:
            output_row = [_generate_cell(column * width_scale, y, seed, terrain, effective) for column in range(width)]
        else:
            output_row = []
            for column in range(width):
                x = column * width_scale
                noise = noise_grid[row][column]
                sample = base + noise * relief
                if terrain == "valley":
                    sample = base + (abs(noise) * 2.0 - 1.0) * relief
                elif terrain == "island":
                    radius = float(effective["island_radius_fraction"])
                    distance = math.hypot(x - .5, y - .5) / math.sqrt(.5 ** 2 + .5 ** 2)
                    falloff = max(0.0, 1.0 - distance / radius)
                    sea = float(effective.get("sea_level_sample", 22000))
                    sample = sea - relief * .25 + (base - sea + noise * relief) * falloff
                elif terrain == "coast":
                    sample = base + noise * relief + x * float(effective["land_ramp_samples"])
                output_row.append(max(0, min(65535, int(round(sample)))))
        result.append(output_row)
    return result


def generate_heightmap(width, height, seed, terrain, params=None, noise_backend="python"):
    return generate_rows(width, height, seed, terrain, params, 0, height, noise_backend)


def tile_rows(width, height, seed, terrain, params, tile_height, noise_backend="python"):
    if not isinstance(tile_height, int) or tile_height < 1:
        raise ValueError("tile_height must be a positive integer")
    for row_start in range(0, height, tile_height):
        yield generate_rows(width, height, seed, terrain, params, row_start, min(height, row_start + tile_height), noise_backend)

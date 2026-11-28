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


def generate_heightmap(width: int, height: int, seed: int, terrain: str,
                       params: Mapping[str, object] | None = None) -> list[list[int]]:
    if not isinstance(width, int) or isinstance(width, bool) or not 2 <= width <= 4096:
        raise ValueError("width must be an integer between 2 and 4096")
    if not isinstance(height, int) or isinstance(height, bool) or not 2 <= height <= 4096:
        raise ValueError("height must be an integer between 2 and 4096")
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("seed must be an integer")
    if terrain not in TERRAIN_DEFAULTS:
        raise ValueError(f"unknown terrain: {terrain}")
    effective = dict(TERRAIN_DEFAULTS[terrain])
    if params is not None:
        effective.update(params)
    base, relief = float(effective["base_sample"]), float(effective["relief_samples"])
    frequency, octaves = float(effective["frequency"]), int(effective["octaves"])
    result = []
    for row in range(height):
        y = row / (height - 1)
        output_row = []
        for column in range(width):
            x = column / (width - 1)
            noise = fbm(x * frequency, y * frequency, seed, octaves)
            sample = base + noise * relief
            if terrain == "valley":
                sample = base + (abs(noise) * 2.0 - 1.0) * relief
            elif terrain == "island":
                radius = float(effective["island_radius_fraction"])
                distance = math.hypot(x - 0.5, y - 0.5) / math.sqrt(0.5 ** 2 + 0.5 ** 2)
                falloff = max(0.0, 1.0 - distance / radius)
                sea = float(effective.get("sea_level_sample", 22000))
                sample = sea - relief * 0.25 + (base - sea + noise * relief) * falloff
            output_row.append(max(0, min(65535, int(round(sample)))))
        result.append(output_row)
    return result

import pytest

from terrain_material import (
    LayerRule,
    biome_weight,
    height_band_weight,
    layer_weights,
    slope_band_weight,
)


def test_band_endpoints_and_feather_midpoints():
    assert height_band_weight(0, 0, 10, 2) == 1.0
    assert height_band_weight(-2, 0, 10, 2) == 0.0
    assert height_band_weight(-1, 0, 10, 2) == 0.5
    assert height_band_weight(11, 0, 10, 2) == 0.5
    assert height_band_weight(12, 0, 10, 2) == 0.0
    assert slope_band_weight(5, 5, 15, 4) == 1.0
    assert slope_band_weight(3, 5, 15, 4) == 0.5


def test_invalid_ranges_raise():
    with pytest.raises(ValueError): height_band_weight(1, 0, 1, -1)
    with pytest.raises(ValueError): slope_band_weight(1, 2, 1, 0)


def test_biome_match_and_mismatch():
    assert biome_weight("forest", "forest") == 1.0
    assert biome_weight("forest", "rock") == 0.0


def _rules():
    return [
        LayerRule("base", -100, 100, allowed_biomes=frozenset({"grassland"})),
        LayerRule("rock", -100, 100, allowed_biomes=frozenset({"rock"}), excluded_water=True),
    ]


def test_water_exclusion_normalisation_and_fallback():
    result = layer_weights([[0, 0]], [[0, 0]], [["rock", "unknown"]], [[True, False]], _rules())
    assert result["rock"][0][0] == 0.0
    assert result["base"][0][0] == 1.0
    assert result["base"][0][1] == 1.0
    for col in range(2):
        assert abs(sum(result[name][0][col] for name in result) - 1.0) <= 1e-12


def test_shape_mismatch_and_determinism():
    with pytest.raises(ValueError):
        layer_weights([[0]], [[0, 0]], [["grassland"]], [[False]], _rules())
    args = ([[0, 1]], [[0, 1]], [["grassland", "rock"]], [[False, False]], _rules())
    assert layer_weights(*args) == layer_weights(*args)

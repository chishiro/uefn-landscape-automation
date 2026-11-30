import math
import sys
import warnings
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from backend import fbm_grid, value_noise_grid
from shore_distance import euclidean_distance_to_land_scipy
from terrain_generator import fbm, value_noise


LAND = [[False, False], [False, True]]


@pytest.mark.parametrize("spacing_x, spacing_y", [(0.0, 1.0), (1.0, 0.0),
                                                   (-1.0, 1.0), (1.0, -1.0)])
def test_scipy_distance_rejects_non_positive_spacing(spacing_x, spacing_y):
    with pytest.raises(ValueError):
        euclidean_distance_to_land_scipy(LAND, spacing_x, spacing_y)


def test_scipy_distance_rejects_nan_spacing():
    with pytest.raises(ValueError):
        euclidean_distance_to_land_scipy(LAND, math.nan, 1.0)
    with pytest.raises(ValueError):
        euclidean_distance_to_land_scipy(LAND, 1.0, math.nan)


@pytest.mark.parametrize("seed", [2**40 + 7, -3])
def test_python_noise_large_integer_seeds_are_finite(seed):
    assert math.isfinite(value_noise(0.25, 0.75, seed))
    assert math.isfinite(fbm(0.25, 0.75, seed, 3))


@pytest.mark.parametrize("seed", [2**40 + 7, -3])
def test_numpy_noise_seed_parity_without_overflow_warnings(seed):
    numpy = pytest.importorskip("numpy")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        actual_noise = value_noise_grid(3, 2, seed, 0.5, backend="numpy")
        actual_fbm = fbm_grid(3, 2, seed, 3, 2.0, 0.5, 0.5, backend="numpy")
    assert not [warning for warning in caught if issubclass(warning.category, RuntimeWarning)]
    expected_noise = value_noise_grid(3, 2, seed, 0.5, backend="python")
    expected_fbm = fbm_grid(3, 2, seed, 3, 2.0, 0.5, 0.5, backend="python")
    assert numpy.asarray(actual_noise).ravel().tolist() == pytest.approx(
        numpy.asarray(expected_noise).ravel().tolist(), abs=1e-9)
    assert numpy.asarray(actual_fbm).ravel().tolist() == pytest.approx(
        numpy.asarray(expected_fbm).ravel().tolist(), abs=1e-9)

import random

import pytest

from shore_distance import euclidean_distance_to_land, euclidean_distance_to_land_fast, euclidean_distance_to_land_scipy


def _fixture(rows, cols, seed):
    rng = random.Random(seed)
    mask = [[rng.random() < 0.2 for _ in range(cols)] for _ in range(rows)]
    mask[0][0] = True
    return mask


def _flat(grid):
    return [float(v) for row in grid for v in row]


def test_fast_matches_reference_65x65():
    land = _fixture(65, 65, 24)
    assert euclidean_distance_to_land_fast(land, 1.25, 2.0) == euclidean_distance_to_land(land, 1.25, 2.0)


def test_fast_matches_reference_no_water():
    land = [[True] * 9 for _ in range(7)]
    assert euclidean_distance_to_land_fast(land, 1.0, 1.5) == euclidean_distance_to_land(land, 1.0, 1.5)


@pytest.mark.parametrize("size", [65, 257])
def test_scipy_matches_reference_anisotropic(size):
    pytest.importorskip("scipy")
    land = _fixture(size, size, 24)
    actual = euclidean_distance_to_land_scipy(land, 1.25, 2.0)
    expected = euclidean_distance_to_land(land, 1.25, 2.0)
    assert _flat(actual) == pytest.approx(_flat(expected), abs=1e-9)


def test_scipy_edge_cases():
    pytest.importorskip("scipy")
    with pytest.raises(ValueError):
        euclidean_distance_to_land_scipy([[False] * 3 for _ in range(3)], 1.25, 2.0)
    assert euclidean_distance_to_land_scipy([[True] * 3 for _ in range(3)], 1.25, 2.0) == [[0.0] * 3 for _ in range(3)]

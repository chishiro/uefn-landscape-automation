import random

from shore_distance import euclidean_distance_to_land, euclidean_distance_to_land_fast


def _fixture(rows, cols, seed):
    rng = random.Random(seed)
    mask = [[rng.random() < 0.2 for _ in range(cols)] for _ in range(rows)]
    mask[0][0] = True
    return mask


def test_fast_matches_reference_65x65():
    land = _fixture(65, 65, 24)
    assert euclidean_distance_to_land_fast(land, 1.25, 2.0) == euclidean_distance_to_land(land, 1.25, 2.0)


def test_fast_matches_reference_no_water():
    land = [[True] * 9 for _ in range(7)]
    assert euclidean_distance_to_land_fast(land, 1.0, 1.5) == euclidean_distance_to_land(land, 1.0, 1.5)

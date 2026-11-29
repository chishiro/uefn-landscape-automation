import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from features import Feature, FeatureSet, apply_features
from world_model import Frame


FRAME = Frame((-1000, -500), 100)


def _base():
    return [[1000] * 21 for _ in range(11)]


def _ridge(extra=None):
    return Feature("ridge", "ridge", (0, 0), 200, 100, extra=extra)


def test_linear_ridge_follows_segment_and_radius():
    result = apply_features(_base(), FeatureSet([_ridge({"ridge_start_cm": [-500, 0], "ridge_end_cm": [500, 0]})]), FRAME, 100)
    assert result[5][10] == 1100
    assert 1000 < result[6][10] < 1100
    assert result[8][10] == 1000


def test_linear_ridge_uses_endpoint_distance_beyond_segment():
    result = apply_features(_base(), FeatureSet([_ridge({"ridge_start_cm": [-500, 0], "ridge_end_cm": [500, 0]})]), FRAME, 100)
    assert result[5][4] == result[5][16]


def test_linear_ridge_never_lowers_cells():
    base = [[1000 + row * 21 + column for column in range(21)] for row in range(11)]
    result = apply_features(base, FeatureSet([_ridge({"ridge_start_cm": [-500, 0], "ridge_end_cm": [500, 0]})]), FRAME, 100)
    assert all(result[row][column] >= base[row][column] for row in range(11) for column in range(21))


def test_zero_length_ridge_matches_radial_ridge():
    extra = {"ridge_start_cm": [0, 0], "ridge_end_cm": [0, 0]}
    ridge = apply_features(_base(), FeatureSet([_ridge(extra)]), FRAME, 100)
    radial = apply_features(_base(), FeatureSet([_ridge()]), FRAME, 100)
    assert ridge == radial


def test_ridge_without_endpoints_matches_previous_radial_formula():
    base = _base()
    feature = _ridge()
    result = apply_features(base, FeatureSet([feature]), FRAME, 100)
    expected = [row[:] for row in base]
    for row in range(len(base)):
        for column in range(len(base[0])):
            x, y = FRAME.local_to_world(column, row)
            distance = math.hypot(x, y)
            if distance <= feature.radius_cm:
                t = min(1.0, distance / feature.radius_cm)
                falloff = 1.0 - (t * t * (3.0 - 2.0 * t))
                expected[row][column] = int(round(base[row][column] + feature.amount_samples * falloff))
    assert result == expected


def test_linear_ridge_window_matches_full_inside_window():
    base = _base()
    features = FeatureSet([_ridge({"ridge_start_cm": [-500, 0], "ridge_end_cm": [500, 0]})])
    full = apply_features(base, features, FRAME, 100)
    window = (3, 7, 7, 13)
    local = apply_features(base, features, FRAME, 100, window=window, stats={})
    for row in range(len(base)):
        for column in range(len(base[0])):
            assert local[row][column] == (full[row][column] if 3 <= row <= 7 and 7 <= column <= 13 else base[row][column])

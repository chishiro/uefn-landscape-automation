import sys
sys.path.insert(0, "src")
import pytest
from biomes import classify_cells, slope_deg, water_distance_m

def test_classification_rules():
    labels, _ = classify_cells([[500, 0, 1600, 100]], [[0, 0, 0, 40]], [[100, 100, 100, 100]], 0, {})
    assert labels[0] == ["forest", "water", "snow", "rock"]
    labels, _ = classify_cells([[20]], [[0]], [[5]], 0, {})
    assert labels[0][0] == "wetland"

def test_distance_matches_brute_force():
    mask = [[False, True, False], [False, False, False], [True, False, False]]
    result = water_distance_m(mask, (2, 3))
    for r in range(3):
        for c in range(3):
            expected = min(((r-r0)*3)**2 + ((c-c0)*2)**2 for r0 in range(3) for c0 in range(3) if mask[r0][c0]) ** 0.5
            assert result[r][c] == pytest.approx(expected)

def test_slope_flat_and_ramp():
    assert slope_deg([[1, 1], [1, 1]], 1) == [[0.0, 0.0], [0.0, 0.0]]
    assert slope_deg([[0, 1, 2], [0, 1, 2]], 1)[0][1] == pytest.approx(45, abs=0.1)

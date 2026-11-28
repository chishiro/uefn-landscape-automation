import sys
sys.path.insert(0, "src")
import pytest
from erosion import thermal_erosion

def test_erosion_copy_zero_and_mass():
    samples = [[0, 100, 0], [0, 1000, 0], [0, 0, 0]]
    original = [row[:] for row in samples]
    assert thermal_erosion(samples, 100, 20, 0, .2) == samples
    result = thermal_erosion(samples, 100, 5, 5, .2)
    assert samples == original and abs(sum(map(sum, result)) - sum(map(sum, samples))) <= 9

@pytest.mark.parametrize("args", [(100, 4, 1, .1), (100, 81, 1, .1), (100, 20, 201, .1), (100, 20, 1, .6)])
def test_invalid_parameters(args):
    with pytest.raises(ValueError): thermal_erosion([[1]], *args)

import math

import pytest

from backend import height_cm_grid, slope_degrees_grid
from biomes import slope_deg
from coords import sample_to_cm


def _samples(size):
    return [[32768 + ((r * 37 + c * 19 + r * c) % 2001) - 1000
             for c in range(size)] for r in range(size)]


def _heights(size):
    return [[math.sin(r / 17.0) * 30.0 + math.cos(c / 13.0) * 20.0 + r * c / 1000.0
             for c in range(size)] for r in range(size)]


def _flat_floats(grid):
    return [float(value) for row in grid for value in row]


def test_python_height_matches_reference_on_65x65():
    samples = _samples(65)
    expected = [[sample_to_cm(value, 125.0, 400.0) for value in row]
                for row in samples]
    assert height_cm_grid(samples, 125.0, 400.0, "python") == expected


def test_python_slope_matches_reference_on_65x65():
    heights = _heights(65)
    assert slope_degrees_grid(heights, 100.0, "python") == slope_deg(heights, 100.0)


@pytest.mark.parametrize("size", [65, 257])
def test_numpy_height_matches_python_including_boundaries(size):
    pytest.importorskip("numpy")
    samples = _samples(size)
    python = height_cm_grid(samples, 125.0, 400.0, "python")
    vector = height_cm_grid(samples, 125.0, 400.0, "numpy")
    assert _flat_floats(vector) == pytest.approx(_flat_floats(python), abs=1e-9)


@pytest.mark.parametrize("size", [65, 257])
def test_numpy_slope_matches_python_including_boundaries(size):
    pytest.importorskip("numpy")
    heights = _heights(size)
    python = slope_degrees_grid(heights, (100.0, 125.0), "python")
    vector = slope_degrees_grid(heights, (100.0, 125.0), "numpy")
    assert _flat_floats(vector) == pytest.approx(_flat_floats(python), abs=1e-6)


def test_explicit_numpy_without_numpy_raises_runtime_error(monkeypatch):
    import backend

    original = backend.importlib.import_module

    def fail_numpy(name):
        if name == "numpy":
            raise ImportError("test: numpy unavailable")
        return original(name)

    monkeypatch.setattr(backend.importlib, "import_module", fail_numpy)
    with pytest.raises(RuntimeError, match="NumPy backend requested"):
        height_cm_grid([[32768]], 0, 100, "numpy")

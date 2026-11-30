import sys

import pytest

from terrain_generator import generate_heightmap


def test_default_noise_backend_matches_explicit_python():
    args = (9, 9, 17, "hills")
    assert generate_heightmap(*args) == generate_heightmap(*args, noise_backend="python")


def test_numpy_noise_backend_requires_numpy(monkeypatch):
    monkeypatch.setitem(sys.modules, "numpy", None)
    with pytest.raises(RuntimeError, match="NumPy backend requested, but numpy is not installed"):
        generate_heightmap(5, 5, 1, "hills", noise_backend="numpy")


def test_numpy_noise_backend_matches_python_after_quantisation():
    pytest.importorskip("numpy")
    args = (9, 9, 17, "hills")
    assert generate_heightmap(*args, noise_backend="numpy") == generate_heightmap(*args, noise_backend="python")

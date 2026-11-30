import backend
import pytest
from terrain_generator import generate_heightmap


def test_default_backend_is_exactly_python():
    args = (5, 5, 23, "hills")
    assert generate_heightmap(*args) == generate_heightmap(*args, noise_backend="python")


def test_numpy_square_fbm_matches_python_after_quantisation():
    numpy = pytest.importorskip("numpy")
    assert numpy is not None
    args = (5, 5, 23, "hills")
    assert generate_heightmap(*args, noise_backend="numpy") == generate_heightmap(
        *args, noise_backend="python"
    )


def test_blocked_paths_do_not_select_numpy_fbm_grid(monkeypatch):
    pytest.importorskip("numpy")
    def unexpected_numpy_call(*args, **kwargs):
        raise AssertionError("blocked path selected fbm_grid")

    monkeypatch.setattr(backend, "fbm_grid", unexpected_numpy_call)
    for terrain, width, height in (("cliffs", 5, 5), ("desert", 5, 5), ("hills", 6, 5)):
        args = (width, height, 23, terrain)
        assert generate_heightmap(*args, noise_backend="numpy") == generate_heightmap(
            *args, noise_backend="python"
        )

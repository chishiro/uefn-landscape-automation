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


@pytest.mark.parametrize("terrain", ["cliffs", "desert"])
def test_specialized_numpy_generation_does_not_call_scalar_noise(monkeypatch, terrain):
    pytest.importorskip("numpy")
    import terrain_generator
    expected = generate_heightmap(65, 33, 19, terrain, noise_backend="python")

    def unexpected_scalar_call(*args, **kwargs):
        raise AssertionError("NumPy path called scalar noise")

    monkeypatch.setattr(terrain_generator, "fbm", unexpected_scalar_call)
    monkeypatch.setattr(terrain_generator, "value_noise", unexpected_scalar_call)
    assert generate_heightmap(65, 33, 19, terrain, noise_backend="numpy") == expected

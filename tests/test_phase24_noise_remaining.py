import pytest

from terrain_generator import generate_heightmap


@pytest.mark.parametrize("terrain", ["cliffs", "desert"])
def test_python_default_is_exact_for_remaining_special_paths(terrain):
    assert generate_heightmap(7, 5, 19, terrain) == generate_heightmap(7, 5, 19, terrain, noise_backend="python")


def test_python_default_is_exact_for_non_square_grid():
    assert generate_heightmap(7, 5, 19, "hills") == generate_heightmap(7, 5, 19, "hills", noise_backend="python")


@pytest.mark.parametrize("terrain", ["cliffs", "desert"])
def test_blocked_special_paths_stay_on_python(monkeypatch, terrain):
    import terrain_generator

    calls = []
    original = terrain_generator._generate_cell

    def record(*args):
        calls.append(args)
        return original(*args)

    monkeypatch.setattr(terrain_generator, "_generate_cell", record)
    generate_heightmap(7, 5, 19, terrain, noise_backend="numpy")
    assert calls


def test_non_square_path_stays_on_python(monkeypatch):
    import terrain_generator

    calls = []
    original = terrain_generator._generate_cell

    def record(*args):
        calls.append(args)
        return original(*args)

    monkeypatch.setattr(terrain_generator, "_generate_cell", record)
    generate_heightmap(7, 5, 19, "hills", noise_backend="numpy")
    assert calls


def test_numpy_parity_after_quantisation_for_routed_square_path():
    numpy = pytest.importorskip("numpy")
    assert numpy is not None
    assert generate_heightmap(6, 6, 19, "hills", noise_backend="numpy") == generate_heightmap(6, 6, 19, "hills")

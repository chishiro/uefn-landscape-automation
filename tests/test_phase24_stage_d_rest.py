import math
import pytest

from backend import biome_grid, fbm_grid, normals_grid, value_noise_grid
from biomes import classify_cells
from terrain_generator import fbm, value_noise


def _heights(size):
    return [[math.sin(r / 17.0) * 30 + math.cos(c / 13.0) * 20 + r * c / 1000
             for c in range(size)] for r in range(size)]


def _flat(value):
    if isinstance(value, (list, tuple)):
        return [x for item in value for x in _flat(item)]
    return [float(value)]


def test_python_normals_matches_reference_formula():
    heights = _heights(65)
    expected = []
    for r in range(65):
        row = []
        for c in range(65):
            dx = (heights[r][min(64, c + 1)] - heights[r][max(0, c - 1)]) / 200
            dy = (heights[min(64, r + 1)][c] - heights[max(0, r - 1)][c]) / 250
            n = math.sqrt(dx * dx + dy * dy + 1)
            row.append((-dx / n, -dy / n, 1 / n))
        expected.append(row)
    assert normals_grid(heights, (100, 125), "python") == expected


@pytest.mark.parametrize("size", [65, 257])
def test_noise_python_matches_reference(size):
    assert value_noise_grid(size, size, 7, 0.03125, "python") == [[value_noise(c * .03125, r * .03125, 7) for c in range(size)] for r in range(size)]
    assert fbm_grid(size, size, 7, 4, 2.0, .5, .03125, "python") == [[fbm(c * .03125, r * .03125, 7, 4, 2.0, .5) for c in range(size)] for r in range(size)]


@pytest.mark.parametrize("size", [65, 257])
@pytest.mark.parametrize("seed", [7, -19])
def test_numpy_parity(size, seed):
    pytest.importorskip("numpy")
    heights = _heights(size)
    assert _flat(normals_grid(heights, (100, 125), "numpy")) == pytest.approx(_flat(normals_grid(heights, (100, 125), "python")), abs=1e-9)
    assert _flat(value_noise_grid(size, size, seed, .03125, "numpy")) == pytest.approx(_flat(value_noise_grid(size, size, seed, .03125, "python")), abs=1e-9)
    assert _flat(fbm_grid(size, size, seed, 4, 2.0, .5, .03125, "numpy")) == pytest.approx(_flat(fbm_grid(size, size, seed, 4, 2.0, .5, .03125, "python")), abs=1e-9)


def test_explicit_numpy_without_numpy_raises(monkeypatch):
    import backend
    original = backend.importlib.import_module
    monkeypatch.setattr(backend.importlib, "import_module", lambda name: (_ for _ in ()).throw(ImportError("missing")) if name == "numpy" else original(name))
    with pytest.raises(RuntimeError):
        normals_grid([[1, 1], [1, 1]], 1, "numpy")


def _biome_fixture(size):
    heights = [[(r - size / 2) * 2.5 + (c % 11) for c in range(size)]
               for r in range(size)]
    slopes = [[(r * 7 + c * 3) % 45 for c in range(size)] for r in range(size)]
    distances = [[(r * 5 + c * 2) % 40 for c in range(size)] for r in range(size)]
    moisture = [[((r * 13 + c * 17) % 101) / 100 for c in range(size)]
                for r in range(size)]
    bands = {"beach_height_m": 12.0, "forest_max_elevation_m": 500.0}
    return heights, slopes, distances, 0.0, bands, moisture


def test_biome_python_matches_reference():
    inputs = _biome_fixture(65)
    expected, _counts = classify_cells(*inputs)
    assert biome_grid(*inputs, backend="python") == expected


@pytest.mark.parametrize("size", [65, 257])
def test_biome_numpy_parity(size):
    pytest.importorskip("numpy")
    inputs = _biome_fixture(size)
    assert [label for row in biome_grid(*inputs, backend="numpy") for label in row] == [
        label for row in biome_grid(*inputs, backend="python") for label in row
    ]


def test_biome_explicit_numpy_without_numpy_raises(monkeypatch):
    import backend
    original = backend.importlib.import_module
    monkeypatch.setattr(
        backend.importlib, "import_module",
        lambda name: (_ for _ in ()).throw(ImportError("missing"))
        if name == "numpy" else original(name),
    )
    with pytest.raises(RuntimeError):
        biome_grid(*_biome_fixture(2), backend="numpy")

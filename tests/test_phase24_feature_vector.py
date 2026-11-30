import pytest

from features import Feature, FeatureSet, apply_features
from world_model import Frame


def _samples(size):
    return [[32000 + ((r * 37 + c * 19 + r * c) % 2001) - 1000
             for c in range(size)] for r in range(size)]


def _features():
    return FeatureSet((
        Feature("mount", "mountain", (3200, 3000), 2100, 900),
        Feature("lake", "lake", (3200, 3000), 1700, 500),
        Feature("ridge", "ridge", (4200, 3500), 1900, 650,
                extra={"ridge_start_cm": [1800, 3500], "ridge_end_cm": [5600, 3500]}),
    ))


def test_default_backend_is_exact_python_reference():
    samples = _samples(65)
    frame = Frame((0, 0), 100.0)
    expected = apply_features(samples, _features(), frame, 100.0, backend="python")
    assert apply_features(samples, _features(), frame, 100.0) == expected


@pytest.mark.parametrize("size", [65, 257])
def test_numpy_backend_matches_python_in_order(size):
    pytest.importorskip("numpy")
    samples = _samples(size)
    frame = Frame((0, 0), 100.0)
    expected = apply_features(samples, _features(), frame, 100.0)
    actual = apply_features(samples, _features(), frame, 100.0, backend="numpy")
    assert [float(v) for row in actual for v in row] == pytest.approx(
        [float(v) for row in expected for v in row], abs=1e-9)


def test_numpy_backend_without_numpy_raises_runtime_error(monkeypatch):
    import backend
    original = backend.importlib.import_module

    def fail_numpy(name):
        if name == "numpy":
            raise ImportError("test: numpy unavailable")
        return original(name)

    monkeypatch.setattr(backend.importlib, "import_module", fail_numpy)
    with pytest.raises(RuntimeError, match="NumPy backend requested"):
        apply_features([[100]], FeatureSet(()), Frame((0, 0), 100), 100, backend="numpy")

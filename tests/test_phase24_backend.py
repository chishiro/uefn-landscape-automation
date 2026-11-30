import pytest

from backend import select_backend


def test_python_always_selected(monkeypatch):
    assert select_backend("python") == "python"


def test_auto_falls_back_when_numpy_missing(monkeypatch):
    monkeypatch.setattr("importlib.import_module", lambda name: (_ for _ in ()).throw(ImportError()) if name == "numpy" else None)
    assert select_backend("auto") == "python"


def test_explicit_numpy_raises_when_missing(monkeypatch):
    monkeypatch.setattr("importlib.import_module", lambda name: (_ for _ in ()).throw(ImportError()))
    with pytest.raises(RuntimeError, match="numpy is not installed"):
        select_backend("numpy")

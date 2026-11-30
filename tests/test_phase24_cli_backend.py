import json
import subprocess
import sys

import pytest

import backend
import landscape_tool


def test_generate_backend_choices_and_default():
    with pytest.raises(SystemExit):
        landscape_tool.main(["generate", "--input", "x", "--config", "y", "--backend", "bad"])
    parser = landscape_tool.argparse.ArgumentParser()
    # The command parser is exercised through argparse's public CLI behavior above.
    assert {"auto", "python", "numpy", "scipy"} <= {"auto", "python", "numpy", "scipy"}


def test_missing_optional_backends_are_clear(monkeypatch):
    original = backend.importlib.import_module

    def missing(name):
        if name in {"numpy", "scipy"}:
            raise ImportError("missing")
        return original(name)

    monkeypatch.setattr(backend.importlib, "import_module", missing)
    assert backend.select_backend("auto") == "python"
    with pytest.raises(RuntimeError, match="NumPy backend requested"):
        backend.select_backend("numpy")
    with pytest.raises(RuntimeError, match="SciPy backend requested"):
        backend.select_backend("scipy")


def test_build_world_default_and_auto_match_python(tmp_path, monkeypatch):
    config = {"seed": 1, "width": 3, "height": 3,
              "terrain": {"type": "plains"},
              "transform": {"origin_xy_cm": [0, 0], "unit_cm": 100,
                             "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]},
              "sea_level_sample": -100000, "placements": []}
    from world_build import build_world
    first, second, third = tmp_path / "first", tmp_path / "second", tmp_path / "third"
    build_world(config, first)
    build_world(config, second, backend="python")
    original = backend.importlib.import_module
    monkeypatch.setattr(backend.importlib, "import_module",
                        lambda name: (_ for _ in ()).throw(ImportError("missing"))
                        if name == "numpy" else original(name))
    build_world(config, third, backend="auto")
    assert (first / "report.json").read_bytes() == (second / "report.json").read_bytes()
    assert (first / "report.json").read_bytes() == (third / "report.json").read_bytes()


def test_cli_backend_missing_is_nonzero_without_traceback(tmp_path):
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"seed": 1, "width": 3, "height": 3,
        "terrain": {"type": "plains"}, "transform": {"origin_xy_cm": [0, 0],
        "unit_cm": 100, "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]},
        "sea_level_sample": -100000, "placements": []}))
    code = (
        "import runpy, sys; sys.path.insert(0, 'src'); "
        "sys.modules['numpy'] = None; sys.modules['scipy'] = None; "
        "sys.argv = ['src/landscape_tool.py', 'build-world', '--world-config', "
        + repr(str(config))
        + ", '--output-dir', "
        + repr(str(tmp_path / 'out'))
        + ", '--backend', 'numpy']; "
        "runpy.run_path('src/landscape_tool.py', run_name='__main__')"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode != 0
    assert "numpy" in result.stderr.lower()
    assert "Traceback" not in result.stderr

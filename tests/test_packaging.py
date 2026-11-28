from pathlib import Path
import tomllib


def test_all_src_modules_are_packaged():
    root = Path(__file__).parents[1]
    configured = set(tomllib.loads((root / "pyproject.toml").read_text())["tool"]["setuptools"]["py-modules"])
    source = {path.stem for path in (root / "src").glob("*.py")}
    assert source <= configured

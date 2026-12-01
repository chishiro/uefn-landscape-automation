import json
from pathlib import Path

from landscape_tool import main


ROOT = Path(__file__).parents[1]


def invoke(path, capsys):
    code = main(["validate-config", "--config", str(path)])
    return code, json.loads(capsys.readouterr().out)


def test_demo_config_valid(capsys):
    code, result = invoke(ROOT / "examples/demo_config.json", capsys)
    assert code == 0 and result == {"valid": True, "errors": []}


def test_missing_schema_version(capsys, tmp_path):
    data = json.loads((ROOT / "examples/demo_config.json").read_text())
    del data["schema_version"]
    path = tmp_path / "bad.json"; path.write_text(json.dumps(data))
    code, result = invoke(path, capsys)
    assert code == 1
    assert any(error["path"] == "schema_version" for error in result["errors"])


def test_two_independent_errors_are_reported(capsys, tmp_path):
    data = json.loads((ROOT / "examples/demo_config.json").read_text())
    del data["schema_version"]
    del data["ocean"]["sea_level_sample"]
    path = tmp_path / "bad.json"; path.write_text(json.dumps(data))
    code, result = invoke(path, capsys)
    paths = {error["path"] for error in result["errors"]}
    assert code == 1 and {"schema_version", "ocean.sea_level_sample"} <= paths


def test_non_object_root(capsys, tmp_path):
    path = tmp_path / "bad.json"; path.write_text("[]")
    code, result = invoke(path, capsys)
    assert code == 1 and result["errors"][0]["path"] == "config"

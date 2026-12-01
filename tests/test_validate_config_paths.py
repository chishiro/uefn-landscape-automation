import json
from pathlib import Path
from landscape_tool import validate_config_errors


def test_numeric_errors_have_exact_paths(tmp_path):
    data = json.loads((Path(__file__).parents[1] / "examples/demo_config.json").read_text())
    data["landscape"]["transform"]["scale_xyz_cm"][2] = "bad"
    data["operation"]["shore_full_depth_m"] = "bad"
    path = tmp_path / "bad.json"; path.write_text(json.dumps(data))
    paths = {item["path"] for item in validate_config_errors(path)}
    assert {"landscape.transform.scale_xyz_cm[2]", "operation.shore_full_depth_m"} <= paths

import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from landscape_tool import main
from world_build import build_world
from test_uefn_export import _config


def _run(args, capsys):
    code = main(args); output = capsys.readouterr()
    return code, json.loads(output.out)


def test_batch_matches_single_queries_and_continues_on_error(tmp_path, capsys):
    build = tmp_path / "build"; build_world(_config(), build)
    items = [{"op": "get_height", "x_cm": -1600, "y_cm": -1600},
             {"op": "find_nearest_object", "x_cm": 0, "y_cm": 0},
             {"op": "get_objects_in_bounds", "bounds": [-1600, -1600, 1600, 1600], "limit": 1}]
    path = tmp_path / "batch.json"; path.write_text(json.dumps(items))
    code, batch = _run(["query", "--build-dir", str(build), "--batch-file", str(path)], capsys)
    singles = []
    for item in items:
        arguments = ["query", "--build-dir", str(build), "--op", item["op"]]
        if "x_cm" in item:
            arguments += ["--x-cm", str(item["x_cm"]), "--y-cm", str(item["y_cm"])]
        else:
            arguments += ["--bounds=" + ",".join(map(str, item["bounds"]))]
        if "limit" in item:
            arguments += ["--limit", str(item["limit"])]
        singles.append(_run(arguments, capsys)[1])
    assert code == 0 and batch == singles
    bad = tmp_path / "bad.json"; bad.write_text(json.dumps([{"op": "bad"}, items[0]]))
    code, result = _run(["query", "--build-dir", str(build), "--batch-file", str(bad)], capsys)
    assert code == 1 and "error" in result[0] and "height_cm" in result[1]


def test_batch_and_op_refused(tmp_path, capsys):
    path = tmp_path / "batch.json"; path.write_text("[]")
    assert main(["query", "--build-dir", str(tmp_path), "--op", "get_height", "--batch-file", str(path)]) == 1
    assert "cannot be combined" in capsys.readouterr().err

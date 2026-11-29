import json

from heightmap_png import write_heightmap
from landscape_tool import main


# Captured from origin/main's default query path before adding --compact.
ORIGIN_MAIN_DEFAULT_GET_HEIGHT = '{"height_cm": 0.0, "schema_version": 1}\n'


def _build(tmp_path):
    build = tmp_path / "build"
    build.mkdir()
    write_heightmap(build / "heightmap.png", [[32768, 32768], [32768, 32768]])
    (build / "objects.json").write_text(
        '{"version":1,"frame":{"origin_xy_cm":[0,0],"unit_cm":100},"objects":[]}',
        encoding="utf-8")
    return build


def test_query_compact_json_preserves_default_output(tmp_path, capsys):
    build = _build(tmp_path)
    assert main(["query", "--build-dir", str(build), "--op", "get_height",
                 "--x-cm", "0", "--y-cm", "0"]) == 0
    default = capsys.readouterr().out
    assert default == ORIGIN_MAIN_DEFAULT_GET_HEIGHT

    assert main(["query", "--build-dir", str(build), "--op", "get_height",
                 "--x-cm", "0", "--y-cm", "0", "--compact"]) == 0
    compact = capsys.readouterr().out
    assert json.loads(default) == json.loads(compact)
    assert len(compact) < len(default)

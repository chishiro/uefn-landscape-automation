import hashlib

import pytest

from diff_preview import build_diff_preview
from preview3d import build_preview_html
from test_preview3d import _config
from world_build import build_world


def test_diff_preview_is_deterministic_and_conflicts_are_last():
    diff = {
        "removed": [{"x_cm": 10, "y_cm": 20, "stable_id": "gone"}],
        "added": [{"x_cm": 0, "y_cm": 0, "segment": "new"}],
        "updated": [{"x_cm": 20, "y_cm": 10, "stable_id": "moved"}],
        "conflicts": [{"x_cm": 5, "y_cm": 15, "stable_id": "manual", "reason": "user-owned"}],
    }
    expected = build_diff_preview(diff, 100, 80)
    assert expected == build_diff_preview(diff, 100, 80)
    assert [marker["category"] for marker in expected["markers"]] == ["added", "updated", "removed", "conflict"]
    assert [marker["colour"] for marker in expected["markers"]] == ["#55d68a", "#5aa9ff", "#ff6b6b", "#ffcf5a"]
    assert expected["markers"][-1]["reason"] == "user-owned"


def test_diff_preview_rejects_non_finite_positions():
    with pytest.raises(ValueError, match="finite"):
        build_diff_preview({"added": [{"x_cm": float("nan"), "y_cm": 0}]}, 10, 10)


def test_default_preview_output_hash_is_unchanged(tmp_path):
    build = tmp_path / "build"
    output = tmp_path / "preview.html"
    build_world(_config(), build)
    build_preview_html(build, output, 16, diff_overlay=None)
    assert hashlib.sha256(output.read_bytes()).hexdigest() == "1a30447526a7b44e81de1d0ccdef0cdbd9a71e7201e9f181f652773b6f4cf961"

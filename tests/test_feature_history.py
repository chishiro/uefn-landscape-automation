import json
import subprocess
import sys

import pytest

sys.path.insert(0, "src")
from feature_history import FeatureHistory
from features import Feature, FeatureSet


def _feature(kind="mountain", ident="a"):
    return Feature(ident, kind, (0, 0), 100, 10)


def test_apply_undo_redo_and_new_apply_clears_redo():
    h = FeatureHistory()
    before = h.current.to_dict()
    h.apply("add", _feature())
    assert h.undo().to_dict() == before
    assert h.redo().to_dict()["features"][0]["id"] == "a"
    h.undo(); h.apply("add", _feature(ident="b"))
    assert not h.can_redo


def test_empty_stacks_raise():
    h = FeatureHistory()
    with pytest.raises(ValueError): h.undo()
    with pytest.raises(ValueError): h.redo()


def test_patches_are_one_feature_and_round_trip():
    h = FeatureHistory(FeatureSet([_feature("ridge", "old")]))
    h.apply("move", "old", (2, 3))
    patch = h.to_dict()["undo"][0]
    assert set(patch) == {"operation", "before", "after"}
    assert len(patch["before"]) <= 8 and len(patch["after"]) <= 8
    restored = FeatureHistory.from_dict(h.to_dict())
    assert restored.to_dict() == h.to_dict()
    with pytest.raises(ValueError): FeatureHistory.from_dict({"schema_version": 99})


def test_cli_sequence_and_missing_id(tmp_path):
    features, history = tmp_path / "features.json", tmp_path / "history.json"
    base = [sys.executable, "src/landscape_tool.py", "edit-features", "--features", str(features), "--history", str(history)]
    feature = json.dumps({"id": "a", "kind": "mountain", "center_cm": [0, 0], "radius_cm": 100, "amount_samples": 10})
    for command in [["add", "--json", feature], ["move", "--id", "a", "--x-cm", "5", "--y-cm", "6"], ["undo"], ["redo"]]:
        assert subprocess.run(base + command, capture_output=True, text=True).returncode == 0
    shown = subprocess.run(base + ["show"], capture_output=True, text=True)
    assert shown.returncode == 0 and json.loads(shown.stdout)["features"]["features"][0]["center_cm"] == [5.0, 6.0]
    missing = subprocess.run(base + ["remove", "--id", "missing"], capture_output=True, text=True)
    assert missing.returncode == 1 and "error" in json.loads(missing.stdout)
    assert not list(tmp_path.glob(".*.tmp"))

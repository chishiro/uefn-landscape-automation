import json
import sys
from pathlib import Path
sys.path.insert(0, "src")

import pytest
from features import Feature, FeatureSet, apply_features
from world_model import Frame
from world_build import build_world


FRAME = Frame((0, 0), 100)


def test_mountain_and_lake_are_local_and_clamped():
    base = [[1000] * 5 for _ in range(5)]
    mountain = FeatureSet([Feature("m", "mountain", (200, 200), 100, 300)])
    raised = apply_features(base, mountain, FRAME, 100)
    assert raised[2][2] == 1300 and raised[0][0] == 1000
    lake = FeatureSet([Feature("l", "lake", (200, 200), 100, 3000)])
    lowered = apply_features(base, lake, FRAME, 100)
    assert lowered[2][2] == 0 and all(lowered[r][c] <= base[r][c] for r in range(5) for c in range(5))


def test_features_are_deterministic_non_mutating_and_local():
    base = [[1000] * 10 for _ in range(10)]
    features = FeatureSet([Feature("near", "mountain", (200, 200), 150, 100, seed=4), Feature("far", "ridge", (800, 800), 100, 100)])
    first = apply_features(base, features, FRAME, 100)
    assert first == apply_features(base, features, FRAME, 100) and base == [[1000] * 10 for _ in range(10)]
    changed = apply_features(base, features.modify("near", amount_samples=200), FRAME, 100)
    assert changed[8][8] == first[8][8]


def test_feature_set_operations_and_serialization():
    original = FeatureSet([Feature("one", "ridge", (0, 0), 100, 10)])
    assert original.add(Feature("two", "lake", (1, 1), 100, 10)) is not original
    assert original.move("one", (2, 2)).features[0].center_cm == (2.0, 2.0)
    assert original.resize("one", 200).features[0].radius_cm == 200
    assert original.modify("one", amount_samples=20).features[0].amount_samples == 20
    assert len(original.remove("one")) == 0 and len(original) == 1
    with pytest.raises(ValueError): original.add(Feature("one", "ridge", (0, 0), 100, 10))
    with pytest.raises(ValueError): original.remove("missing")
    with pytest.raises(ValueError): FeatureSet.from_dict({"schema_version": 99, "features": []})
    assert FeatureSet.from_dict(original.to_dict()).to_dict() == original.to_dict()


def test_build_world_feature_outputs_and_legacy_file_set(tmp_path):
    config = {"schema_version": 1, "seed": 3, "width": 65, "height": 65, "terrain": {"type": "mountains"},
              "transform": {"origin_xy_cm": [-3200, -3200], "unit_cm": 100, "location_z_cm": 0, "scale_xyz_cm": [100, 100, 100]},
              "sea_level_sample": -100000, "placements": []}
    plain = tmp_path / "plain"; build_world(config, plain)
    featured = dict(config, features={"schema_version": 1, "features": [{"id": "peak", "kind": "mountain", "center_cm": [0, 0], "radius_cm": 300, "amount_samples": 100}]})
    output = tmp_path / "featured"; report = build_world(featured, output)
    assert (output / "features.json").exists() and report["features"]["ids"] == ["peak"]
    assert {p.name for p in plain.iterdir()} | {"features.json"} == {p.name for p in output.iterdir()}

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from features import Feature, FeatureSet, apply_features
from world_model import Frame

FRAME = Frame((-200, -200), 100)


def test_ridge_with_positive_amount_only_raises_flat_base():
    base = [[1000] * 5 for _ in range(5)]
    result = apply_features(base, FeatureSet([Feature("r", "ridge", (0, 0), 200, 100)]), FRAME, 100)
    assert max(map(max, result)) > 1000
    assert min(map(min, result)) >= 1000


def test_lake_lowers_flat_base_to_flat_floor_and_preserves_outside():
    base = [[1000] * 5 for _ in range(5)]
    result = apply_features(base, FeatureSet([Feature("l", "lake", (0, 0), 150, 200)]), FRAME, 100)
    inside = [result[row][column] for row in range(5) for column in range(5)
              if ((column * 100 - 200) ** 2 + (row * 100 - 200) ** 2) ** 0.5 <= 150]
    assert inside and len(set(inside)) == 1 and inside[0] < 1000
    assert result[0][0] == 1000


def test_lake_and_mountain_changes_are_visible_and_not_cancelled():
    base = [[1000] * 5 for _ in range(5)]
    mountain = FeatureSet([Feature("m", "mountain", (0, 0), 150, 200)])
    both = FeatureSet([Feature("m", "mountain", (0, 0), 150, 200), Feature("l", "lake", (0, 0), 150, 50)])
    raised = apply_features(base, mountain, FRAME, 100)
    combined = apply_features(base, both, FRAME, 100)
    assert max(map(max, raised)) > 1000
    assert max(map(max, combined)) > 1000
    assert combined != raised


def test_benchmark_and_render_helpers_construct_a_lake():
    import benchmark_phase225
    import render_phase225_examples

    assert next(feature for feature in benchmark_phase225._features().features if feature.id == "lake").kind == "lake"
    assert next(feature for feature in render_phase225_examples._features().features if feature.id == "lake").kind == "lake"


def test_unknown_kind_is_rejected():
    with pytest.raises(ValueError, match="unknown feature kind"):
        Feature("bad", "volcano", (0, 0), 100, 10)

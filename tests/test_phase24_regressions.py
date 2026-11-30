import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

import agent_api
import batch_edit
from feature_regen import regenerate_full, regenerate_local
from features import Feature, FeatureSet
from world_model import Frame


def _grid(size=33):
    return [[32768] * size for _ in range(size)]


def _feature(fid, kind, center, radius=500, amount=100):
    return Feature(fid, kind, center, radius, amount, seed=3, extra={})


def test_a_order_full_and_local_regeneration_match_for_mountain_and_lake():
    base = _grid()
    frame = Frame((-1600, -1600), 100)
    mountain = _feature("mountain", "mountain", (0, 0), 300, 120)
    lake = _feature("lake", "lake", (0, 0), 300, 80)
    before = FeatureSet([lake, mountain])
    after = FeatureSet([mountain, lake])
    previous = regenerate_full(base, before, frame=frame, unit_cm=100)
    local = regenerate_local(base, before, after, frame=frame, unit_cm=100, previous=previous)
    full = regenerate_full(base, after, frame=frame, unit_cm=100)
    assert local == full, "mountain/lake order causes full/local regeneration mismatch"


def test_a_union_bounds_excludes_unchanged_features_and_includes_edits():
    unchanged = _feature("unchanged", "mountain", (5000, 5000), 100)
    old = _feature("changed", "mountain", (0, 0), 100)
    new = _feature("changed", "mountain", (1000, 0), 100)
    bounds = batch_edit._union_bounds(FeatureSet([unchanged, old]), FeatureSet([unchanged, new]), [])
    assert bounds == (-100, -100, 1100, 100), "unchanged feature expanded regeneration bounds"
    assert batch_edit._union_bounds(FeatureSet(), FeatureSet(), []) is None
    manual = {"shape": "raise", "centre_xy": [2000, 0], "radius_cm": 100, "amount_cm": 1}
    frame = Frame((-1600, -1600), 100)
    assert regenerate_local(_grid(), FeatureSet(), FeatureSet([new]), [manual], frame=frame,
                            unit_cm=100) == regenerate_full(_grid(), FeatureSet([new]), [manual], frame=frame,
                                                             unit_cm=100)


def test_a_copies_local_regeneration_at_most_one_full_array_copy():
    class CountingRow(list):
        copies = 0
        def __iter__(self):
            type(self).copies += 1
            return super().__iter__()

    class CountingGrid(list):
        pass

    CountingRow.copies = 0
    base = CountingGrid(CountingRow([32768] * 17) for _ in range(17))
    frame = Frame((-800, -800), 100)
    feature = _feature("peak", "mountain", (0, 0), 300)
    previous = regenerate_full(base, FeatureSet([feature]), frame=frame, unit_cm=100)
    regenerate_local(base, FeatureSet(), FeatureSet([feature]), frame=frame, unit_cm=100, previous=previous)
    assert CountingRow.copies <= 17, "local path copied the full array more than once"


def test_a_global_considered_objects_are_per_request(tmp_path):
    first = batch_edit._result(0, {"operations": []}, [], [], considered_objects=7)
    second = batch_edit._result(0, {"operations": []}, [], [])
    assert first["considered_objects"] == 7
    assert second["considered_objects"] == 0, "considered_objects leaked from a prior request"


def test_a_region_summary_visits_only_requested_region(monkeypatch):
    class Ground:
        def query(self, x, y):
            return type("Surface", (), {"height_cm": x + y, "normal": (0, 0, 1)})()

    class World:
        _samples = [[0] * 5 for _ in range(5)]
        frame = Frame((0, 0), 100)
        _ground = Ground()

    visited = []
    monkeypatch.setattr(agent_api, "_surface", lambda world, x, y: visited.append((x, y)) or world._ground.query(x, y))
    result = agent_api.get_region_summary(World(), [100, 100, 200, 200])
    assert result["sample_count"] == 4
    assert len(visited) == 4, "get_region_summary visited cells outside the requested region"

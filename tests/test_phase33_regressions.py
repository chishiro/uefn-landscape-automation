import json
import pytest

from infra_plan import Segment, apply_diff, segment_slope_ok
from pcg_plan import stable_id, PlanRequest, plan
from gameplay_checks import check_reachable, check_spawn_points, line_of_sight
from pcg_bridge import BridgeRegion, snapshot_from_grids, OwnershipTag
from pcg_presets import Preset, PresetLibrary, SeedPolicy
from asset_catalog import AssetCatalog, AssetEntry, CollisionShape, PlacementRule


def _pcg():
    region = BridgeRegion(0, 0, 1000, 1000)
    snap = snapshot_from_grids(2, 1, region, [[0, 0], [0, 0]], [[1, 1], [1, 1]], [["forest"] * 2] * 2, [[1000] * 2] * 2, 500)
    lib = PresetLibrary(); lib.add(Preset("p", "P", "", frozenset({"forest"}), (0, 10), 0, 10000, ("vegetation",), 1, SeedPolicy.FIXED, 2))
    cat = AssetCatalog(); cat.add(AssetEntry("a", "vegetation", "/a", (1, 1, 1), (0, 0, 0), CollisionShape.NONE, PlacementRule(0, 10, frozenset({"forest"}), 0)))
    return snap, lib, cat


def test_infra_apply_protects_unknown_and_manual_updates():
    with pytest.raises(ValueError): apply_diff({"s": {"segment_id": "s", "owner": "USER_MANUAL"}}, {"update": {"s": {"segment_id": "s"}}})
    with pytest.raises(ValueError): apply_diff({}, {"update": {"s": {"segment_id": "s", "owner": "NOT_REAL"}}})


def test_infra_samples_whole_segment():
    seg = Segment("s", "road", [(0, 0), (20, 20)], 1)
    assert not segment_slope_ok(seg, [[0, 0, 0], [0, 10, 0]], 10, 10, 5)


def test_pcg_zero_spacing_blocks_same_location_or_id_any_owner():
    snap, lib, cat = _pcg()
    sid = stable_id("p", "a", 250, 250, 1)
    existing = [{"x_cm": 250, "y_cm": 250, "stable_id": sid, "owner": "TOOL_MANAGED"}]
    result = plan(PlanRequest(snap, lib, cat, 1, 2, 10000, 0, [], existing))
    assert all((p.x_cm, p.y_cm) != (250, 250) and p.stable_id != sid for p in result)


def test_pcg_area_conversion_and_revision_independent_ids():
    assert stable_id("p", "a", 1, 2, 1) == stable_id("p", "a", 1, 2, 2)
    snap, lib, cat = _pcg()
    req = PlanRequest(snap, lib, cat, 1, 2, 1, 0)
    assert len(plan(req)) == 1


def test_gameplay_accepts_lists_and_rejects_bad_points():
    walkable = [[True, True], [True, True]]
    assert check_reachable(walkable, [0, 0], [1, 1])
    assert check_spawn_points(walkable, [[0, 0], [1, 1]])[1]["reachable"]
    assert line_of_sight([[0, 0], [0, 0]], 100, 100, [0, 0], [1, 1], 1)
    with pytest.raises(ValueError): check_reachable(walkable, [0], [1, 1])

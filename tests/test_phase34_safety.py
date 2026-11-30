import copy
import json

import pytest

from infra_plan import apply_diff
from mcp_sim import apply_sync, plan_sync
from pcg_bridge import BridgeRegion, plan_placements, snapshot_from_grids, PlacementCandidate
from pcg_plan import PlanRequest, plan
from pcg_presets import PresetLibrary, Preset, SeedPolicy
from asset_catalog import AssetCatalog, AssetEntry, CollisionShape, PlacementRule


def test_infra_apply_is_atomic_for_protected_add_and_remove():
    state = {"keep": {"value": 1, "managed_by": "landscape_tool"},
             "manual": {"value": 2}}
    before = json.dumps(state, sort_keys=True, separators=(",", ":"))
    diff = {"remove": {"manual": state["manual"]},
            "add": {"manual": {"segment_id": "manual", "kind": "road", "points": [(0, 0), (1, 1)], "width_cm": 1}}}
    with pytest.raises(ValueError):
        apply_diff(state, diff, dry_run=False)
    assert json.dumps(state, sort_keys=True, separators=(",", ":")) == before


def test_mcp_rejects_unknown_owner_and_scope_and_conflicts():
    with pytest.raises(ValueError):
        plan_sync([], [{"stable_id": "x", "value": 1}])
    with pytest.raises(ValueError):
        plan_sync([{"stable_id": "x", "owner": "TOOL_MANAGED", "value": 2}],
                  [{"stable_id": "x", "value": 1}])
    with pytest.raises(ValueError):
        plan_sync([{"stable_id": "x"}, {"stable_id": "x"}], [])
    with pytest.raises(ValueError):
        plan_sync([], [], revision=2, expected_revision=1)
    with pytest.raises(ValueError):
        apply_sync({"conflicts": [{"stable_id": "x"}]}, dry_run=False)


def test_pcg_candidate_bounds_spacing_and_preset_constraints():
    region = BridgeRegion(0, 0, 100, 100)
    snap = snapshot_from_grids(1, 1, region, [[0]], [[30]], [["forest"]], [[10]], 100)
    lib = PresetLibrary()
    lib.add(Preset("p", "P", "", frozenset({"forest"}), (0, 10), 100, 1, ("vegetation",), 20, SeedPolicy.FIXED, 1))
    cat = AssetCatalog()
    cat.add(AssetEntry("a", "vegetation", "/a", (1, 1, 1), (0, 0, 0), CollisionShape.NONE,
                       PlacementRule(0, 90, frozenset({"forest"}), 0)))
    assert plan_placements(snap, [PlacementCandidate(200, 50, "a", "p")], lib, cat) == []
    assert plan_placements(snap, [PlacementCandidate(50, 50, "a", "p")], lib, cat) == []


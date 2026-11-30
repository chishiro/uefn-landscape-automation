import pytest

from asset_catalog import AssetCatalog, AssetEntry, CollisionShape, PlacementRule
from pcg_bridge import (
    BridgeRegion, OwnershipTag, PlacementCandidate, plan_placements,
    snapshot_from_grids,
)
from pcg_presets import Preset, PresetLibrary, SeedPolicy


def _setup():
    snapshot = snapshot_from_grids(
        1, 7, BridgeRegion(0, 0, 200, 200),
        [[0, 0], [0, 0]], [[10, 10], [10, 10]],
        [["forest", "forest"], ["forest", "forest"]],
        [[500, 500], [500, 500]], 100,
    )
    library = PresetLibrary()
    library.add(Preset("trees", "Trees", "test", frozenset({"forest"}), (0, 20), 300,
                       1, ("vegetation",), 100, SeedPolicy.FIXED, 1))
    catalog = AssetCatalog()
    catalog.add(AssetEntry("tree", "vegetation", "/tree", (100, 100, 100), (0, 0, 0),
                           CollisionShape.NONE, PlacementRule(0, 20, frozenset({"forest"}), 300)))
    return snapshot, library, catalog


def test_snapshot_from_grids_rejects_mismatched_shapes():
    with pytest.raises(ValueError):
        snapshot_from_grids(1, 1, BridgeRegion(0, 0, 100, 100),
                            [[0]], [[1, 1]], [["forest"]], [[100]], 100)


def test_matching_candidate_is_accepted():
    snapshot, library, catalog = _setup()
    assert plan_placements(snapshot, [PlacementCandidate(50, 50, "tree", "trees")], library, catalog) == [(50.0, 50.0, "tree")]


def test_manual_object_is_rejected_and_tool_object_accepted():
    snapshot, library, catalog = _setup()
    manual = PlacementCandidate(50, 50, "tree", "trees", OwnershipTag.USER_MANUAL)
    managed = PlacementCandidate(50, 50, "tree", "trees", OwnershipTag.TOOL_MANAGED)
    assert plan_placements(snapshot, [manual], library, catalog) == []
    assert plan_placements(snapshot, [managed], library, catalog) == [(50.0, 50.0, "tree")]


def test_outside_region_is_rejected():
    snapshot, library, catalog = _setup()
    assert plan_placements(snapshot, [PlacementCandidate(250, 50, "tree", "trees")], library, catalog) == []


def test_slope_exceeding_preset_is_rejected():
    snapshot, library, catalog = _setup()
    snapshot.layers["slope_deg"][0][0] = 21
    assert plan_placements(snapshot, [PlacementCandidate(50, 50, "tree", "trees")], library, catalog) == []


def test_output_order_is_deterministic():
    snapshot, library, catalog = _setup()
    candidates = [PlacementCandidate(150, 150, "tree", "trees"), PlacementCandidate(50, 50, "tree", "trees")]
    assert plan_placements(snapshot, candidates, library, catalog) == [(50.0, 50.0, "tree"), (150.0, 150.0, "tree")]

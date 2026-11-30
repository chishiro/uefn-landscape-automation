import math

import pytest

from asset_catalog import AssetCatalog, AssetEntry, CollisionShape, PlacementRule


def placement(**kwargs):
    values = dict(min_slope_deg=0, max_slope_deg=45, allowed_biomes=frozenset({"forest"}), min_water_distance_cm=100)
    values.update(kwargs)
    return PlacementRule(**values)


def entry(**kwargs):
    values = dict(asset_id="tree", category="vegetation", reference_path="/Game/tree", dimensions_cm=(100, 100, 300), pivot_cm=(0, 0, 0), collision=CollisionShape.BOX, half_extents_cm=(50, 50, 150), placement=placement())
    values.update(kwargs)
    return AssetEntry(**values)


def test_valid_entry_accepted():
    assert entry().asset_id == "tree"


@pytest.mark.parametrize("changes", [{"dimensions_cm": (0, 1, 1)}, {"pivot_cm": (math.nan, 0, 0)}, {"collision": CollisionShape.BOX, "half_extents_cm": None}, {"asset_id": ""}])
def test_invalid_fields_raise(changes):
    with pytest.raises(ValueError):
        entry(**changes)


@pytest.mark.parametrize("kwargs", [dict(min_slope_deg=46, max_slope_deg=45), dict(max_slope_deg=91), dict(min_water_distance_cm=-1)])
def test_invalid_placement_fields_raise(kwargs):
    with pytest.raises(ValueError):
        placement(**kwargs)


def test_catalog_filters_and_sorts():
    catalog = AssetCatalog()
    catalog.add(entry(asset_id="z-tree"))
    catalog.add(entry(asset_id="a-tree"))
    catalog.add(entry(asset_id="rock", category="rock", placement=placement(allowed_biomes=frozenset({"desert"}), min_slope_deg=40, max_slope_deg=60, min_water_distance_cm=500)))
    catalog.add(entry(asset_id="unavailable", available=False))
    assert catalog.by_category("vegetation") == ["a-tree", "unavailable", "z-tree"]
    assert catalog.eligible("forest", 20, 200) == ["a-tree", "z-tree"]
    assert catalog.eligible("forest", 50, 200) == []
    assert catalog.eligible("desert", 50, 600) == ["rock"]


def test_duplicate_and_missing_get():
    catalog = AssetCatalog()
    catalog.add(entry())
    with pytest.raises(ValueError):
        catalog.add(entry())
    with pytest.raises(KeyError):
        catalog.get("missing")

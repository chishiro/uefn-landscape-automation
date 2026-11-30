import math

import pytest

from pcg_bridge import (
    BridgeRegion,
    BridgeSnapshot,
    OwnershipTag,
    classify_ownership,
    plan_overwrite_allowed,
)


def _layers(size=(2, 3)):
    rows, cols = size
    return {
        "height_cm": [[0] * cols for _ in range(rows)],
        "slope_deg": [[10] * cols for _ in range(rows)],
        "biome": [["grassland"] * cols for _ in range(rows)],
        "water_distance_cm": [[100] * cols for _ in range(rows)],
    }


def _snapshot(layers=None):
    return BridgeSnapshot(0, 7, BridgeRegion(0, 0, 200, 100), layers or _layers(), {})


def test_region_validation():
    with pytest.raises(ValueError):
        BridgeRegion(2, 0, 1, 1)
    with pytest.raises(ValueError):
        BridgeRegion(math.nan, 0, 1, 1)


def test_snapshot_shape_mismatch_raises():
    layers = _layers()
    layers["biome"] = [["grassland"]]
    with pytest.raises(ValueError):
        _snapshot(layers)


def test_slope_out_of_range_raises():
    layers = _layers()
    layers["slope_deg"][0][0] = 90.1
    with pytest.raises(ValueError):
        _snapshot(layers)


def test_classify_ownership_cases():
    assert classify_ownership({"managed_by": "pcg"}) is OwnershipTag.PCG_GENERATED
    assert classify_ownership({"managed_by": "landscape_tool"}) is OwnershipTag.TOOL_MANAGED
    assert classify_ownership({}) is OwnershipTag.USER_MANUAL


def test_manual_is_not_overwritable_or_pcg():
    tag = classify_ownership({"id": "manual"})
    assert tag is OwnershipTag.USER_MANUAL
    assert plan_overwrite_allowed(tag) is False

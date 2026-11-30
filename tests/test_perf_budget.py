import math
import pytest

from perf_budget import ChunkSpec, LodTier, assign_chunks, assign_lod, check_budget, estimate_memory_bytes


def objs():
    return [
        {"x_cm": -1, "y_cm": -1, "asset_id": "a", "bytes_per_instance": 100},
        {"x_cm": 0, "y_cm": 0, "asset_id": "b", "bytes_per_instance": 101},
        {"x_cm": 100, "y_cm": 0, "asset_id": "c", "bytes_per_instance": 200},
    ]


def tiers():
    return [LodTier("near", 10, 1), LodTier("far", 100, 0.5)]


def test_chunks_negative_and_boundaries():
    assert assign_chunks(objs(), ChunkSpec(100)) == {(-1, -1): [0], (0, 0): [1], (1, 0): [2]}


def test_lod_boundary_and_culled_flag():
    assigned = assign_lod(objs(), (0, 0), tiers())
    assert assigned == ["near", "near", "far"]
    assert assigned.culled == (False, False, False)
    assigned = assign_lod([{"x_cm": 101, "y_cm": 0}], (0, 0), tiers())
    assert assigned == ["far"] and assigned.culled == (True,)


def test_unsorted_and_empty_tiers_raise():
    with pytest.raises(ValueError):
        assign_lod(objs(), (0, 0), [tiers()[1], tiers()[0]])
    with pytest.raises(ValueError):
        assign_lod(objs(), (0, 0), [])


def test_memory_integer_math_and_invalid_bytes():
    assert estimate_memory_bytes(objs(), ["near", "far", "far"], {"near": 1, "far": 0.5}) == 250
    with pytest.raises(ValueError):
        estimate_memory_bytes([{"bytes_per_instance": math.nan}], ["near"], {"near": 1})
    with pytest.raises(ValueError):
        estimate_memory_bytes([{"bytes_per_instance": -1}], ["near"], {"near": 1})


def test_budget_pass_fail_reasons_and_determinism():
    assert check_budget(objs(), ChunkSpec(100), (0, 0), tiers(), 2, 500)["verdict"] == "pass"
    result = check_budget(objs(), ChunkSpec(200), (0, 0), tiers(), 1, 100)
    assert result["verdict"] == "fail"
    assert any("chunk" in reason for reason in result["reasons"])
    assert any("memory estimate" in reason for reason in result["reasons"])
    assert result == check_budget(objs(), ChunkSpec(200), (0, 0), tiers(), 1, 100)


def test_invalid_chunk():
    with pytest.raises(ValueError):
        ChunkSpec(0)

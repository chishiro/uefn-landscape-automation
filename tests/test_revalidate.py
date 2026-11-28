import copy

from constraints import Tolerance
from revalidate import revalidate_loop
from surface_query import HeightmapGround
from world_model import Bounds, Frame, ObjectRecord


def obj(object_id="b", z=0, fixed=False):
    return ObjectRecord(object_id, "building", (0, 0, z), (0, 0, 0), (1, 1, 1), footprint_half_extent_cm=(20, 20), height_cm=50, fixed=fixed)


def ground():
    return HeightmapGround([[32768, 32768, 32768], [32768, 32768, 32768], [32768, 32768, 32768]], {"scale_xyz_cm": (128, 128, 128), "location_z_cm": 0}, Frame((-100, -100), 100))


def tol(record):
    return Tolerance(max_penetration_cm=0, max_float_cm=0, min_contact_ratio=0.8, max_slope_deg=10)


def test_clean_world_passes_without_rounds():
    record = obj()
    assert revalidate_loop([record], ground(), {record.id: tol(record)}, 0, []).passed
    assert revalidate_loop([record], ground(), {record.id: tol(record)}, 0, []).rounds == 0


def test_floating_building_is_corrected():
    result = revalidate_loop([obj(z=100)], ground(), {"b": tol(obj())}, 0, [])
    assert result.passed and result.rounds == 1


def test_fixed_building_is_not_moved():
    record = obj(z=100, fixed=True)
    result = revalidate_loop([record], ground(), {record.id: tol(record)}, 0, [])
    assert not result.passed and result.unresolved[0]["reason"] == "fixed"
    assert result.records[0] == record


def test_round_limit_is_reported():
    record = obj(z=100)
    steep = HeightmapGround([[32768, 32768, 32768], [32768, 33768, 33768], [32768, 33768, 33768]], {"scale_xyz_cm": (128, 128, 128), "location_z_cm": 0}, Frame((-100, -100), 100))
    result = revalidate_loop([record], steep, {record.id: tol(record)}, 0, [], max_rounds=1)
    assert not result.passed and result.unresolved[0]["reason"] == "round limit"


def test_input_records_are_not_mutated():
    records = [obj(z=100)]
    before = copy.deepcopy(records)
    revalidate_loop(records, ground(), {records[0].id: tol(records[0])}, 0, [])
    assert records == before

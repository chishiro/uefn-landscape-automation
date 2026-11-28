import pytest

from world_model import Bounds, Frame, ObjectRecord, WorldRecord, WORLD_MODEL_VERSION


def obj(object_id="house", **kwargs):
    return ObjectRecord(object_id, "ground", (10, 20, 30), (0, 0, 0), (1, 1, 1), **kwargs)


def test_frame_round_trip():
    frame = Frame((100.0, -200.0), 25.0)
    local = frame.world_to_local(150.0, -150.0)
    assert local == (2.0, 2.0)
    assert frame.local_to_world(*local) == (150.0, -150.0)


def test_bounds_operations():
    bounds = Bounds((0, 0, 0), (10, 10, 10))
    assert bounds.contains((0, 5, 10))
    assert bounds.intersects(Bounds((10, 10, 10), (20, 20, 20)))
    assert bounds.union(Bounds((-2, 3, 4), (8, 12, 15))) == Bounds((-2, 0, 0), (10, 12, 15))
    assert bounds.expanded(2) == Bounds((-2, -2, -2), (12, 12, 12))
    with pytest.raises(ValueError):
        Bounds((1, 0, 0), (0, 1, 1))


def test_object_validation_and_xy_bounds():
    assert obj(footprint_half_extent_cm=(2, 3)).bounds_xy() == (8.0, 17.0, 12.0, 23.0)
    with pytest.raises(ValueError):
        obj("bad id")


def test_world_record_validation_and_round_trip():
    record = WorldRecord(Frame((0, 0)), [obj(), obj("tree", depends_on=("house",))])
    assert record.get("tree").id == "tree"
    assert WorldRecord.from_dict(record.to_dict()).to_dict() == record.to_dict()
    with pytest.raises(ValueError, match="unique"):
        WorldRecord(Frame((0, 0)), [obj(), obj()])
    with pytest.raises(ValueError, match="unknown IDs"):
        WorldRecord(Frame((0, 0)), [obj(depends_on=("missing",))])
    data = record.to_dict()
    data["version"] = WORLD_MODEL_VERSION + 1
    with pytest.raises(ValueError, match="Unknown world model version"):
        WorldRecord.from_dict(data)

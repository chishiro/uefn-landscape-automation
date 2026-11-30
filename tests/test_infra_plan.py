import builtins
import socket

import pytest

from infra_plan import Segment, apply_diff, diff_plans, plan_infrastructure, segment_slope_ok


def seg(sid="b", x=0, owner=None):
    data = Segment(sid, "road", [(x, 0), (x, 5)], 100)
    if owner is None:
        return data
    return {**data.__dict__, "owner": owner}


def test_slope_and_bounds_and_revision():
    assert segment_slope_ok(seg(), [[1, 4], [2, 3]], 10, 10, 4)
    assert not segment_slope_ok(seg(), [[5]], 10, 10, 4)
    assert not segment_slope_ok(Segment("x", "road", [(0, 0), (20, 0)], 1), [[1]], 10, 10, 4)
    with pytest.raises(ValueError):
        plan_infrastructure([], [[1]], 10, 10, 5, 2, 1)


def test_order_and_validation():
    result = plan_infrastructure([seg("z"), seg("a", 10)], [[1, 1], [1, 1]], 10, 10, 5, 1, 1)
    assert [item.segment_id for item in result] == ["a", "z"]
    with pytest.raises(ValueError):
        Segment("", "road", [(0, 0), (1, 1)], 1)
    with pytest.raises(ValueError):
        Segment("x", "road", [(0, 0), (1, 1)], float("nan"))


def test_diff_apply_and_manual_conflict():
    local = [seg("keep"), {**seg("old", 10).__dict__, "managed_by": "landscape_tool"}, seg("manual", 20, "USER_MANUAL")]
    remote = [seg("keep"), seg("new", 30), seg("manual", 21, "USER_MANUAL")]
    diff = diff_plans(local, remote)
    assert set(diff["add"]) == {"new"}
    assert set(diff["remove"]) == {"old"}
    assert "manual" in diff["conflicts"]
    with pytest.raises(ValueError):
        apply_diff({}, diff)

    clean = diff_plans([{**seg("old").__dict__, "managed_by": "landscape_tool"}], [seg("new")])
    state = {"old": {"value": 1}}
    before = dict(state)
    assert apply_diff(state, clean) == [{"action": "remove", "segment_id": "old"}, {"action": "add", "segment_id": "new"}]
    assert state == before
    apply_diff(state, clean, dry_run=False)
    assert set(state) == {"new"}


def test_full_flow_has_no_file_or_socket_io(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("I/O is forbidden")
    monkeypatch.setattr(builtins, "open", fail)
    monkeypatch.setattr(socket, "socket", fail)
    planned = plan_infrastructure([seg("a")], [[1]], 10, 10, 5, 1, 1)
    diff = diff_plans([], planned)
    assert apply_diff({}, diff)

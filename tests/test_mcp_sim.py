import socket

from mcp_sim import DetectionState, SimulatedMcpClient, apply_sync, plan_sync, validate_sync


def test_detection_states_and_full_flow(monkeypatch):
    monkeypatch.setattr(socket, "socket", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("network")))
    client = SimulatedMcpClient({"ok": "response-1", "bad": RuntimeError("boom")})
    assert client.status("new").state is DetectionState.NOT_PROBED
    assert client.probe("ok").state is DetectionState.DETECTED
    assert client.probe("bad").state is DetectionState.FAILED
    assert client.probe("missing").state is DetectionState.UNAVAILABLE
    result = plan_sync([{"stable_id": "a", "owner": "TOOL_MANAGED"}], [])
    assert validate_sync(result) == []
    assert apply_sync(result) == []


def test_manual_conflict_is_preserved():
    remote = [{"stable_id": "x", "owner": "USER_MANUAL", "value": 1}]
    result = plan_sync([], remote)
    assert result["remove"] == []
    assert result["conflicts"] == []
    result = plan_sync([{"stable_id": "x", "owner": "TOOL_MANAGED", "value": 2}], remote)
    assert result["update"] == []
    assert len(result["conflicts"]) == 1


def test_generated_removal_only_when_applied():
    result = plan_sync([], [{"stable_id": "x", "owner": "PCG_GENERATED"}])
    assert len(result["remove"]) == 1
    assert apply_sync(result) == []
    assert apply_sync(result, dry_run=False)[0]["action"] == "remove"


def test_duplicate_stable_id_is_invalid():
    assert validate_sync({"add": [{"stable_id": "x"}, {"stable_id": "x"}]})

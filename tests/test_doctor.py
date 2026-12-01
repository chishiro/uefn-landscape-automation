import json
import socket
import sys

from doctor import run


def test_doctor_json_and_exit_code():
    result, code = run(3)
    assert {"python", "modules", "platform", "package_version", "registered_subcommands", "status"} <= result.keys()
    assert code == 0
    assert result["status"] in {"ok", "warn"}


def test_doctor_does_not_use_network(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("network access")
    monkeypatch.setattr(socket, "socket", forbidden)
    result, code = run()
    assert result["status"] in {"ok", "warn"}
    assert code == 0

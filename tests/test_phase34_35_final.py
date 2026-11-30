import json
import subprocess
import sys
from pathlib import Path

from world_audit import audit_diff


def test_audit_volume_protection_ownership_and_revision():
    diff = {"add": {"a": {"x_cm": 1, "y_cm": 1, "managed_by": "pcg"}},
            "update": {"b": {"x_cm": 2, "y_cm": 2, "managed_by": "user"}}}
    result = audit_diff(diff, {"max_changed_cells": 1, "max_changed_objects": 1},
                        [{"bounds": [0, 0, 3, 3]}], {"b": "pcg"}, 4, 3)
    assert result["verdict"] == "fail"
    assert {"max_changed_cells", "max_changed_objects", "protected_region", "unknown_owner", "ownership_conflict", "revision_conflict"} <= set(result["limit_violations"])
    assert result["revision_required"] == 3


def test_incremental_conflict_cap_and_coordinates(tmp_path):
    root = Path(__file__).parents[1]
    request = {"changed_region": {"min_x_cm": 0, "min_y_cm": 0, "max_x_cm": 100, "max_y_cm": 100},
               "dependency_regions": [], "placements": [
                   {"stable_id": f"c{i:02d}", "x_cm": i, "y_cm": i, "managed_by": "user"} for i in range(25)],
               "revision": 1, "expected_revision": 1}
    path = tmp_path / "request.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    command = [sys.executable, "src/landscape_tool.py", "incremental-pcg", "--request", str(path)]
    plain = subprocess.run(command, cwd=root, capture_output=True, text=True)
    assert plain.returncode == 0 and len(plain.stdout.encode()) < 20000
    result = json.loads(plain.stdout)
    assert result["conflict_count"] == result["conflicted_count"] == 25
    assert len(result["conflicts"]) == 20 and result["conflicts_omitted"] == 5
    assert all("x_cm" not in item and "y_cm" not in item for item in result["conflicts"])

    request["placements"] = [{"stable_id": "regen", "x_cm": 1, "y_cm": 1, "managed_by": "pcg"}]
    path.write_text(json.dumps(request), encoding="utf-8")
    coords = subprocess.run(command + ["--include-coordinates"], cwd=root, capture_output=True, text=True)
    result = json.loads(coords.stdout)
    assert result["regenerate"] == [{"stable_id": "regen", "reason": "changed_region", "x_cm": 1.0, "y_cm": 1.0}]

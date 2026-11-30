import json
import subprocess
import sys


def run_cli(tmp_path, request, *extra):
    request_path = tmp_path / "request.json"
    request_path.write_text(json.dumps(request), encoding="utf-8")
    command = [sys.executable, "src/landscape_tool.py", "incremental-pcg",
               "--request", str(request_path), *extra]
    return subprocess.run(command, capture_output=True, text=True)


def base_request():
    return {
        "changed_region": {"min_x_cm": 0, "min_y_cm": 0, "max_x_cm": 10, "max_y_cm": 10},
        "dependency_regions": [{"min_x_cm": 50, "min_y_cm": 50, "max_x_cm": 60, "max_y_cm": 60}],
        "placements": [
            {"stable_id": "kept", "x_cm": 100, "y_cm": 100, "managed_by": "pcg"},
            {"stable_id": "inside", "x_cm": 5, "y_cm": 5, "managed_by": "pcg", "change": "updated"},
            {"stable_id": "dependency", "x_cm": 55, "y_cm": 55, "managed_by": "pcg"},
            {"stable_id": "manual", "x_cm": 6, "y_cm": 6, "managed_by": "user"},
        ],
        "revision": 4,
        "expected_revision": 4,
    }


def test_dependency_stable_id_manual_conflict_and_compact(tmp_path):
    result = run_cli(tmp_path, base_request())
    assert result.returncode == 0
    assert "\n" not in result.stdout.rstrip("\n")
    plan = json.loads(result.stdout)
    assert {item["stable_id"] for item in plan["regenerate"]} == {"dependency", "inside"}
    assert plan["retained_count"] == 1
    assert plan["conflicts"] == [{"stable_id": "manual", "reason": "manual_or_protected_ownership"}]
    assert plan["updated_count"] == 1
    assert all(len(value) <= 20 for value in plan.values() if isinstance(value, list))


def test_ownership_conflict_is_reported_and_unchanged(tmp_path):
    request = base_request()
    request["placements"][1]["managed_by"] = "unknown"
    result = run_cli(tmp_path, request)
    assert result.returncode == 0
    plan = json.loads(result.stdout)
    assert plan["conflicted_count"] == 2
    assert {item["stable_id"] for item in plan["conflicts"]} == {"inside", "manual"}


def test_revision_mismatch_is_json_error(tmp_path):
    request = base_request()
    request["expected_revision"] = 3
    result = run_cli(tmp_path, request)
    assert result.returncode == 1
    assert json.loads(result.stdout)["error"] == "expected revision does not match current revision"


def test_dry_run_apply_parity_and_atomic_output(tmp_path):
    request = base_request()
    request["placements"] = [item for item in request["placements"] if item["stable_id"] != "manual"]
    dry = run_cli(tmp_path, request)
    output = tmp_path / "placements.json"
    applied_request = dict(request, apply=True)
    applied = run_cli(tmp_path, applied_request, "--output", str(output))
    assert dry.returncode == applied.returncode == 0
    dry_plan = json.loads(dry.stdout)
    applied_plan = json.loads(applied.stdout)
    applied_plan.pop("apply")
    dry_plan.pop("apply")
    applied_plan.pop("output")
    assert applied_plan == dry_plan
    assert json.loads(output.read_text(encoding="utf-8")) == request["placements"]

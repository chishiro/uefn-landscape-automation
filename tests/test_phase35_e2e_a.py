import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parents[1]

def test_phase35_e2e_a(tmp_path):
    def run(req):
        p = tmp_path / "a.json"; p.write_text(json.dumps(req))
        return subprocess.run([sys.executable, "src/landscape_tool.py", "authoring", "--action", "audit", "--request", str(p)], cwd=ROOT, capture_output=True, text=True)
    base = {"diff": {"add": {"a": {"x_cm": 1, "y_cm": 1, "owner": "GENERATED"}}, "changed_cells": 1, "changed_objects": 1}}
    r = run(base); assert r.returncode == 0; out = json.loads(r.stdout); assert out["verdict"] == "pass" and out["changed_cell_count"] == 1
    assert run({**base, "limits": {"max_changed_cells": 0}}).returncode == 0 and json.loads(run({**base, "limits": {"max_changed_cells": 0}}).stdout)["verdict"] == "fail"
    assert json.loads(run({**base, "limits": {"max_changed_objects": 0}}).stdout)["verdict"] == "fail"
    protected = {**base, "protected_regions": [{"bounds": [0, 0, 2, 2]}]}; assert json.loads(run(protected).stdout)["protected_region_hits"] == ["a"]
    assert "a" in json.loads(run({"diff": {"add": {"a": {}}}}).stdout)["unknown_owner_hits"]
    assert len(json.dumps(out, separators=(",", ":"))) < 20000

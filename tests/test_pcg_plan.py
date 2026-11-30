import json
import subprocess
import sys
from pathlib import Path

import pytest

from asset_catalog import AssetCatalog, AssetEntry, CollisionShape, PlacementRule
from pcg_bridge import BridgeRegion, snapshot_from_grids
from pcg_plan import Placement, PlanRequest, plan, stable_id, validate_plan_safety
from pcg_presets import Preset, PresetLibrary, SeedPolicy


def setup():
    region = BridgeRegion(0, 0, 1000, 1000)
    snap = snapshot_from_grids(2, 1, region, [[0] * 2 for _ in range(2)], [[1] * 2 for _ in range(2)], [["forest"] * 2 for _ in range(2)], [[1000] * 2 for _ in range(2)], 500)
    lib = PresetLibrary(); lib.add(Preset("p", "P", "", frozenset({"forest"}), (0, 10), 0, 10000, ("vegetation",), 1, SeedPolicy.FIXED, 2))
    cat = AssetCatalog(); cat.add(AssetEntry("a", "vegetation", "/a", (1,1,1), (0,0,0), CollisionShape.NONE, PlacementRule(0,10,frozenset({"forest"}),0)))
    return snap, lib, cat


def test_stable_id_is_deterministic_and_sensitive():
    base = stable_id("p", "a", 1, 2, 3)
    assert base == stable_id("p", "a", 1, 2, 3)
    assert len({stable_id(*v) for v in [("x","a",1,2,3),("p","x",1,2,3),("p","a",2,2,3),("p","a",1,3,3),("p","a",1,2,4)]}) == 5


def test_revision_protection_and_determinism():
    snap, lib, cat = setup()
    with pytest.raises(ValueError): plan(PlanRequest(snap, lib, cat, 1, 1, 10000))
    req = PlanRequest(snap, lib, cat, 4, 2, 10000, 0, [BridgeRegion(0,0,500,1000)])
    assert plan(req) == plan(req)
    assert all(p.x_cm > 500 for p in plan(req))


def test_spacing_manual_and_safety():
    snap, lib, cat = setup(); sid = stable_id("p","a",250,250,2)
    existing = [{"x_cm":250,"y_cm":250,"stable_id":sid,"owner":"USER_MANUAL"}]
    result = plan(PlanRequest(snap,lib,cat,1,2,10000,500,[],existing))
    assert all((p.x_cm, p.y_cm) != (250, 250) for p in result)
    assert not validate_plan_safety([Placement("x",0,0,"a","p",10), Placement("x",20,0,"a","p",10)], [])


def test_cli_bad_input_is_json_and_no_traceback(tmp_path):
    path = tmp_path / "bad.json"; path.write_text("{}")
    result = subprocess.run([sys.executable, "src/pcg_plan_cli.py", str(path)], capture_output=True, text=True)
    assert result.returncode != 0 and "traceback" not in result.stderr.lower()
    json.loads(result.stdout)

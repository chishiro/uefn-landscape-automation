"""Offline JSON CLI for PCG placement plans."""
import json
import sys

from asset_catalog import AssetCatalog, AssetEntry, CollisionShape, PlacementRule
from pcg_bridge import BridgeRegion, snapshot_from_grids
from pcg_plan import PlanRequest, plan
from pcg_presets import Preset, PresetLibrary, SeedPolicy


def main(argv=None):
    try:
        with open((argv or sys.argv[1:])[0], encoding="utf-8") as handle:
            data = json.load(handle)
        s = data["snapshot"]
        r = s["region"]
        snapshot = snapshot_from_grids(s["revision"], s.get("seed", data["seed"]), BridgeRegion(**r), s["height_cm"], s["slope_deg"], s["biome"], s["water_distance_cm"], s["cell_size_cm"])
        library = PresetLibrary()
        for p in data["presets"]:
            p = dict(p); p["biomes"] = frozenset(p["biomes"]); p["slope_range_deg"] = tuple(p["slope_range_deg"]); p["asset_categories"] = tuple(p["asset_categories"]); p["seed_policy"] = SeedPolicy(p["seed_policy"])
            library.add(Preset(**p))
        catalog = AssetCatalog()
        for a in data["catalog"]:
            a = dict(a); a["dimensions_cm"] = tuple(a["dimensions_cm"]); a["pivot_cm"] = tuple(a["pivot_cm"]); a["collision"] = CollisionShape(a["collision"]); a["placement"] = PlacementRule(a["placement"]["min_slope_deg"], a["placement"]["max_slope_deg"], frozenset(a["placement"]["allowed_biomes"]), a["placement"]["min_water_distance_cm"])
            catalog.add(AssetEntry(**a))
        result = plan(PlanRequest(snapshot, library, catalog, data["seed"], data["revision"], data.get("density"), data["min_spacing_cm"], [BridgeRegion(**x) for x in data.get("protected_regions", [])], data.get("existing", [])))
        print(json.dumps([p.__dict__ for p in result], sort_keys=True))
        return 0
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

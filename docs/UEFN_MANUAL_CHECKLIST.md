# UEFN manual verification checklist

Every item below is **UEFN: not verified**. Run offline commands first, then record the real-machine evidence.

| Step | Exact command/file | Expected offline result | Real-machine log field |
|---|---|---|---|
| Import exported package | `outputs/<package>/UEFN_IMPORT.md`, `manifest.json` | Required files and hashes pass static validation | import result, editor version |
| Height/orientation | `config.json`; `landscape_settings.json` | dimensions, `row_zero_world_y`, origin and scale are explicit | actor transform, orientation evidence |
| Sea level/water | `report.json`, `water_mask.png` | sea sample and water mask are present | water surface and sea-level observation |
| Ground contact | `objects.json`; offline constraint report | objects have bounded ground-contact results | object IDs and contact result |
| Collision | `objects.json`; offline validation | collision overlaps are reported | collision inspection result |
| Protected regions | config `protected_regions`; report | protected samples/objects remain unchanged | protected-region result |
| PCG placement | `pcg_plan.json` | plan is deterministic and ownership-tagged | placed actors and plan revision |
| Infrastructure | `roads.json`, `infra_plan.json` | segments and endpoints are serialized | segment IDs and editor result |
| 3D preview | `preview.png` / `preview3d` output | preview files are generated offline | preview screenshot and notes |


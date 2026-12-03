# Agent Skills guide

This repository is an offline heightmap and world-build tool. It does not
connect to UEFN or verify an import into the editor.

## Find and inspect a build

A build directory is the directory containing `heightmap.png` and
`objects.json`. Generated builds also commonly contain `report.json`,
`report.md`, and `sidecar.json`. Use the path supplied by the user or the
`output_dir` in a command result; do not scan a large heightmap into context.

The CLI query interface reads the build locally and prints one JSON result:

```shell
python src/landscape_tool.py query --build-dir BUILD --op get_height --x-cm X --y-cm Y
python src/landscape_tool.py query --build-dir BUILD --op get_slope --x-cm X --y-cm Y
python src/landscape_tool.py query --build-dir BUILD --op get_normal --x-cm X --y-cm Y
python src/landscape_tool.py query --build-dir BUILD --op find_nearest_object --x-cm X --y-cm Y
python src/landscape_tool.py query --build-dir BUILD --op get_objects_in_bounds --bounds MINX,MINY,MAXX,MAXY --limit 100
python src/landscape_tool.py query --build-dir BUILD --op get_region_summary --bounds MINX,MINY,MAXX,MAXY
```

The Python API in `src/agent_api.py` additionally exposes `load_world`,
`get_bounds`, `find_flat_regions`, `check_collision`, and
`validate_world_summary`. Its query results include `schema_version: 1`.
`get_bounds` uses JSON `null` for unknown/non-finite Z bounds; finite XY
values are preserved.
`get_height` returns `height_cm`; `get_slope` returns `slope_deg`; `get_normal`
returns a three-value `normal`; object queries return short object fields;
and region summaries return min, max, mean height, mean slope, and sample count.

Add `--compact` to a `query` command when the same information should be
serialized without JSON whitespace:

```shell
python src/landscape_tool.py query --build-dir BUILD --op get_region_summary --bounds MINX,MINY,MAXX,MAXY --compact
```

Compact mode does not change the data. `get_objects_in_bounds` applies its
`--limit` and reports `truncated` when more objects match.

## Reports and validation

Read `report.json` for structured generation statistics and `report.md` for a
human-readable summary. Treat a nonzero command status or a report with
`passed: false` as a failure. A world-edit document can be checked offline:

```shell
python src/landscape_tool.py validate-world-edit --edited EDITED_JSON --build-dir BUILD
```

The validation result reports `passed`, object counts, and (when a build is
provided) the validation details and `validated_against`. Without a build it
only checks document structure. Do not import a failed result.

## Safety and UEFN boundary

Never read a large PNG into the agent context when a query can answer the
question. Never modify, overwrite, rename, or delete a source PNG or a private
configuration. Work in a new output directory and inspect generated files
before any manual import. This tool cannot directly import, edit, or launch
UEFN.

Anything not checked in UEFN is not verified. Offline tests and reports show
only offline behavior; UEFN editor import, visual appearance, collision, and
runtime behavior remain human checks.

## Phase 35 integration

Stages A–G use `authoring --action audit|suitability|seam|seed-search`,
`health`, `replace-asset`, and `incremental-pcg`; Agent operations are
`phase35_audit`, `phase35_suitability`, `phase35_seam`, `phase35_seed_search`,
`phase35_health`, `phase35_replace_asset`, and `phase35_incremental_pcg`.
All are compact and dry-run by default; apply requires a matching explicit
revision. Real-machine checks are deferred and UEFN verification is not
performed.

The existing `preview-3d --diff-plan` entry point consumes coordinate-bearing
replacement plans (F). Incremental PCG plans (G) retain stable IDs but omit
coordinates from compact regenerate/conflict records, so they cannot be
rendered as spatial overlays without expanding the artifact; this remains a
documented limitation and the default preview output is unchanged.
# Batch edits

Use `batch-edit` for atomic object, feature, and terrain changes; use the persisted undo/redo commands and inspect `recovered`, `unresolved_constraints`, and `terrain_effect` in the JSON result. See [BATCH_EDIT.md](BATCH_EDIT.md).
## Batch edit

Use `docs/BATCH_EDIT.md` for schema-versioned transactional edits, dry runs, revision checks, terrain repair, undo, and redo. Use `batch-edit`, `batch-edit-undo`, and `batch-edit-redo` only against offline build directories and inspect rejected results before retrying.

## Phase 25 operation table

| Operation | Mapping |
| --- | --- |
| `describe_world` | `agent_api.get_bounds` |
| `plan_edit` | `batch_edit.execute_batch` dry run |
| `apply_batch` | `batch_edit.execute_batch` / `batch-edit` |
| `validate` | `agent_api.validate_world_summary` |
| `undo` | `batch_edit.undo_batch` / `batch-edit-undo` |
| `redo` | `batch_edit.redo_batch` / `batch-edit-redo` |
| `export_summary` | compact world description |


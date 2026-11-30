---
name: landscape-automation
description: Safely operate this repository's offline landscape and world-build CLI.
---

# Landscape automation

## When to use

Use for offline synthetic or user-approved copied heightmaps and world builds. This tool does not import, edit, launch, or verify UEFN.

## CLI contract

Use only these existing commands and flags:

```shell
python src/landscape_tool.py generate --input INPUT (--config CONFIG | --preset PRESET) [--backend {auto,python,numpy,scipy}] [--output-dir OUTPUT_DIR] [--dry-run] [--force]
python src/landscape_tool.py validate --input INPUT (--config CONFIG | --preset PRESET) --candidate CANDIDATE
python src/landscape_tool.py batch-edit --build-dir BUILD_DIR --request REQUEST [--dry-run]
python src/landscape_tool.py pipeline --config CONFIG --output-dir OUTPUT_DIR
python src/landscape_tool.py query --build-dir BUILD_DIR [--op OP] [--batch-file BATCH_FILE] [--cached] [--x-cm X_CM] [--y-cm Y_CM] [--bounds BOUNDS] [--kind KIND] [--limit LIMIT] --compact
```

`export-uefn --build-dir BUILD_DIR --package-dir PACKAGE_DIR` exists, but do not run it from this skill unless the user explicitly asks. It prepares offline export files; it does not import them into UEFN.

Writes default to dry-run where supported. Generate into a new output directory, never overwrite a source heightmap or private configuration, and inspect reports before any human import. Batch edits must use the current explicit revision in the request (`expected_revision`); reject mismatches. Preserve protected regions and manual data.

Compact query output is JSON, reports status/counts/bounds and changed IDs where applicable, caps lists at 50 items for agent responses, and stays under 20,000 bytes. Do not expand heightmaps or unbounded object lists. Report offline verification separately from human UEFN/editor verification.

## Phase 35 authoring stages

Use `authoring --action audit|suitability|seam|seed-search`, `health`,
`replace-asset`, and `incremental-pcg` for stages A–G. Agent operations are
`phase35_audit`, `phase35_suitability`, `phase35_seam`, `phase35_seed_search`,
`phase35_health`, `phase35_replace_asset`, and `phase35_incremental_pcg`.
They are dry-run by default; apply requires a matching explicit revision.
Real-machine checks are deferred and UEFN verification is not performed.

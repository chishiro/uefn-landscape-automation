# Landscape automation agent instructions

Use this skill for offline landscape generation, validation, world pipelines, batch edits, and compact queries. Never claim UEFN editor or runtime verification.

Exact existing CLI commands:

```shell
python src/landscape_tool.py generate --input INPUT (--config CONFIG | --preset PRESET) [--backend {auto,python,numpy,scipy}] [--output-dir OUTPUT_DIR] [--dry-run] [--force]
python src/landscape_tool.py validate --input INPUT (--config CONFIG | --preset PRESET) --candidate CANDIDATE
python src/landscape_tool.py batch-edit --build-dir BUILD_DIR --request REQUEST [--dry-run]
python src/landscape_tool.py pipeline --config CONFIG --output-dir OUTPUT_DIR
python src/landscape_tool.py query --build-dir BUILD_DIR [--op OP] [--batch-file BATCH_FILE] [--cached] [--x-cm X_CM] [--y-cm Y_CM] [--bounds BOUNDS] [--kind KIND] [--limit LIMIT] --compact
```

`export-uefn --build-dir BUILD_DIR --package-dir PACKAGE_DIR` is a real command, but do not run it from this skill unless the user asks. It is offline export preparation only.

Use dry-run before writes, use a new output directory, and never alter source heightmaps or private configuration. Writes require an explicit matching revision; preserve protected regions and manual edits. Compact responses are JSON with status, counts, bounds, changed IDs, artifact paths, and next human action as applicable; cap every list at 50 and keep output below 20,000 bytes. Large heightmaps and unbounded lists stay on disk. Offline success is not UEFN verification.

## Phase 35 stages

Stages A–G use `authoring --action audit|suitability|seam|seed-search`,
`health`, `replace-asset`, and `incremental-pcg`; Agent operations are the
corresponding `phase35_*` names. Dry-run is the default and apply requires a
matching explicit revision. Real-machine checks are deferred; UEFN
verification is not performed.

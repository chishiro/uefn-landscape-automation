# UEFN export package

An export package contains the generated `heightmap.png`, `objects.json`, reports, and optional water, roads, caves, and biome outputs. `manifest.json` records schema version, source sidecar hash, `verified_in_uefn`, and every file's size and SHA-256. `UEFN_IMPORT.md` contains the import checklist.

Run `verify-uefn --package-dir PACKAGE` to recompute hashes. No UEFN import or editor check was performed; `verified_in_uefn` is explicitly false.

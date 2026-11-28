# UEFN export package

An export package contains the generated `heightmap.png`, `objects.json`, reports, and optional water, roads, caves, and biome outputs. `manifest.json` records schema version, source sidecar hash, `verified_in_uefn`, and every file's size and SHA-256. `UEFN_IMPORT.md` contains the import checklist.

Run `verify-uefn --package-dir PACKAGE` to recompute hashes. No UEFN import or editor check was performed; `verified_in_uefn` is explicitly false.

`validate-uefn-static --package-dir PACKAGE` performs static file checks: manifest schema and hashes, 16-bit grayscale PNG format and dimensions, WorldRecord/object finiteness and dependencies, object extents, OBJ vertices/faces, and optional landscape settings consistency. `write-landscape-settings --package-dir PACKAGE` adds the derived `landscape_settings.json` once and updates the manifest; it refuses to overwrite it.

These are static file checks only. They do not verify UEFN import. The user must perform the editor import check manually and record its result; no editor content is changed automatically.

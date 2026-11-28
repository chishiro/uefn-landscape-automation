# UEFN export package

An export package contains the generated `heightmap.png`, `objects.json`, reports, and optional water, roads, caves, and biome outputs. `manifest.json` records schema version, source sidecar hash, `verified_in_uefn`, and every file's size and SHA-256. `UEFN_IMPORT.md` contains the import checklist.

Run `verify-uefn --package-dir PACKAGE` to recompute hashes. No UEFN import or editor check was performed; `verified_in_uefn` is explicitly false.

`validate-uefn-static --package-dir PACKAGE` performs static file checks: manifest schema and hashes, 16-bit grayscale PNG format and dimensions, WorldRecord/object finiteness and dependencies, object extents, OBJ vertices/faces, and optional landscape settings consistency. `write-landscape-settings --package-dir PACKAGE` adds the derived `landscape_settings.json` once and updates the manifest; it refuses to overwrite it.

These are static file checks only. They do not verify UEFN import. The user must perform the editor import check manually and record its result; no editor content is changed automatically.

## User-run UEFN check (deferred)

1. Run `write-editor-checklist --package-dir PACKAGE` and open the generated `UEFN_EDITOR_CHECKLIST.md`.
2. In UEFN, confirm the package dimensions, landscape transform, and version-specific import settings.
3. Import the 16-bit `heightmap.png` using the supported Landscape workflow.
4. Check the three known height samples, weightmap names, object coordinates, protected areas, and water.
5. Record the editor version, observations, pass/fail result, and any corrections in `UEFN_EDITOR_CHECKLIST.md`.

The tool did not perform these steps; the UEFN check is deferred to the user.

## Weightmap intermediates and editor checklist

`export-weightmaps --build-dir BUILD --output-dir DIR` derives one binary 8-bit grayscale PNG per biome label from a build's `biomes.png`, plus `weightmap_manifest.json` containing dimensions, layer names, unassigned count, sizes, and SHA-256 hashes. These are intermediate files only; the tool does not claim that UEFN accepts them or that they were imported successfully. The command returns an error when the build has no biome output.

`write-editor-checklist --package-dir PACKAGE` adds `UEFN_EDITOR_CHECKLIST.md` and records it in `manifest.json`. The checklist is user-run: it covers size and transform, 16-bit heightmap import, three known height samples, weightmap names, object coordinates, protected areas and water, and the UEFN version. It explicitly records that no UEFN check was performed by the tool. The editor run remains pending the user.

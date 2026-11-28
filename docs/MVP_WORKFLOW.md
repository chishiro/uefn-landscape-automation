# Phase 4 MVP workflow

Run:

```text
python src/landscape_tool.py build-world --world-config world.json --output-dir build/world
```

Outputs are `heightmap.png` (16-bit terrain), `objects.json` (versioned world
record and coordinates), `report.json` (placement, validation and correction
counts), `report.md` (human-readable report), `preview.png` (8-bit RGB review
image), and `sidecar.json` (config and heightmap SHA-256).

UEFN import checklist:

- [ ] Inspect the generated files and report.
- [ ] Import the 16-bit `heightmap.png` into the existing Landscape using the same transform.
- [ ] Place buildings, trees and rocks in the human UEFN editor using coordinates from `objects.json`.
- [ ] Check the report and inspect the result in the editor.

Nothing was verified in UEFN. The workflow is offline and does not modify UEFN.

## Saved configuration round trip

Export the exact configuration stored with a build, edit the exported JSON, and
build it into a new directory:

```text
python src/landscape_tool.py export-config --build-dir build/world --output world-edited.json
python src/landscape_tool.py build-world --world-config world-edited.json --output-dir build/edited
python src/landscape_tool.py verify-config-roundtrip --build-dir build/world --scratch-dir build/roundtrip
```

The verification command requires a new scratch directory and compares the
heightmap, object records, JSON report, and Markdown report. Inspect generated
files before any human UEFN import; this editor cannot edit heights in-page,
edit terrain, or import into UEFN.

# Generated terrain pipeline

The Phase 2 terrain pipeline generates a synthetic, seeded 16-bit PNG and then
feeds that PNG through the existing non-destructive seabed workflow. Replace
the placeholders below with paths appropriate to the local checkout:

```text
python src/landscape_tool.py generate-terrain \
  --terrain-config <TERRAIN_CONFIG.json> \
  --output <GENERATED_HEIGHTMAP.png> \
  --sidecar-output <GENERATED_HEIGHTMAP.json>

python src/landscape_tool.py generate \
  --input <GENERATED_HEIGHTMAP.png> \
  --config <JOB_CONFIG.json> \
  --output-dir <GENERATE_OUTPUT_DIR>

python src/landscape_tool.py validate \
  --input <GENERATED_HEIGHTMAP.png> \
  --candidate <GENERATE_OUTPUT_DIR/heightmap.png> \
  --config <JOB_CONFIG.json>
```

`generate-terrain` produces the requested PNG and a JSON sidecar containing
the source configuration, effective parameters, seed, and output SHA-256.
`generate` produces `heightmap.png`, `preview.png`, `difference.png`,
`report.json`, and `report.md`. `validate` prints validation statistics and
requires the candidate to match the configured algorithm exactly.

This workflow is offline and synthetic. Its output has not been verified in
UEFN. A human must inspect the generated files and perform any manual UEFN
import or editor verification.

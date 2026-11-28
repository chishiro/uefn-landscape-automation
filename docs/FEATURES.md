# Terrain features

The optional `features` configuration is an ordered, stable-ID collection of offline heightmap edits. Each feature has a world ID, `kind` (`mountain`, `lake`, or `ridge`), a world-centimetre `center_cm`, positive `radius_cm`, positive `amount_samples`, an integer `seed`, and optional numeric `extra` values. IDs use the same letters/digits/dash/underscore rule as world-model IDs.

FeatureSet operations (`add`, `remove`, `move`, `resize`, and `modify`) are immutable: each returns a new set and leaves the old set unchanged. IDs are unique. Features are applied in ascending ID order. Within a radius, the effect uses a smooth radial falloff; mountains raise samples, lakes lower them, and all output is clamped to the 16-bit range. Optional `extra.noise_amount_samples` and `extra.noise_scale` add deterministic seeded noise. A feature only changes samples inside its radius, and later overlapping features see the result produced so far.

`features.json` has schema version 1 and the form `{ "schema_version": 1, "features": [...] }`. The generated report includes the total, counts by kind, and IDs. The key is opt-in; omitting it preserves the existing output file set and output bytes.

These are heightmap edits only. They do not create, modify, import, or launch UEFN assets, Landscape proxies, actors, or materials. Inspect generated files before any human-led UEFN import.

## Feature history and CLI

`FeatureHistory` provides feature-level undo/redo without storing sample grids. Each patch is a small dictionary containing `operation`, `before`, and `after`; the before and after values contain only the one feature affected (or `null` for add/remove). History JSON uses schema version 1 and stores the current `FeatureSet` plus undo and redo patch stacks.

The offline editor is invoked as `python src/landscape_tool.py edit-features --features FILE --history FILE COMMAND`. Commands are `add --json '{...}'`, `remove --id ID`, `move --id ID --x-cm X --y-cm Y`, `resize --id ID --radius-cm R`, `modify --id ID --amount-samples N`, `undo`, `redo`, and `show`. Mutating commands atomically replace the feature file and save the history file. Errors are returned as JSON with an `error` key and exit status 1.

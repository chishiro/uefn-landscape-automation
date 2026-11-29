# Terrain features

The optional `features` configuration is an ordered, stable-ID collection of offline heightmap edits. Each feature has a world ID, `kind` (`mountain`, `lake`, or `ridge`), a world-centimetre `center_cm`, positive `radius_cm`, positive `amount_samples`, an integer `seed`, and optional `extra` values. IDs use the same letters/digits/dash/underscore rule as world-model IDs.

FeatureSet operations (`add`, `remove`, `move`, `resize`, and `modify`) are immutable: each returns a new set and leaves the old set unchanged. IDs are unique. Features are applied in ascending ID order. Mountains raise the surface: positive `amount_samples` adds height with a smooth radial falloff. Ridges also raise the surface with a positive amount. A ridge with `extra.ridge_start_cm` and `extra.ridge_end_cm` (each a two-value world-centimetre list) uses the Euclidean distance to the closest point on that segment, with a radius limit and squared linear falloff: `amount_samples * max(0, 1 - d / radius_cm) ** 2`. A ridge without both endpoints keeps the previous radial behaviour around `center_cm` for backward compatibility; equal endpoints are equivalent to that zero-length radial ridge. Lakes lower the surface to a flat water level inside their radius: positive `amount_samples` is the depth, and the result is never above the surrounding level. All output is clamped to the 16-bit range. Optional `extra.noise_amount_samples` and `extra.noise_scale` add deterministic seeded noise. A feature only changes samples inside its radius, and later overlapping features see the result produced so far.

`features.json` has schema version 1 and the form `{ "schema_version": 1, "features": [...] }`. The generated report includes the total, counts by kind, and IDs. The key is opt-in; omitting it preserves the existing output file set and output bytes.

These are heightmap edits only. They do not create, modify, import, or launch UEFN assets, Landscape proxies, actors, or materials. Inspect generated files before any human-led UEFN import.

## Feature history and CLI

The preview feature panel lists mountain and lake features and exports `feature_edits.json` as `{ "schema_version": 1, "features": [...] }`. It edits only centres, radii and amounts; no feature can be added or removed in write-back. Run `apply-feature-writeback --build-dir BUILD --edits FILE --output-dir NEW_BUILD` to recompute from the same feature code as `build-world` and revalidate objects. This is not verified in UEFN.

`FeatureHistory` provides feature-level undo/redo without storing sample grids. Each patch is a small dictionary containing `operation`, `before`, and `after`; the before and after values contain only the one feature affected (or `null` for add/remove). History JSON uses schema version 1 and stores the current `FeatureSet` plus undo and redo patch stacks.

The offline editor is invoked as `python src/landscape_tool.py edit-features --features FILE --history FILE COMMAND`. Commands are `add --json '{...}'`, `remove --id ID`, `move --id ID --x-cm X --y-cm Y`, `resize --id ID --radius-cm R`, `modify --id ID --amount-samples N`, `undo`, `redo`, and `show`. Mutating commands atomically replace the feature file and save the history file. Errors are returned as JSON with an `error` key and exit status 1.

# Terrain features

The optional `features` configuration is an ordered, stable-ID collection of offline heightmap edits. Each feature has a world ID, `kind` (`mountain`, `lake`, or `ridge`), a world-centimetre `center_cm`, positive `radius_cm`, positive `amount_samples`, an integer `seed`, and optional numeric `extra` values. IDs use the same letters/digits/dash/underscore rule as world-model IDs.

FeatureSet operations (`add`, `remove`, `move`, `resize`, and `modify`) are immutable: each returns a new set and leaves the old set unchanged. IDs are unique. Features are applied in ascending ID order. Within a radius, the effect uses a smooth radial falloff; mountains raise samples, lakes lower them, and all output is clamped to the 16-bit range. Optional `extra.noise_amount_samples` and `extra.noise_scale` add deterministic seeded noise. A feature only changes samples inside its radius, and later overlapping features see the result produced so far.

`features.json` has schema version 1 and the form `{ "schema_version": 1, "features": [...] }`. The generated report includes the total, counts by kind, and IDs. The key is opt-in; omitting it preserves the existing output file set and output bytes.

These are heightmap edits only. They do not create, modify, import, or launch UEFN assets, Landscape proxies, actors, or materials. Inspect generated files before any human-led UEFN import.

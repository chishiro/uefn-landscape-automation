# Unified surface queries

`surface_registry` exposes every surface source at an XY position. Sources are the existing heightmap ground, cave floor and ceiling results, lake/sea water cells, bridge decks, and building object tops. Adapters preserve the source records and add a source name.

Surface kinds are ground, cave floor, cave wall, cave ceiling, building floor, building roof, bridge deck, water surface, and water bed. Water is not standable. Building roofs and bridge decks are standable; object tops for other object kinds are not emitted.

Queries return all matching surfaces, sorted by height. With `direction="down"`, a reference height keeps surfaces at or below it and sorts highest first. With `direction="up"`, it keeps surfaces at or above it and sorts lowest first. A missing reference height disables height filtering. Kind, standability, and result-count filters are applied after collection.

`nearest_standable` selects the standable result closest to its explicit reference height and raises `SurfaceNotFound` when none exists. `check_surface_consistency` reports sample points where standable surfaces from different sources differ by more than its tolerance, so a bridge or object mismatch is visible.

No surface is chosen as “the” ground without an explicit reference height. Consumers must make that choice deliberately when multiple surfaces overlap.

## Registry-based constraint checks

Constraint checks can query the unified registry rather than assuming the first
surface is ground. For each footprint sample, the check selects the standable
ground-like surface nearest to the object's base height, using the registry's
source name in diagnostics. This lets objects on terrain and bridge decks use
their respective surfaces while building roofs above an object are excluded.

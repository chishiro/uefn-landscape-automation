# Shared world model

This increment defines a small, serializable spatial model for future world
generation work. It is independent of the existing heightmap processor and
does not import, edit, or launch UEFN.

## Coordinates and units

`Frame.origin_xy_cm` is the world-space position, in centimetres, of local
coordinate `(0, 0)`. `unit_cm` is the world distance represented by one local
unit; it defaults to `100.0`, so one sample/local unit is one metre in the demo
transform. `world_to_local` subtracts the origin and divides by the unit;
`local_to_world` performs the inverse arithmetic. Z values and object positions,
pivot offsets, and bounds are in centimetres. Rotations are degrees. Scale is a
positive dimensionless triplet.

## Records

`Bounds` stores inclusive three-dimensional `min_xyz` and `max_xyz` values and
supports containment, intersection, union, and non-negative expansion.
`ObjectRecord` has a stable ID, a free-form kind string, position, rotation,
positive scale, pivot offset, XY footprint half-extents, fixed/protected flags,
and IDs of dependencies. IDs use only letters, digits, `-`, and `_`. Its
`bounds_xy()` result is an axis-aligned rectangle around the position using the
footprint extents; rotation is currently not applied.

The `SurfaceKind` enum names the planned surface categories: ground, cave floor,
cave wall, cave ceiling, building floor, building roof, bridge deck, water
surface, and water bed.

## Surface queries

`surface_query.SurfaceSet` stores one or more surfaces at each local grid
position and queries them using world centimetres through a `Frame`. Results
are ordered from lowest to highest; callers can filter by kind, height, and
standability, or select the nearest standable surface to a reference height.
`HeightmapGround` adapts a 16-bit sample grid into ground surfaces and computes
unit, Z-up normals from the configured transform.

Configuration files may include the optional top-level `world_model_version`.
If present, it must be `1`; absent keys retain the existing configuration
behaviour.

## Version rule

Serialized `WorldRecord` data includes `version`, currently `1`, plus a frame
and object list. Object IDs must be unique, and every dependency must reference
an object in the same record. Unknown version numbers are rejected rather than
silently interpreted. `to_dict()` and `from_dict()` provide the JSON-compatible
round trip.

Not implemented yet: caves, buildings, bridges, and water generation (their
surface kinds exist, but they are not generated yet); spatial indexing,
collision or terrain fitting, rotation-aware footprints, object placement,
UEFN integration, actor/proxy editing, and any automatic import or re-import
workflow.

# Offline 3D meshes

Phase 16 adds a small standard-library mesh layer. `Mesh` stores finite
centimetre-space vertices and indexed polygon faces. The builders currently
emit triangles, with counter-clockwise winding viewed from outside.

`parametric_building` creates a rectangular building with four walls, a
bottom, and a gable roof. The roof ridge runs along the depth axis and its
height is added to the wall height. `cave_voxel_boundary` walks a rectangular
`(z, y, x)` boolean volume and emits two triangles for every exposed cell
face. Shared corner vertices are reused, so a closed block volume is
watertight. This is deliberately not marching cubes: the result is blocky,
and smoothing or marching-cubes surfaces are a known limitation.

`voxelise_capsule` samples cell centres against a capsule's point-to-segment
distance and can feed the voxel boundary builder. `write_obj` writes a new
Wavefront OBJ with 1-based face indices and refuses to overwrite an existing
file.

## Roads and bridges

`road_strip_mesh` creates a flat, upward-facing strip along a polyline, with
the requested width and deck clearance. `bridge_deck_mesh` creates a closed
rectangular-prism deck between two 3D span endpoints. `shore_loop` returns
the boundary edges of a lake-cell set as XY segments, suitable for a line-only
OBJ or outline checks.

Road and bridge meshes are geometry only: they do not perform slope-aware cut
or fill, terrain grading, collision work, or route generation.

## Lakes

`lake_surface_mesh` creates one shared-vertex quad per lake cell at a constant
water level. It emits flat tops only; no lake bed or side walls are produced.

All road, bridge, and lake meshes are offline OBJ geometry and none has been
verified in UEFN.

These are offline geometry outputs only. No UEFN asset is created, imported,
edited, or verified.

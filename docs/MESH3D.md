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

## Cave surface smoothing

`taubin_smooth` applies Taubin smoothing: each iteration moves vertices toward
the average of their face-edge neighbours with a shrinking step `lam`, then an
inflating step `mu`. The defaults are `lam=0.5` and `mu=-0.53`; iterations are
limited to 0 through 200, with `lam` in (0, 1), `mu` in (-1, 0), and `mu` less
than `-lam`. `vertex_neighbours`, `mesh_volume`, and `mesh_stats` expose the
neighbour and measurement primitives.

Smoothing preserves vertex count, face list, and topology, but the resulting
shape is an approximation rather than an analytically accurate capsule.
Volume change is reported. In the measured 64 by 32 by 32, 10 cm-cell capsule
benchmark, 50 iterations took 1.102585600 seconds and changed volume by
1.921472%; see [the full benchmark](benchmarks/cave_smoothing.md).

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

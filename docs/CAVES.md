# Caves

The Phase 6 first increment represents underground space as a limited volume made
of capsules. Each capsule is a line segment between world-space points `a` and
`b` (X, Y, Z in centimetres), expanded by a positive `radius_cm`. A cave is a
stable ID and one or more capsules, allowing a path with branches.

Vertical extents are sampled at a configurable 50 cm step by default. Therefore
floor and ceiling interval ends are approximate to within one sampling step;
they are not an exact mesh or collision boundary.

For each grid cell, the model produces `cave_floor` (upward normal, standable)
and `cave_ceiling` (downward normal, not standable) surfaces, both tagged with
the cave ID. Merging keeps every existing ground surface and appends cave
surfaces at the same position; no ground surface is replaced.

The heightmap cannot represent caves, so cave geometry is emitted as a separate
volume (`caves.json`) and does not alter terrain, placement, or correction.
UEFN Fort Underground Volume and Landscape Visibility are not used, configured,
or verified by this implementation.

# Roads and bridges

Roads are an opt-in Phase 7 feature. Each road is routed on the heightmap grid
with A* over the eight neighboring cells. A step's cost is its horizontal
distance plus a slope-proportional penalty. A step is rejected when its grade
exceeds `max_grade_deg`, and water cells are forbidden. The straight-line
distance heuristic is admissible, so the route remains deterministic with the
fixed neighbor order.

Water crossings are reported as bridge deck spans only when the contiguous
water span has land at both ends and is no longer than 60 cells. The records
use the `bridge_deck` kind and include the ground heights at both ends. Missing
land ends and longer spans are unresolved and remain visible in `roads.json`
and the reports; they are never silently accepted.

Road generation does not modify or flatten the terrain. It writes paths and
bridge deck records only. UEFN road actors, spline tools, meshes, and editor
placement are not used or verified. A human must inspect generated files
before any manual UEFN workflow.

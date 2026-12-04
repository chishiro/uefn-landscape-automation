# Spatial constraint detection

This Phase 3 increment detects spatial problems in an offline world record. It
does not correct objects or terrain. It uses centimetres for positions,
footprints, heights, penetration, float distance, overlap depth and sea level;
slopes are reported in degrees; contact ratio is dimensionless.

For each object, a regular grid is sampled inside its rotated XY footprint.
Contact uses the drawn rotated footprint; `aabb_xy` is only a broad-phase bound
and must not be used as a contact decision. A derived local footprint estimate
from an AABB and yaw is valid only when that AABB comes from the drawn
geometry alone; collision or attached geometry makes the estimate invalid.
The contact base is normally `position.z + pivot_offset.z`. An
`ObjectRecord.contact_bottom_offset_cm` may provide a measured alternative,
making the contact base `position.z + contact_bottom_offset_cm`. It must be
finite and measured from the drawn bottom geometry; it is not read
automatically from UEFN. At every sample the ground height and normal are
queried. Maximum penetration is the greatest amount the base is below ground;
maximum float is the greatest amount it is above ground.
Contact ratio is the fraction of samples within the penetration and float
tolerances. The maximum normal-to-vertical angle is the slope. A submersion is
reported when both the ground sample and object base are below the supplied sea
level. Missing ground is reported as a float violation with a clear detail.

The optional `submersion_exceptions` config list defaults to empty. Each entry
must be `{"object_id": "id"}` and may include a string `reason` and boolean
`enabled` (default `true`). Object IDs must be non-empty and unique. An enabled
exception suppresses submersion only when every footprint sample has both the
object base and the selected ground below sea level. Partial submersion still
reports a violation. `ObjectRecord.role` controls full-submersion policy:

| Role | Full submersion |
| --- | --- |
| `visual` (default) | Reports a violation |
| `hidden_device` | Allowed |
| `underwater_visual` | Allowed |

All roles still report partial submersion. The optional exception list remains
an explicit per-object override for full submersion. For example:

```json
"submersion_exceptions": [
  {"object_id": "reef-rock-01", "reason": "intentionally submerged", "enabled": true}
]
```

Registry-based checks use the unified surface registry for each footprint
sample. They select the standable ground-like surface nearest to the object's
base height (`reference_height_cm`), rather than assuming `surfaces[0]` is
ground. Bridge decks can therefore support objects at deck height, while an
overhead building roof does not become the ground for an object below it.
Positive-height objects are also registered as standable top faces at
`base + height_cm * scale.z`; building floors and bridge decks use rotated
footprint geometry for exact containment, and the object being checked is
excluded. Trees and rocks continue to resolve against ground-like surfaces.

Object collisions use a sorted sweep on X with AABBs as a broad phase, followed
by a separating-axis test on the exact rotated rectangular footprints and a
strictly positive Z-range overlap test. Exact touching is not a collision. The
measured collision depth is the smaller overlap depth. Protected intrusion is reported when an unprotected
object's XY rectangle intersects a protected `world_model.Bounds` region.

The default per-kind tolerances are design choices, not measured UEFN data.
Kinds not listed below use the `Tolerance` defaults of 48 cm for penetration
and 48 cm for float:

| Kind | Penetration (cm) | Float (cm) | Contact | Slope (deg) | Submersion | Float allowed |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| building | 20 | 20 | 0.8 | 10 | no | no |
| tree | 50 | 20 | 0.0 (trunk base only) | 35 | no | no |
| rock | 80 | 30 | 0.3 | 60 | no | no |
| bridge | 20 | 500 | 0.0 | 15 | yes | yes |
| unclassified (default) | 48 | 48 | 0.5 | 25 | no | no |

## Correction

Correction is separate from detection and always runs validation again afterward.
Objects with penetration or float violations may be moved vertically so their
base meets the rounded mean sampled ground height. The correction base uses
`position.z + contact_bottom_offset_cm` when that measured offset is set;
otherwise it uses `position.z + pivot_offset.z`. Fixed objects are not moved.
Building footprints may be flattened by lowering samples, when explicitly
allowed. The optional `terrain_edit` config object has `allow_lower` and
`allow_raise` keys, both defaulting to `false`; each permits only its named
terrain direction. Existing top-level `allow_flatten` behavior is unchanged.
Tree, rock, and other footprints never raise samples. Slope,
submersion, protected-region, and other remaining violations are unresolved and
remain failures. UEFN output and editor behavior have not been verified;
generated data remains for human inspection before any manual import.

The optional per-world `terrain_min_z_cm` key must be a finite number and is
island-specific. When set, geometry below this value is treated as hidden and
is not terrain: standable ground-like surfaces below it are ignored by registry
checks and never count as terrain support. When omitted, existing behavior is unchanged.

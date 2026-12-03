# Spatial constraint detection

This Phase 3 increment detects spatial problems in an offline world record. It
does not correct objects or terrain. It uses centimetres for positions,
footprints, heights, penetration, float distance, overlap depth and sea level;
slopes are reported in degrees; contact ratio is dimensionless.

For each object, a regular grid is sampled inside its rotated XY footprint.
The pivot base is `position.z + pivot_offset.z`. At every sample the ground
height and normal are queried. Maximum penetration is the greatest amount the
base is below ground; maximum float is the greatest amount it is above ground.
Contact ratio is the fraction of samples within the penetration and float
tolerances. The maximum normal-to-vertical angle is the slope. A submersion is
reported when both the ground sample and object base are below the supplied sea
level. Missing ground is reported as a float violation with a clear detail.

Registry-based checks use the unified surface registry for each footprint
sample. They select the standable ground-like surface nearest to the object's
base height (`reference_height_cm`), rather than assuming `surfaces[0]` is
ground. Bridge decks can therefore support objects at deck height, while an
overhead building roof does not become the ground for an object below it.

Object collisions use a sorted sweep on X followed by exact axis-aligned XY
rectangle and Z-range overlap checks. The measured collision depth is the
smaller XY overlap. Protected intrusion is reported when an unprotected
object's XY rectangle intersects a protected `world_model.Bounds` region.

The default per-kind tolerances are design choices, not measured UEFN data:

| Kind | Penetration (cm) | Float (cm) | Contact | Slope (deg) | Submersion | Float allowed |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| building | 20 | 20 | 0.8 | 10 | no | no |
| tree | 50 | 20 | 0.0 (trunk base only) | 35 | no | no |
| rock | 80 | 30 | 0.3 | 60 | no | no |
| bridge | 20 | 500 | 0.0 | 15 | yes | yes |

## Correction

Correction is separate from detection and always runs validation again afterward.
Objects with penetration or float violations may be moved vertically so their
base meets the rounded mean sampled ground height. Fixed objects are not moved.
Building footprints may be flattened by lowering samples, when explicitly
allowed; tree, rock, and other footprints never raise samples. Slope,
submersion, protected-region, and other remaining violations are unresolved and
remain failures. UEFN output and editor behavior have not been verified;
generated data remains for human inspection before any manual import.

The optional per-world `terrain_min_z_cm` key must be a finite number and is
island-specific. When set, geometry below this value is treated as hidden and
is not terrain: standable ground-like surfaces below it are ignored by registry
checks and never count as terrain support. When omitted, existing behavior is unchanged.

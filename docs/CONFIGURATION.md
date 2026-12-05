# JSON configuration reference (schema_version 1)

Pass the path to `--config`. See `examples/demo_config.json` for a complete executable example. **All distances are metres unless the key contains `_cm`; all samples are integer 16-bit height values (0–65535).**

## Required settings

| Key | Meaning |
| --- | --- |
| `schema_version` | Must be `1`. |
| `name` | Optional human-readable job name. |
| `input.allow_8bit_scaling` | Optional boolean, default `false`. When `true`, accepts 8-bit grayscale PNG input and scales every sample by `257` (`0`→`0`, `255`→`65535`). 8-bit input has only 256 height steps; expect terracing on the imported landscape. |
| `landscape.row_zero_world_y` | **Required**: `"min"` if image row 0 corresponds to the minimum world Y, `"max"` for maximum. Not auto-inferred. |
| `landscape.transform.origin_xy_cm` | `[world_x, world_y]` for the **minimum-X/minimum-Y pixel** (in cm), even if image row 0 is at maximum Y. Does not implicitly equal UEFN Landscape actor Location. |
| `landscape.transform.location_z_cm` | World Z offset of landscape (cm) for report conversion. |
| `landscape.transform.scale_xyz_cm` | `[step_x, step_y, scale_z]`: horizontal world centimetres between pixel centres; positive nonzero Z scale used in Unreal Landscape sample-to-Z formula. |
| `ocean.sea_level_sample` | Heightmap elevation sample representing desired sea surface. Set **explicitly** using your Landscape transform and intended ocean world Z, not a constant copied from another island. |
| `ocean.land_threshold_offset_samples` | A sample above `sea_level_sample + offset` is classified as land and copied unchanged. Default is *not* inferred: specify it. |
| `operation.type` | Must be `"deepen_seabed"` in this release. |
| `operation.shore_start_m` | At/inside this distance to land, extra shoreline deepening is zero. |
| `operation.shore_full_depth_m` | At or beyond this distance to land, shoreline deepening reaches full extra depth. Must exceed `shore_start_m`. |
| `operation.shore_extra_samples` | Maximum additional **samples** subtracted because of shoreline distance. |
| `operation.boundary_start_m` | Within this distance of an image edge, boundary deepening has its full amplitude. |
| `operation.boundary_end_m` | At/beyond this distance of an edge, boundary deepening is zero. Must exceed `boundary_start_m`. |
| `operation.boundary_extra_samples` | Maximum additional **samples** subtracted because of map-edge distance. |
| `operation.edge_target_sample` | A target ceiling for editable water pixels on the outermost image border. Only lowers; will never raise an already lower source sample. Must be below the sea level. |
| `protected_regions` | Optional array of shapes to preserve bit-exactly (see below). |
| `orientation_checks` | Optional control points to independently verify row orientation against measured world Z values (see below). |
| `terrain_min_z_cm` | Optional finite per-world Z value in centimetres. When set, geometry below this value is treated as hidden and is not terrain support during registry-based world checks. |
| `submersion_exceptions` | Optional per-object full-submersion exceptions; each entry has `object_id`, optional `reason`, and optional `enabled` (default `true`). |
| `contact_judgement` | Optional switchable contact policy. `contact_judgement.methods.aabb.enabled` and `contact_judgement.methods.render.enabled` both default to `true`; they may not both be disabled. |
| `validation.require_all_edges_below_sea` | `true` by default; if enabled, fail when even one border pixel is at/above the sea sample. No automatic rewriting of land/protected borders to force a pass. |

### Mapping sample values to world height

For Unreal Landscape using the configured Z scale:

```
world_z_cm = location_z_cm + (height_sample - 32768) * scale_z / 128
height_sample = 32768 + (world_z_cm - location_z_cm) * 128 / scale_z
```

Round a calculated input sea-level sample to a valid integer after checking the source landscape's transform. **A `sea_level_sample` is not a Water Body actor reading.** The ocean/water actor itself is not inspected or changed by the tool.

### Pixel coordinate mapping

Let width/height be the PNG dimensions and `u, v` the pixel column/row (0-indexed). Let `(ox, oy) = origin_xy_cm` and `(sx, sy) = scale_xyz_cm[:2]`.

```
world_x_cm = ox + u * sx
world_y_cm = oy + v * sy            # row_zero_world_y = "min"
world_y_cm = oy + (height-1-v) * sy # row_zero_world_y = "max"
```

A protected region's centre may be in **world centimetres** or **pixel coordinates**. The **radii are always metres** and calculated using the configured pixel dimensions. Correct XY scale is therefore essential.

### Protected regions

```json
"protected_regions": [
  {
    "name": "Central play zone",
    "shape": "ellipse",
    "coordinate_space": "pixel",
    "center": [252, 252],
    "radius_m": [45, 35]
  },
  {
    "name": "Important structure",
    "shape": "circle",
    "coordinate_space": "world_cm",
    "center": [0, 0],
    "radius_m": 20
  }
]
```

`circle` requires a positive numeric `radius_m`; `ellipse` requires a pair of positive `[radius_x_m, radius_y_m]`. Overlapping regions are merged. Pixels whose *centres* are inside a region are copied bit-for-bit, regardless of whether they are land or water.

### Optional orientation control points

```json
"orientation_checks": [
  {
    "world_xy_cm": [1000, 2000],
    "expected_z_cm": 125.0,
    "tolerance_cm": 5.0
  }
]
```

Each is a **known, independently measured source elevation** at a world XY coordinate, not a guessed coordinate. The tool samples the nearest pixel, converts it to world Z, and fails if its absolute difference from `expected_z_cm` is above `tolerance_cm`. It additionally reports the error for the opposite row direction as an aid; it never auto-flips an image. With no control points, report status is `configured_not_independently_verified`. If all supplied points also satisfy their tolerances under the opposite row direction, the result is `control_points_consistent_but_orientation_ambiguous`: both orientations remain plausible. Only when the supplied points distinguish the alternative is status `verified_against_supplied_control_points`. Even correctly distinguishing control points do not independently verify every UEFN actor, transform, or proxy.

## Detailed deepening algorithm

1. Classify original samples as `land = sample > sea_level_sample + land_threshold_offset_samples`. Land is permanently immutable.
2. Compute exact Euclidean distance of every pixel centre to the nearest source **land sample centre** using the configured physical X/Y step. Complexity is linear in total pixels using separable squared distance transforms.
3. For each editable (water and unprotected) pixel, compute `shore_extra_samples * smoothstep(shore_start_m, shore_full_depth_m, shore_distance_m)` and `boundary_extra_samples * (1 - smoothstep(boundary_start_m, boundary_end_m, boundary_distance_m))`.
4. Subtract the **maximum** of those two terms, rounded to the nearest sample; clamp to 0. At the outer border only, cap editable values to `edge_target_sample` without raising any pixel.
5. Verify land and protected samples are unchanged, no output value is raised, and (by default) every outermost sample lies below the configured sea sample. The separate `validate` CLI also re-runs the algorithm on the original PNG and requires exact pixel-for-pixel agreement with the candidate (`expected_mismatched_samples == 0`). On failure, exit nonzero without claiming success.

This operation **lowers** pre-existing water terrain; it does *not* expand the island, create beaches, replace collision meshes, paint layers, alter materials, or place/edit Water actors.

## Edge cases and troubleshooting

- **No land pixels above cutoff:** generation fails because shore distance cannot be defined. Inspect `sea_level_sample` and `land_threshold_offset_samples` rather than guessing.
- **Protected/land pixels on the border:** strict edge validation may fail. Review the geometry, whether an underwater border is intended, and whether you should preserve those border pixels. Disabling validation is an explicit last resort, not a recommended agent workaround.
- **Wrong row direction:** control points fail or preview appears flipped relative to the game. Correct the config and rerun from the original input; do not silently flip pixels.
- **Unexpected dark/flat output:** check whether you set the intended sea sample and pixel scales; look at `report.json` and difference preview.
- **Wrong pixel format:** export again as **non-interlaced, 16-bit, grayscale** PNG. A visually grayscale RGB PNG is not equivalent.
- **Output exists:** choose a new `--output-dir`, or explicitly use `--force` after review. The original `--input` cannot be overwritten.

## Contact judgement and submersion exceptions

Contact judgement has independent `aabb` and `render` methods under
`contact_judgement.methods`. Both switches default to enabled, and disabling
both raises `ValueError`. The AABB method uses bounds minimum Z, with the
enabled CrowdVolume actor-origin override for labels containing `CrowdVolume`.
The render method uses a visible bottom Z measurement loaded from
`render_measurements_path`, which may be a JSON or CSV file. The tool does not
analyze PNG pixels: a person or agent reads the visible bottom from a rendered
PNG and records the measurement in that file. Synthetic samples are in
[examples/contact_judgement](../examples/contact_judgement/).

For `Apollo_BigBush` foliage, use the special measurement rule when the AABB
bottom overstates the footprint: set the base to the lowest observed foliage Z
minus 60 cm, using horizontal traces from the sides at Z minus 40 cm and Z
minus 60 cm. This replaces the base measurement only; it does not change the
support-selection rule and is not a submersion exception. When AABB and render
results disagree, or a measured object appears deeply buried but visual review
shows acceptable contact, a visual-check-accepted exception may be recorded in
the evidence/notes. Do not alter the numeric measurement solely to make the
result pass.

Full-submersion exceptions are explicit per-object records. An enabled entry
suppresses only the full-submersion violation for its `object_id`; partial
submersion remains a violation. For example:

```json
"submersion_exceptions": [
  {"object_id": "reef-rock-01", "reason": "intentionally submerged", "enabled": true}
]
```

## Validate without generating

Use python src/landscape_tool.py validate-config --config examples/demo_config.json to check all available configuration rules without writing terrain output.

Contact judgement also accepts optional `exceptions` (`label`, `reason`, `enabled`), `special_measurements` (`label`, finite `base_z_cm`, `method`, `enabled`), and `excluded_labels` (`label`, `reason`, `enabled`) lists. Enabled exceptions report `EXCEPTION` while preserving computed values and ordinary totals exclude them; special measurements replace only the selected AABB base; enabled exclusions are not judged and report `EXCLUDED`. Labels are unique within each list and unknown keys, missing labels/reasons, and non-finite bases are rejected with indexed errors.


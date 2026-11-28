# Implementation review

## Phase 11 defect reproductions

| id | reproduction test name | before | after | files |
|---|---|---|---|---|
| a | `test_sample_to_cm_flat_ground` | fails | passes | coords, surface_query, world_build, agent_api |
| b | `test_height_cm_controls_z_bounds` | fails | passes | world_model, constraints |
| c | `test_rotated_scaled_bounds` | fails | passes | world_model |
| d | `test_half_cell_bilinear_height` | fails | passes | surface_query |
| e | `test_footprint_samples_include_edges` | fails | passes | constraints |
| f | `test_allow_flatten_rechecks_slope` | fails | passes | correction, constraints |
| g | `test_build_world_reports_placement_shortfall` | fails | passes | world_build |
| h | `test_update_world_returns_failure_after_revalidation` | fails | passes | landscape_tool |
| i | `test_empty_manifest_fails` | fails | passes | uefn_export |
| j | `test_world_input_validation` | fails | passes | world_model, world_build |
| k | `test_tolerance_override_reaches_validation` | fails | passes | placement, correction, constraints, world_build |
| l | `test_fixed_and_protected_records_unchanged` | fails | passes | correction, incremental |

| id | module | finding | severity | evidence | status |
| --- | --- | --- | --- | --- | --- |
| R1 | `src/surface_query.py` | `HeightmapGround` materialised one `Surface` and list per cell, causing quadratic object overhead. | high | `src/surface_query.py:62-84` (before review) | fixed: query-time height/normal evaluation preserves returned values; regression in `tests/test_surface_query.py:45-52`. |
| R2 | `src/world_model.py`, `src/constraints.py` | Collision broad-phase bounds ignored XY rotation, XY scale, and XY pivot offset. | high | `src/world_model.py:115-118` (before review); `src/constraints.py:40-57` | fixed: rotated scaled corners and pivot are included; regression in `tests/test_constraints.py:46-51`. |
| R3 | `src/surface_query.py` | Row orientation was implicit in ground queries, despite the documented `row_zero_world_y` convention. | medium | `docs/CONFIGURATION.md:43-49`; `src/surface_query.py:66-84` (before review) | fixed: optional `row_zero_world_y` defaults to existing `min` behaviour and flips row mapping/normals for `max`. |
| R4 | `src/placement.py`, `src/settlements.py` | Consumers depended on the eager implementation's private `surface_set` just to obtain a frame. | medium | `src/placement.py:35`; `src/settlements.py:16-19` | fixed: use the ground frame while retaining compatibility with other ground providers. |
| R5 | `src/landscape_tool.py`, `src/world_model.py` | The CLI configuration and shared `Frame` do not yet carry one end-to-end row-orientation field through every world-build API. | medium | `src/landscape_tool.py:148-156`; `src/world_build.py:79-90` | deferred: requires an explicit public world-config schema decision; defaults remain backward compatible. |
| R6 | `src/constraints.py` | Collision Z extents use the scalar Z scale as the current object-height model; full rotated 3D collision geometry is not represented. | low | `src/constraints.py:114-118` | accepted: the current `ObjectRecord` has no collision mesh or dimensions beyond the documented scalar model. |

## HeightmapGround measurement (1024 x 1024)

Measured with Python 3.11.8, `tracemalloc`, construction followed by one query, flat integer samples, and the repository's standard-library implementation:

| implementation | build + one query | peak tracemalloc |
| --- | ---: | ---: |
| eager per-cell `Surface` materialisation (baseline) | not captured before editing | not captured before editing |
| lazy query evaluation | 0.0072 s | 2.0 KiB |

The lazy implementation stores the supplied sample grid (which is already required by the caller) and creates only the queried `Surface`. The before-edit eager measurement was not captured, so no invented baseline is reported.

## Compatibility hashes

For the fixed 65 x 65 mountains configuration (seed 8), current tree versus main worktree:

| file | current | main | result |
|---|---|---|---|
| heightmap.png | `295583632ffb55c474ff45ec3ce2426f04cca9b307074a6e8b110bf9533ee0a1` | same | equal |
| objects.json | `75c1890fa1bc2ce1c2003321062d3c5f3c8d6ddabc10c8d2a0fab8dd3b5a8f7a` | same | equal |
| report.json | `02c8c9cd09882b45276d4fd3f2ad8041bfd24ec849bc374d7483e5287dbb043a` | `713b57f3bbe966a1b50c103091b26579ac3222f3b03cb2fae5a687a983839a26` | differs: tolerance/report semantics, intentional k |
| report.md | `3ed8f9900122da1ab8dda7edebfafac573ff65086d4c37ead63aa790af05fc19` | same | equal |

UEFN editor verification is deferred to the user; no editor import or private source asset was touched.

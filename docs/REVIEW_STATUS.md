# External review closeout

Statuses are copied from `docs/REVIEW.md`; no fixes are invented here.

## Phase 11 defects

| item | status |
|---|---|
| a | after: passes |
| b | after: passes |
| c | after: passes |
| d | after: passes |
| e | after: passes |
| f | after: passes |
| g | after: passes |
| h | after: passes |
| i | after: passes |
| j | after: passes |
| k | after: passes |
| l | after: passes |

## Review items

| item | status |
|---|---|
| R1 | fixed: query-time height/normal evaluation preserves returned values; regression in `tests/test_surface_query.py:45-52`. |
| R2 | fixed: rotated scaled corners and pivot are included; regression in `tests/test_constraints.py:46-51`. |
| R3 | fixed: optional `row_zero_world_y` defaults to existing `min` behaviour and flips row mapping/normals for `max`. |
| R4 | fixed: use the ground frame while retaining compatibility with other ground providers. |
| R5 | deferred: requires an explicit public world-config schema decision; defaults remain backward compatible. |
| R6 | accepted: the current `ObjectRecord` has no collision mesh or dimensions beyond the documented scalar model. |

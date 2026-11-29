# Batch edit API

Requests use `schema_version: 1` and an `operations` array. Operations are `object_add` (all object fields), `object_remove`, `object_move` (`id`, `position_cm`), `object_rotate` (`id`, `rotation_deg`), `object_scale` (`id`, `scale`), `feature_add` (`feature`), `feature_remove` (`id`), `feature_set_params` (`id`, `params`), `feature_move` (`id`, `centre_xy`), `feature_resize` (`id`, `radius_cm`), and `terrain_edit` (`shape`, `centre_xy`, `radius_cm`, plus `amount_cm` or `target_height_cm`). Optional fields are `request_id`, `expected_revision`, and `max_repair_rounds`.

Successful results contain `status`, `revision`, `operations_applied`, `affected_objects`, `affected_features`, `repaired_objects`, `unresolved_constraints`, `changed_cells`, and `terrain_effect`. Error results contain `status`, `error` (`code`, `operation_index`, `target_id`, `message`), `revision`, and `rollback`.

Error codes are `invalid_json`, `invalid_argument`, `io_error`, `revision_conflict`, `unknown_operation`, `unknown_id`, `duplicate_id`, `fixed_object`, `protected_region`, `protected_intrusion`, `constraint_violation`, `unresolved_constraint`, and `neighbour_changed`.

Commits write all changed files through a journal and replace them atomically. A failed replacement is recovered before the next execute, undo, redo, or CLI call. Rejected batches write nothing. Undo and redo use persisted full-byte object/feature history and sparse terrain patches; a new commit truncates redo history.

Dry runs validate and report planned changes without writing. `request_id` makes a previously committed request idempotent; `expected_revision` rejects stale requests. Terrain edits are local; auto-grounding and bounded repair affect the edited area. A repair that changes a neighbour outside that area is rejected. Moving or resizing a feature reports `terrain_effect: requires_rebuild`; terrain is not recomputed from features. Limits are no full terrain recompute from features, no NumPy backend, and history stores full bytes for objects/features but sparse patches for terrain.

CLI:

```bash
python src/landscape_tool.py batch-edit --build-dir build/world --request request.json
python src/landscape_tool.py batch-edit-undo --build-dir build/world
python src/landscape_tool.py batch-edit-redo --build-dir build/world
```

Python:

```python
from batch_edit import execute_batch, undo_batch, redo_batch
result = execute_batch("build/world", {"schema_version": 1, "operations": []}, dry_run=True)
```

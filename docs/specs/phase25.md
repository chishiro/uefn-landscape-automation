# Phase 25: AI agent operation surface

## Goal

Provide a small, compact, offline-only operation surface for agents without changing the existing CLI.

| Operation | Existing implementation |
| --- | --- |
| `describe_world` | `agent_api.get_bounds` / world loader |
| `plan_edit` | `batch_edit.execute_batch(..., dry_run=True)` |
| `apply_batch` | `batch-edit` / `batch_edit.execute_batch` |
| `validate` | `agent_api.validate_world_summary` |
| `undo` | `batch-edit-undo` / `batch_edit.undo_batch` |
| `redo` | `batch-edit-redo` / `batch_edit.redo_batch` |
| `export_summary` | compact world description |

Agent results use compact JSON by default: counts and bounds only, never a full heightmap or unbounded cell list. Lists are capped at 100 items.

Writes default to dry-run, require an explicit revision, never overwrite manual edits, and never call UEFN APIs. Generated output must remain offline and subject to the existing batch-edit protections.

Completion requires the dispatch table, documentation, packaging entry, focused tests, and the full test suite to pass; editor and runtime verification are not applicable.

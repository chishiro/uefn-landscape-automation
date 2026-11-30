# Phase 33: agent skills

## Operation mapping

| Agent operation | CLI command or function |
| --- | --- |
| `describe_world` | `agent_ops.describe_world` → `agent_api.get_bounds` |
| `plan_edit` | `agent_ops.plan_edit` → `batch_edit.execute_batch(..., dry_run=True)` |
| `apply_batch` | `batch-edit --build-dir BUILD_DIR --request REQUEST [--dry-run]` → `batch_edit.execute_batch` |
| `validate` | `agent_ops.validate` → `agent_api.validate_world_summary` |
| `undo` | `agent_ops.undo` → `batch_edit.undo_batch`; CLI `batch-edit-undo` |
| `redo` | `agent_ops.redo` → `batch_edit.redo_batch`; CLI `batch-edit-redo` |
| `export_summary` | `agent_ops.export_summary` → compact `describe_world` |

## Compact response contract

Responses are JSON and lead with status when present, counts, bounds, changed IDs, artifact paths, and the next human action as applicable. Never include a full heightmap or unbounded cell list. Every list is at most 50 items and the serialized response is less than 20,000 bytes. `query --compact` removes JSON whitespace without changing data.

## Verification checklist

- [ ] Confirm the command and flags with `python src/landscape_tool.py <command> --help`.
- [ ] Run generation in dry-run first and write to a new output directory.
- [ ] Check report status and validate generated candidates before human import.
- [ ] Supply and verify the current revision for writes; preserve protected and manual data.
- [ ] Inspect compact JSON size and list limits.
- [ ] Label UEFN editor/runtime checks as human and unverified unless separately performed.

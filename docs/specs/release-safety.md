# Release safety rules

This specification covers offline planning, synchronization, audit, batch edits,
pipeline generation, the CLI, and Agent API. It does not certify UEFN editor or
runtime behavior.

## Ownership and atomicity

`OwnershipTag` values are `PCG_GENERATED`, `TOOL_MANAGED`, and `USER_MANUAL`.
The saved owner is authoritative. Fixed and protected records may not be moved
or removed. Unknown, missing, or contradictory `owner`/`managed_by` fields are
protected and change-forbidden. Mutations must stay inside the configured
managed region. A complete batch is validated before the first mutation; a
rejected batch leaves its input unchanged.

## Revision and generation

Writes require the expected revision to match the current revision. Undo/redo
must not make an old plan valid merely by reusing a revision number: when a
plan carries `plan_generation` or a content hash, it must match the current
state. Legacy plans without a generation remain accepted only when the revision
matches; a supplied content hash is still checked.

World Audit computes its change count from add/update/remove records, never a
caller-supplied count. CLI and Agent API verdicts use the same operation
implementation. CLI stdout is compact AI-facing output; `--output` contains the
complete plan artifact.

## Planning and validation guarantees

PCG plans remain within the requested region, reject duplicate positions, and
apply minimum spacing consistently, including against manual records.
Pipeline coordinates, water distance, protected regions, and failure status are
derived from the shared terrain state. A failed world build makes the pipeline
fail. Terrain Suitability includes road preference; Seam Validation rejects
non-finite values.

## Enforcing tests

The rules above are enforced by `tests/test_pr161_review.py`,
`tests/test_phase34_safety.py`, `tests/test_phase35_integration.py`,
`tests/test_phase35_e2e_a.py`, `tests/test_phase35_e2e_b.py`,
`tests/test_phase35_e2e_c.py`, `tests/test_phase35_e2e_f.py`,
`tests/test_phase35_e2e_g.py`, `tests/test_phase35_e2e_h.py`,
`tests/test_agent_docs.py`, and `tests/test_stage_labels.py`.

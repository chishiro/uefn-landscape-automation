# Phase 31: Infrastructure Generation and World Sync

## Goal

Plan infrastructure paths on terrain as deterministic road, stairs, bridge, and
fence segments subject to slope limits. Reconcile two plans by stable segment ID,
detect ownership conflicts, and support a dry-run or in-memory apply without
double placement. This phase is offline and pure Python; it does not call UEFN.

## Completion criteria

- Infrastructure planning validates segment geometry, finite dimensions, bounds,
  slope samples, and revisions, returning stable ID order.
- World Sync produces add/update/remove/conflict sets by segment ID and never
  overwrites or removes `USER_MANUAL` content.
- Apply supports a default dry run and an explicit in-memory mutation only;
  conflicts are rejected and duplicate IDs are not created.
- Tests cover deterministic behavior, safety boundaries, packaging, and the
  absence of file or network I/O.

## Verification levels

The implementation and tests are **offline verified only**. UEFN editor,
runtime, import, PCG graph, and live-world synchronization are not verified.

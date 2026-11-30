# Phase 33: Production readiness (integration, safety, usability)

## Goal and non-goals

Phase 33 turns the existing offline capabilities into a coherent, reviewable production-readiness contract. Every promised workflow must be reachable from the normal CLI or Agent API and tested end to end against synthetic data.

This phase does not provide a UEFN real-machine connection, an official MCP connection, or real-machine performance measurement. Those remain deferred, as do any claims that an offline artifact is imported, rendered, or playable in UEFN.

## Completion rule for stages A–H

Each stage is complete only when its behavior is reachable through the normal CLI or Agent API and has an end-to-end test using a reproducible fixture. A unit test for an isolated helper, an index entry, or a stub is insufficient. Reports must distinguish **not implemented** from **not verified**. Offline verification is evidence for offline behavior only, never for UEFN editor or runtime behavior.

## A. Safety fixes

The external review defect register for this phase is:

1. Unknown or missing ownership was treated as writable instead of protected.
2. Dry-run planning could omit the same protected-data refusal enforced by apply.
3. Apply could proceed without an explicit expected revision.
4. A changed or mismatched ownership tag could be mistaken for tool ownership.
5. Stable IDs were not always sufficient to reject duplicate or conflicting records before mutation.
6. Rollback scope could be broader than the transaction and ownership scope.
7. Protection failures did not consistently produce an actionable reason and unchanged-state guarantee.

The governing principle is: **unknown owner is protected**. Dry-run and apply must both refuse protected data, including manual, missing, changed, unknown, fixed, and protected-region content. Neither mode may infer ownership from an asset name or silently downgrade a conflict. Rejected work is atomic: no source heightmap, private configuration, protected cell, or unrelated object may be written. End-to-end coverage must exercise matching ownership, unknown ownership, mismatched ownership, revision conflict, duplicate IDs, rollback, and dry-run/apply parity.

## B. Integration

The integration surface is one offline workflow, not a collection of isolated modules. The normal CLI and Agent API must provide an end-to-end path for:

- **Agent API:** describe, plan, apply, validate, undo, redo, and compact export-summary operations with schema-versioned JSON.
- **CLI:** dispatch the same operations, with dry-run as the safe default and explicit revision and output paths for writes.
- **PCG plan:** export and validate an offline placement plan with stable IDs, ownership, protected regions, density, spacing, revision, and rollback boundaries; no UEFN or network call.
- **Terrain material:** generate deterministic offline material masks and coverage reports, keeping material assignment to the human/editor boundary.
- **Gameplay checks:** run passability, reachability, route, occlusion, cave/connectivity, and entrance checks against generated terrain.
- **Infrastructure plan:** generate and reconcile roads, bridges, stairs, and fences with stable IDs and conflict-safe world-sync output.
- **Performance budget:** calculate deterministic chunk, LOD, instancing, and memory-budget estimates, labelled estimates rather than runtime measurements.

The stage test must invoke the CLI or Agent API and assert the resulting artifact, report, validation result, and safety behavior end to end.

## C. 3D editor

Reuse the existing offline `preview-3d` and its selection, movement, height brush, feature-panel, undo/redo, and export operations. Improve the diff preview so it visibly separates added, updated, removed, and conflict records, with counts and selectable IDs in the offline HTML output. Editing operations must retain bounded history, stable IDs, protected/fixed behavior, and validation/write-back boundaries. This is an offline preview and editor; it is not a UEFN renderer or live editor connection.

## D. Agent skills

The deliverable is actual, repository-tracked `SKILL.md` content for both Claude Code and Codex, with the same safety boundary and CLI/API contract. It must include the operation table, input/output schemas, dry-run and protected-data rules, verification labels, failure handling, and compact response examples. Responses should lead with status, counts, changed IDs, artifact paths, and the next human action; never expand heightmaps or large object lists into agent context. End-to-end skill tests must run the documented commands rather than only checking that text exists.

## E. World templates

Provide reproducible configuration files, each with a seed and explicit parameters, for: mountain, forest, island, city, RPG, exploration, and PvP. Each template must be synthetic, versioned, and safe to regenerate into a new output directory. For every template, generate through the normal CLI or Agent API, validate the result, and record the command, seed, pass/fail result, and known limitations. A template is not complete because a JSON file parses; its generation and validation path must pass.

## F. Integrated measurement under identical conditions

Use fixed fixtures, seeds, dimensions, Python version, backend selection, warm-up policy, and repeat count. Record speed, peak memory, numeric accuracy, operation count, output bytes, and real token counts where obtainable. Label each value explicitly as **measured**, **estimate**, or **proxy**; compact JSON bytes and character-count token approximations are not real token counts. CI records the environment and command lines. No offline result is presented as a UEFN runtime or real-machine measurement.

## G. Python 3.11 wheel and CLI smoke test

Build the wheel with Python 3.11, install it in a clean environment, and run the installed CLI help plus a synthetic generate/validate smoke test. Add this to CI if the runner supports it. If the environment cannot perform the build, installation, or smoke test, record the exact command and classify the result as **not verified**, not as passed. Preserve the standard-library fallback and do not make optional acceleration a required install dependency.

## H. Practical samples, README, specification, and final review

Add practical synthetic samples and reproducible commands, update README links and limitations, keep this specification aligned with implementation, and run a final review of changed files, safety boundaries, tests, reports, and documentation. The final review must list implemented, offline verified, not implemented, not verified, deferred, and not applicable items separately.

## Deferred (external)

- UEFN real-machine checks and import/runtime/editor verification.
- Official MCP connection and real UEFN PCG graph verification.
- Real-machine performance measurement.
- Phase 28 and Phase 29 real-machine parts.
- 4096x4096 remeasurement.


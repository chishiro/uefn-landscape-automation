# Phase 35: Intelligent world authoring

## Goal and non-goals

Phase 35 defines a deterministic, reviewable offline workflow for intelligent
world-authoring plans, audits, candidate ranking, validation, and previews.
The default behavior is read-only or dry-run. Any real change requires an
explicit revision and must pass the applicable protection, ownership,
constraint, and budget checks before it can be applied.

No UEFN real-machine connection, official MCP connection, or new AI model is
provided by this phase. It does not claim that an offline plan was
imported, rendered, or played in UEFN. Real-machine checks and external
integration remain deferred.

## Output contract

Default outputs are compact aggregates, top candidates, and diffs only. They
must never expand a full height array or full object list into a report or
Agent context. Detailed artifacts may be written to an explicitly requested
output path for human inspection, subject to the existing private-data and
source-heightmap boundaries.

## Stages A–H

### A. World Diff and Audit

Provide a deterministic diff and audit report with configurable change-volume
limits: maximum changed cells and maximum changed objects. Before any apply,
check protected regions and ownership; unknown, missing, manual, changed, or
mismatched ownership is protected. Reuse `infra_plan.diff_plans` and the
ownership rules from the PCG plan/bridge rather than inventing a second
conflict model. Report counts, top candidates, conflicts, reasons, and the
revision required for an apply.

Completion criteria: a CLI end-to-end test covers an allowed dry-run, each
volume limit, protected-region rejection, ownership conflict, revision
conflict, and compact diff output. Status label: **not verified** until that
end-to-end test exists and passes; implementation and offline verification are
reported separately.

### B. Terrain Suitability

Rank candidate regions using slope, height range, water distance, free area,
and road distance. Reuse `gameplay_checks.slope_grid_deg` and
`gameplay_checks.walkable_mask` for slope and walkability semantics. Return
deterministic region IDs, scores, metrics, and the top N candidates; do not
return the complete cell array by default.

Completion criteria: a CLI end-to-end test uses a synthetic fixture to verify
deterministic ranking, each suitability constraint, top-N limiting, and
compact output. Status label: **not verified** until the end-to-end test
passes.

### C. Terrain Seam Validation

Validate adjacent terrain tiles for height, coordinate, and boundary
consistency. Tile edges must match within a configured tolerance, with
orientation and units explicit in the report. Identify the tile pair, edge,
maximum discrepancy, tolerance, and actionable reason for every failure.

Completion criteria: a CLI end-to-end test covers matching edges, height
mismatch, coordinate mismatch, boundary mismatch, tolerance equality, and
compact failure reporting. Status label: **not verified** until the
end-to-end test passes.

### D. Seed Search

Search deterministic seeds against configured terrain conditions with both a
search-count limit and a compute budget: maximum evaluations and maximum
seconds. Return the best N seeds with their metrics, ranking, stopping reason,
and reproducibility parameters. A budget exhaustion is a bounded result, not
an implicit success.

Completion criteria: a CLI end-to-end test verifies deterministic ordering,
metric reporting, top-N limiting, evaluation-limit stopping, time-budget
handling, and no unbounded search. Status label: **not verified** until the
end-to-end test passes.

### E. World Health Check

Provide one command that reuses existing validation for broken references,
stale derived data (`terrain_state.derived_stale`), constraint violations,
and the performance budget through `perf_budget.check_budget`. The report
must distinguish errors, warnings, estimates, and unavailable checks, and
must retain the existing offline-versus-UEFN verification boundary.

Completion criteria: a CLI end-to-end test exercises a healthy fixture and
each failure category, including stale derived data and performance-budget
failure. Status label: **not verified** until the end-to-end test passes.

### F. Asset Replacement

Create a batch replacement plan that preserves grounding, pivot, dimensions,
collision, and ownership. Dry-run is the default. Conflicts, missing
metadata, incompatible dimensions, and ownership mismatches are reported and
never silently applied. Any apply requires an explicit revision and an
atomic, bounded change set.

Completion criteria: a CLI end-to-end test covers a compatible dry-run,
grounding/pivot/dimension/collision preservation, ownership conflict,
metadata conflict, revision conflict, and unchanged state after rejection.
Status label: **not verified** until the end-to-end test passes.

### G. Incremental PCG

Produce a regeneration plan from a changed region and its dependencies.
Preserve stable IDs and manual-placement protection using the existing
`pcg_plan` and stable-ID rules. Limit the plan to affected records and
dependencies, report retained/added/updated/removed/conflicted counts, and
never overwrite unknown or manual content.

Completion criteria: a CLI end-to-end test covers dependency expansion, stable
ID preservation, manual-placement protection, ownership conflict, bounded
region output, and dry-run/apply parity. Status label: **not verified** until
the end-to-end test passes.

### H. Integration

Expose the stages through CLI subcommands and Agent API operations, document
the corresponding Skills, and make the artifacts inspectable in the existing
offline 3D preview. Keep dry-run and compact-output defaults consistent across
all entry points. Add regression tests for safety and determinism plus
end-to-end CLI tests for every stage.

Completion criteria: each stage A–G has a CLI end-to-end test; the integration
surface has Agent API, Skills, and 3D-preview coverage; regression tests cover
limits, ownership, protection, revisions, stable IDs, and output compactness.
Status label: **not verified** until the complete integration suite passes.

## Verification labels

Every stage and deliverable must be labelled **implemented**, **verified
offline**, **CI verified**, or **not verified**. A passing offline test does
not imply UEFN editor or runtime verification. If a planned capability is not
implemented, say so explicitly rather than labelling it not verified.

## Deferred external work

- UEFN real-machine checks, import, editor, and runtime verification.
- Official MCP connection and real UEFN PCG graph verification.
- Real-machine performance measurement.

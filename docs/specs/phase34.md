# Phase 34: Release readiness (offline release candidate)

## Goal and non-goals

The goal is to define and verify the offline release-candidate contract for the
integrated world workflow. Phase 34 adds no new product features; it makes the
existing offline interfaces release-ready, reproducible, and honest about
verification boundaries.

The following remain explicitly out of scope and deferred: a UEFN real-machine
connection, an official MCP connection, real-machine performance measurement,
and any claim that offline results prove editor or runtime behavior.

## A. Safety

The release candidate must enforce the following boundaries:

- `infra_plan` validates remove and add operations atomically. A failed
  operation leaves the plan and its persisted state unchanged.
- `mcp_sim` rejects updates with an unknown owner, conflicting plans, duplicate
  IDs, a revision mismatch, or an owner outside the requested scope.
- `pcg_plan` rejects placements outside the configured region, duplicate
  coordinates, violations of minimum spacing, and violations of preset
  constraints.

### Completion criteria — stage A

| Criterion | Required status |
| --- | --- |
| Atomic `infra_plan` validation for remove and add | not verified |
| `mcp_sim` rejects all five unsafe update classes | not verified |
| `pcg_plan` rejects all four unsafe placement classes | not verified |
| Regression tests cover rejection and rollback behavior | not verified |

Every criterion must be labelled `implemented`, `verified-offline`,
`CI-verified`, or `not verified` in the final evidence. A stub, schema entry, or
index entry alone does not complete a criterion.

## B. Integration

`world_pipeline` must write real, inspectable artifacts to its output
directory:

- a PCG placement plan;
- a material weightmap;
- an infrastructure plan; and
- a verification result.

World origin, XY cell spacing, height, biome, sea level, water distance, and
protected regions must come from one shared data source: the world
configuration/terrain state. The pipeline must never report success after a
verification failure. Its process exit code and JSON status must agree for both
success and failure.

### Completion criteria — stage B

| Criterion | Required status |
| --- | --- |
| All four real artifacts are written to the output directory | not verified |
| Shared world configuration/terrain state supplies every listed field | not verified |
| Verification failure cannot be reported as success | not verified |
| CLI exit code agrees with JSON status | not verified |
| End-to-end artifact and failure-path tests pass offline | not verified |

## C. Usability

The Agent API must be reachable through the normal CLI, default to dry-run,
and require or expose an explicit revision. Existing CLI compatibility must be
preserved.

The release documentation must include install and placement steps for both
Claude Code and Codex skills. The `preview-3d` CLI must read an actual diff
plan and display it, rather than only a synthetic or empty example.

### Completion criteria — stage C

| Criterion | Required status |
| --- | --- |
| Agent API is reachable from the normal CLI | not verified |
| Dry-run is the default and explicit revision is supported | not verified |
| Existing CLI compatibility is preserved | not verified |
| Claude Code skill install and placement steps are documented and tested | not verified |
| Codex skill install and placement steps are documented and tested | not verified |
| `preview-3d` reads and displays a real diff plan | not verified |

## D. Verification

`benchmark_phase33_integrated.py` must separate time and memory measurements.
PNG byte comparison must be replaced by comparison of decoded height samples.
The wheel test must run the clean-virtual-environment CLI by absolute path and
exercise both `generate` and `validate`, not only `--help`. CI must cover both
the pure-Python path and the fast-backend path.

### Completion criteria — stage D

| Criterion | Required status |
| --- | --- |
| Benchmark reports time and memory as separate measurements | not verified |
| Heightmap comparison uses decoded height samples | not verified |
| Clean-venv wheel test invokes the CLI by absolute path | not verified |
| Wheel test exercises `generate` and `validate` | not verified |
| CI covers pure-Python and fast-backend paths | not verified |

## E. Release candidate

The release candidate must run the full regression suite, end-to-end suite, and
full test suite. It must include a practical sample generated from a
configuration through to output artifacts. At the release boundary,
`ROADMAP.md`, `PROGRESS.md`, and `README.md` must describe the same verified
scope and limitations.

### Completion criteria — stage E

| Criterion | Required status |
| --- | --- |
| Full regression suite passes | not verified |
| End-to-end suite passes | not verified |
| Full suite passes | not verified |
| Practical config-to-artifacts sample is generated and inspected | not verified |
| `ROADMAP.md`, `PROGRESS.md`, and `README.md` are updated consistently | not verified |
| Release evidence records commands, versions, exit codes, and limitations | not verified |

No stage is complete by a stub, placeholder, documentation index, or existence
of an output filename alone. Each final item must be labelled `implemented`,
`verified-offline`, `CI-verified`, or `not verified`, with evidence appropriate
to the label.

## Deferred (external)

- UEFN real-machine verification and connection.
- Official MCP connection.
- Real-machine performance measurement.
- 4096x4096 remeasurement.
- Formal Python 3.11 wheel verification outside CI.

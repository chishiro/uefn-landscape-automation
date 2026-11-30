# Phase 29: UEFN PCG and official MCP integration

## Goal

Define a cautious integration-validation phase for optional UEFN PCG and
official MCP capabilities. The offline processor remains authoritative for
terrain, constraints, revisions, and managed objects. No external API is
assumed to exist.

## Detection of supported features

At runtime, detect available official tools, toolsets, graph operations,
nodes, schemas, versions, and Python surfaces. Record each capability as
`DETECTED`, `AVAILABLE_BUT_FAILED`, `UNAVAILABLE`, `NOT_PROBED`, or `UNKNOWN`,
including the exact probe result. A name from documentation, a prior machine,
or a version number is not evidence. Any external UEFN or MCP identifier is
**to be verified by tool detection** before use.

## PCG graph generation and reuse

Prefer reusing a detected, approved graph and pass a versioned placement plan.
Graph generation or modification is allowed only after capability detection,
schema confirmation, and human-approved disposable test scope. Never invent a
graph, node, pin, tool, or method name. Offline plans remain usable when graph
support is unavailable.

## Batch operations

Batch requests must be bounded by plan revision and changed regions, use stable
placement keys, and return per-item results plus aggregate counts. Dry-run or
replay is preferred before any editor mutation. Partial failure retains the
plan and failure report and cannot be reported as synchronized state.

## Differential sync

Sync only changed regions between explicitly compatible revisions. A revision
mismatch, missing ownership tag, changed manual object, or unknown object is a
hard review condition. Refresh may replace only instances created by the same
PCG ownership namespace and source plan; it must not overwrite manual edits.

## Result validation

Validate returned identities, ownership tags, source plan/revision, bounds,
counts, protection exclusions, duplicate keys, and expected changed regions.
Record detected/failed/unavailable states separately from validation results.
Rollback is limited to the same transaction and ownership scope; if rollback
cannot be proven complete, stop and require human inspection.

## Ownership rules

Apply the Phase 25-2 separation: PCG-generated instances, tool-managed
objects, and user-manual objects have distinct namespaces and stable records.
Manual, untagged, missing, or mismatched objects are never silently deleted or
overwritten. Adoption or deletion requires explicit user approval and a
before/after transaction record.

## UEFN real-machine checks

**DEFERRED — UEFN REAL-MACHINE VERIFICATION.** No real-machine check is implied
by this document. It can begin only on an approved machine, in a disposable or
explicitly approved test area, after verified tool detection. Results must be
labelled independently from offline verification and simulated connection
results.

## Offline stages and completion criteria

1. **Offline contract checks** — validate schemas, units, revisions,
   ownership, protection, changed regions, and deterministic keys using
   synthetic data only.
2. **Offline differential planner** — produce bounded plans, detect conflicts,
   preserve manual records, and validate expected additions/removals without
   an editor connection.
3. **Simulated connection replay** — exercise detected/failed/unavailable
   result states, batch responses, partial failure, and rollback reporting with
   a clearly simulated label.
4. **Real-machine gate (deferred)** — only after tool detection, use the exact
   verified official interface; otherwise record `UNKNOWN` and leave this
   stage incomplete.

## Explicit API assumption statement

No official UEFN API, MCP API, PCG graph operation, node, toolset, or Python
surface is assumed. Every external identifier encountered during future work
must be marked **to be verified by tool detection** unless it is an existing
in-repository name, and unsupported capabilities must leave offline behavior
unchanged.

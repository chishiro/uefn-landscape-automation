# Phase 27: Integrated benchmark

## Goal

Create one integrated benchmark index listing every recorded benchmark with its
name, document path, scenario, environment (`local` or `CI`), measured or
estimate label, and verification status (`measured`, `estimated`, or `not
verified`). The index is an inventory of existing evidence; this phase does not
run heavy benchmarks.

## Completion criteria

- Every Markdown benchmark document under `docs/benchmarks/` is indexed.
- Each entry identifies its source document and concise evidence classification.
- The index generator is standard-library-only, deterministic, and covered by tests.
- No recorded result is presented as newly measured by this phase.

No number may be copied into the index without its source path. CI-only numbers
must be labelled `CI`. Out-of-environment items are deferred: UEFN runtime,
4096x4096 remeasurement, and the Python 3.11 wheel.

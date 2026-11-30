# Phase 24 — Correctness and Optional Vector Backends

## Goal

Fix correctness first, then optionally add NumPy/SciPy with a pure-Python fallback, and then vectorize in this order: distance transforms (coast/water), height conversion, slope, normals, biome classification, feature processing, FBM, and Value Noise. Keep tile processing. PCG Bridge (Phase 25-2) and UEFN MCP real-machine work (Phase 29) are out of scope. `docs/specs/pcg-integration.md` is design-only; it is not an implemented integration.

## Stages and completion criteria

- **A — correctness:** A1 regression tests reproduce each issue; A2 fixes them; A3 the full suite passes.
  - A-order: changing mountain/lake application order must not make full and local regeneration disagree (the reproducer currently differs in 28 cells).
  - A-union: `_union_bounds()` includes only changed features and manual edits; unchanged features do not expand the bounds.
  - A-copies: local regeneration makes at most one full-array copy of the region.
  - A-global: `considered_objects` uses a per-request counter; sequential or nested requests do not share counts.
  - A-region: `get_region_summary()` scans only the requested region; values match a whole scan restricted to that region.
- **B — optional backend:** record NumPy/SciPy availability; declare optional extras without making them required; support `auto`/`python`/`numpy`; explicitly requested unavailable backends raise a clear error.
- **C — distance transforms:** pure-Python coast and water distances remain the reference; add a vector implementation, numeric agreement tests, and measured best-of-three timing plus `tracemalloc` peak memory at 513×513 and 257×257.
- **D — vectorization:** one kind per stage for height conversion, slope, normals, biome classification, feature processing, FBM, and Value Noise. Each needs reference-equality, boundary, and same-seed reproducibility tests.

A backend that did not run is never marked verified. Measured values must be labelled measured. The external SciPy reference (513×513: pure Python 0.1821 s, SciPy 0.0180 s) is reference-only; the official benchmark runs after implementation.

Excluded: UEFN real-machine checks, external environment verification, and 4096×4096 remeasurement (which may be deferred).

## Residual fixes

- Benchmark grid-shape and separated timing/peak-memory reporting: implemented and Python-verified only; NumPy/SciPy execution is CI-pending because those packages are unavailable locally.
- NumPy Value Noise and FBM vectorization with reference hash parity: implemented and Python-verified only; NumPy speedup is deferred locally and no speedup is claimed.
- SciPy coast/water distance backend and anisotropic parity coverage: implemented and Python-verified only for the reference path; SciPy parity is CI-pending because SciPy is unavailable locally.
- CI dependency installation: implemented; CI-pending until the workflow runs.

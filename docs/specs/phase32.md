# Phase 32 — World Performance Optimizer

## Goal

Provide deterministic, offline estimates for world object performance: density
budgets per region, distance-based LOD tiers from a viewpoint, instancing
groups, memory-budget estimates, and streaming chunks. This phase does not
modify UEFN or measure runtime memory.

## Contract

Inputs are an object list with `x_cm`, `y_cm`, `asset_id`, and
`bytes_per_instance`, plus chunk, viewpoint, LOD, and budget settings.

Outputs contain per-chunk counts, LOD assignments, an estimated memory total,
and a budget verdict with reasons. Values reported as memory or performance
numbers are estimates, not measurements.

## Completion criteria

1. Define deterministic chunk assignment, including negative coordinates and
   exact boundaries.
2. Define ordered distance LOD assignment and an explicit out-of-range/culled
   indication.
3. Estimate instance memory using integer arithmetic and configured tier
   multipliers.
4. Report per-chunk density and total-memory budget failures with actionable
   reasons.
5. Cover the contract with standard-library unit tests and package the module.

## Verification scope

Verification is offline and pure Python. It covers deterministic calculations,
validation, and unit-test fixtures only. There is no UEFN runtime verification,
no editor integration, and no memory measurement inside UEFN. Every memory or
performance number must be labelled an estimate.

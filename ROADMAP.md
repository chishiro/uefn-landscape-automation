# Roadmap: UEFN procedural world generation and placement

## Final goal

A user specifies a few parameters or a short natural-language request, and the system generates, edits and re-places terrain, natural features, buildings and objects for UEFN. The system keeps terrain and objects consistent: no unintended sinking, floating, collision, submersion or blocked passages.

General-purpose 3D data infrastructure is not a goal in itself. Every technology choice is judged by its effect on UEFN world production: automation, production time and ease of editing.

## Constraints and decisions

- Backward compatibility: existing standard-library behaviour keeps working. Existing tests are not deleted or disabled.
- New features may use mature OSS. Heavy dependencies are optional extras. NumPy and SciPy are the first candidates, because pure Python is too slow for large grids.
- Do not re-implement established parsers, spatial indexes or geometry kernels without a documented reason.
- CPU only. No GPU requirement.
- UEFN: only official, supported features are relied on. Unofficial automation is not built. Anything that needs the UEFN editor to verify is marked unverified, with reproduction steps.
- Mark which items were verified by tests and measurement, and which were not.
- Tolerances (ground contact, penetration depth, collision accuracy) are defined per object type and tested.

## Revised phases (MVP first)

- **Phase 1 (current)**: baseline measurement of the existing implementation, regression checks, shared coordinate and unit conventions.
- **Phase 2**: parametric terrain generation (plains, mountains, hills, valleys, cliffs, islands, shore, seabed) from a seed, with editing of an existing heightmap. Start with fBm and ridged noise; add erosion only if measurements justify it.
- **Phase 3**: Spatial Constraint Engine: ground contact, floating, penetration, overlap, slope limits, submersion, protected regions. Broad-phase candidate search separated from precise checks.
- **Phase 4**: procedural placement of trees, rocks and simple buildings, with per-type placement rules and seeded, reproducible output.
- **MVP milestone (end of Phase 4)**: generate mountains and plains, place buildings, trees and rocks, detect and fix sinking, floating and collisions, and output a validation report.
- **Phase 5**: lakes, rivers and sea, with consistent flow, water surface and shoreline. Water Tools integration is considered, but no double excavation.
- **Phase 6**: caves, tunnels and underground spaces, limited to regions that need volume representation.
- **Phase 7**: roads, bridges, settlements and biomes.
- **Phase 8**: dependency-tracked update of affected objects only, with dry-run, diff, rollback.
- **Phase 9**: UEFN export and import procedure, agent-facing CLI and structured JSON, 3D and 2D previews.
- **Phase 10**: integration tests, performance evaluation, documentation.

Each phase must deliver something that works on its own.

## Approved execution order and additional work

Execute in this order: **Phase 25-2 → Phase 29 → Phase 25 → Phase 26 → Phase 30 → Phase 31 → Phase 32 → Phase 27 → Phase 28**.

1. **Phase 25-2 — PCG Bridge:** export and validate an offline placement-plan artifact with ownership and rollback boundaries; see [docs/specs/pcg-integration.md](docs/specs/pcg-integration.md).
2. **Phase 29 — UEFN official MCP:** detect and record supported official MCP capabilities, with real-machine evidence; see [docs/specs/phase29.md](docs/specs/phase29.md).
3. **Phase 25 — AI agent optimisation:** reduce agent-facing output while preserving schemas and correctness; see [docs/specs/phase25.md](docs/specs/phase25.md).
4. **Phase 26 — 3D editor and generation quality:** deliver verified editor-quality previews and generation improvements; see [docs/specs/phase26.md](docs/specs/phase26.md).
5. **Phase 30 — World Import:** import approved world artifacts with explicit validation and rollback; see [docs/specs/phase30.md](docs/specs/phase30.md).
6. **Phase 31 — World Sync:** reconcile offline and editor world state with ownership and revision safety; see [docs/specs/phase31.md](docs/specs/phase31.md).
7. **Phase 32 — Terrain Material Automation:** automate terrain-material assignment with measured, validated outputs; see [docs/specs/phase32.md](docs/specs/phase32.md).
8. **Phase 27 — Integrated benchmark:** measure end-to-end runtime, memory, output, and validation costs on fixed workloads; see [docs/specs/phase27.md](docs/specs/phase27.md).
9. **Phase 28 — UEFN real-machine verification:** complete reproducible human-reviewed editor verification; see [docs/UEFN_MANUAL_CHECKLIST.md](docs/UEFN_MANUAL_CHECKLIST.md).
10. **Asset Catalog:** produce a versioned catalog with stable IDs and validation; see [src/asset_catalog.py](src/asset_catalog.py).
11. **PCG Preset Library:** provide reusable, schema-validated PCG presets; see [docs/AGENT_SKILLS.md](docs/AGENT_SKILLS.md).
12. **PCG Bridge:** exchange supported placement plans while preserving ownership and rollback; see [docs/specs/pcg-integration.md](docs/specs/pcg-integration.md).
13. **UEFN official MCP:** expose only detected, supported official MCP operations with evidence; see [docs/specs/phase29.md](docs/specs/phase29.md).
14. **World Import:** validate and import approved artifacts without stale or partial state; see [docs/UEFN_EXPORT.md](docs/UEFN_EXPORT.md).
15. **World Sync:** reconcile revisions and conflicts with safe rollback; see [docs/specs/phase31.md](docs/specs/phase31.md).
16. **Terrain Material Automation:** assign materials reproducibly and validate coverage; see [docs/specs/phase26.md](docs/specs/phase26.md).
17. **Gameplay-aware Generation:** generate terrain and placements against gameplay constraints; see [docs/specs/phase30.md](docs/specs/phase30.md).
18. **Infrastructure Generation:** generate roads, bridges, utilities, and settlements with validation; see [docs/specs/phase31.md](docs/specs/phase31.md).
19. **World Performance Optimizer:** identify and reduce measured world-build bottlenecks; see [docs/specs/phase32.md](docs/specs/phase32.md).
20. **World Templates:** provide reproducible, versioned starting-world templates; see [docs/templates.md](docs/templates.md).
21. **AI Agent Skills:** provide tested, scoped skills for supported world workflows; see [docs/AGENT_SKILLS.md](docs/AGENT_SKILLS.md).

## Completion criteria (final)

| Criterion | Status |
| --- | --- |
| 1. Terrain of several types can be generated from parameters. | met by tests |
| 2. Partial edits of existing terrain are possible. | met by tests |
| 3. Lakes, rivers and sea can be generated and edited. | met by tests; UEFN verification deferred; Water Tools excluded from required criteria |
| 4. Caves, tunnels and underground spaces can be generated. | met by tests; UEFN not verified |
| 5. Buildings, trees, rocks, roads and bridges can be generated or placed. | met by tests; UEFN not verified |
| 6. Sinking, floating and collisions are detected and fixed. | met by tests; UEFN not verified |
| 7. Changes to terrain update the affected objects. | met by tests |
| 8. The same settings and seed reproduce the same world. | met by tests |
| 9. Before and after previews and a validation report are produced. | met by tests |
| 10. UEFN output and a reproducible import procedure are provided. | UEFN verification DEFERRED to user |
| 11. Backward compatibility is kept. | met by tests |
| 12. Performance is measured, not estimated. | measured |
| 13. An agent can operate the world through the CLI or the API. | met by tests; UEFN verification DEFERRED; MCP excluded from required criteria |

## Completed

See [PROGRESS.md](PROGRESS.md).

## Phase 34: Release readiness

- Stage A: verified offline; see [docs/stage-labels.md](docs/stage-labels.md).
- Stage B: verified offline; see [docs/stage-labels.md](docs/stage-labels.md).
- Stage C: verified offline; see [docs/stage-labels.md](docs/stage-labels.md).
- Stage D: CI verified (PR #150); see [docs/stage-labels.md](docs/stage-labels.md).
- Stage E: verified offline; see [docs/stage-labels.md](docs/stage-labels.md).

## Phase 35: release follow-up

Completion status (2026-12-01): Phase 35 A–H are CI verified per `docs/stage-labels.md`. The missing addon patch was not found in searched locations; spec-based fill was used. Incremental PCG output has no coordinates by default; `--include-coordinates` is opt-in. Real-machine UEFN/editor, official MCP/PCG capability, performance, 4096 remeasurement, and out-of-CI wheel checks remain deferred.

- A: CI verified (PR #157); see [docs/stage-labels.md](docs/stage-labels.md).
- B: CI verified (PR #157); see [docs/stage-labels.md](docs/stage-labels.md).
- C: CI verified (PR #157); see [docs/stage-labels.md](docs/stage-labels.md).
- D: CI verified (PR #157); see [docs/stage-labels.md](docs/stage-labels.md).
- E: CI verified (PR #157); see [docs/stage-labels.md](docs/stage-labels.md).
- F: CI verified (PR #157); see [docs/stage-labels.md](docs/stage-labels.md).
- G: CI verified (PR #157); see [docs/stage-labels.md](docs/stage-labels.md).
- H: CI verified (PR #157); see [docs/stage-labels.md](docs/stage-labels.md).

Deferred real-machine items are UEFN editor verification, official MCP, real performance measurement, 4096 remeasurement, and formal Python 3.11 wheel verification outside CI.

Phase 11 is complete offline. UEFN editor verification is deferred to the user; Water Tools and MCP are excluded from required criteria.

## Deferred

- UEFN editor verification (user, later)
- Water Tools (excluded from required criteria)
- MCP (excluded from required criteria)

## Additional requirements (approved)

- **Shared spatial model (Phase 1)**: one model for coordinate system, origin, units and transforms; surface types (ground, cave floor, wall, ceiling, building floor and roof, bridge deck, water surface, lake or sea bed); object position, rotation, scale and pivot; bounding box, footprint and collision geometry; a unique ID per object; dependencies between objects; fixed objects and protected regions; changed regions for incremental update; versioned data format. Interfaces must be extensible, but future features are not built ahead of need.
- **Surface abstraction**: ground height is never read from a heightmap alone. Queries select the surface explicitly, because several surfaces can exist at one XY position.
- **Constraint engine (Phase 3)**: contact is judged from the object shape, footprint, pivot, rotation, scale and terrain slope. Quantities reported: maximum penetration depth, maximum float distance, contact area ratio, slope angle, object-to-object collisions, submersion, protected region intrusion. Tolerances are configurable per object type. Detection, correction and re-validation are separate steps. Uncorrectable violations are reported as failures.
- **MVP workflow (end of Phase 4)**: 1) generate mountains or plains from a config file; 2) generate or place buildings, trees and rocks; 3) detect penetration, floating and collisions; 4) correct by moving or flattening; 5) re-validate after correction; 6) produce 2D and simple 3D previews; 7) export 16-bit PNG, required meshes and placement data; 8) provide an UEFN import procedure; 9) confirm reproduction from the same config and seed. Anything not verified in UEFN is not counted as verified.
- **Editing as a primary use case**: the config file is the design source of truth. Generated PNGs and meshes are outputs, not the source. The design must support changing mountain height, building size, forest density, lake size, river path and cave structure, while keeping IDs and placements of unaffected objects stable. Non-destructive editing, incremental update, undo and redo, and rollback are design goals for later phases.
- **Success metric**: reduction of world production and editing time in UEFN, and spatial consistency of the generated world. The number of supported 3D formats is not a metric.
- Continue the baseline measurement without interruption. Keep ROADMAP.md and PROGRESS.md up to date. Prioritise a working MVP over broad design. Optimise based on measurements only.

## Future phase: AI-agent token-efficiency optimisation (to start after the current goal)

Recorded at the user's request. Not started. Begins only after the current goal (Phases 12 to 18 as listed above) is complete. Scope is not to be expanded beyond this list.

Design rules that must hold throughout:

- Large 3D data is never expanded into an LLM context.
- Geometry, spatial queries, collision checks and automatic correction run locally.
- The CLI and the Python API are reusable by agents and by humans.
- Results are concise structured JSON.
- Incremental updates and stable object IDs are kept.

Planned items, each to be measured before and after (token count of the agent-facing output, not only run time):

1. Measure the output size in tokens (approximate by character count of the JSON) for each `query` operation and for `validate-world-edit`, `writeback-edit` and `verify-config-roundtrip`, on a fixed sample world. Record the baseline in `docs/benchmarks/agent_tokens.md`.
2. Define one output schema per operation (keys, units, error shape) in `docs/AGENT_API.md`, with a schema version, and reject extra keys in tests.
3. Add a compact mode (`--format compact`) that omits per-item lists beyond a limit and reports the truncation count, for `query`, `get_objects_in_bounds` and the validation reports.
4. Add a summary-first option for region queries (counts, min, max, mean, and only the top N violations by severity), so an agent can decide what to ask for next.
5. Add stable, short IDs in reports that map back to full object IDs through `objects.json`, to reduce repeated long strings.
6. Measure the token-count change against the baseline and record it. Keep only changes that reduce output size without removing information needed for correctness.
7. Only consider an MCP wrapper if a need is established; it is not part of this phase.

## Next concrete task

Phase closeout is complete for the offline work. Remaining items are handed to Phase 20 (NumPy and vectorisation, 4096 by 4096 measurement, wheel verification) and to the user (UEFN import check, deferred). See `docs/PHASE_STATUS.md` and `docs/REVIEW_STATUS.md`.

## Phase 20: AI Agent Performance and Token Efficiency

Phase 20 carries forward the unfinished performance work from Phase 12 and the export/agent-facing efficiency work from Phase 18. Existing implementations are verified and improved, not reimplemented.

- NumPy and SciPy introduction — excluded. Blocker: NumPy is not importable in this environment. Reproduction: install NumPy into a venv, then run `python -c "import numpy; print(numpy.__version__)"`.
- Vectorisation of numeric code (carried over from Phase 12) — excluded; depends on NumPy.
- Large-heightmap processing, including 4096 by 4096 performance measurement — done (PR #53, `docs/benchmarks/phase20_4096.md`, one run).
- Incremental update and cache — done for in-process repeated queries (PR #56, `docs/benchmarks/phase20_world_cache.md`); CLI one-process-per-call limit stated.
- Spatial index optimisation — done for bounds and nearest queries (PRs #54 and #55, `docs/benchmarks/phase20_spatial_grid.md`).
- CLI and Python API efficiency — partial (compact query JSON, PR #51; batch query file, PR #54; cached queries, PR #56). Deferred: a broader API redesign.
- Concise structured JSON (carried over from Phase 18) — partial (`--compact` on query, PR #51). Other commands unchanged.
- Batch edit API — deferred to the next phase. Reason: it changes edit command behaviour and needs a design decision on undo/redo semantics.
- Batch query API — done in Phase 20; included in the final test count.
- Agent Skills — done (`docs/AGENT_SKILLS.md`, PR #52, with a test that checks documented commands).
- Token and speed benchmarks — partial. Output size with length/4 approximation is recorded (PR #52). Excluded: a real tokenizer, because none is installed and no network is used; reproduction: install a tokenizer into a venv and re-run `scripts/benchmark_agent_output.py` with it.
- Wheel build and clean-environment install verification (carried over from Phase 14/18) — excluded. Blocker: pip hangs in this environment. Reproduction: `python -m pip wheel --no-deps .` in an environment where pip works.

## Phase 20 approval

Phase 20 is approved as complete by the user. External review results: Python 3.13.5, 212 tests passed in 56.96 seconds, NumPy 2.3.5 and SciPy 1.17.0 imported, wheel build succeeded (93,072 bytes), and wheel installation and CLI launch outside the source tree succeeded. Python 3.11 formal wheel verification was not performed; UEFN real-machine verification is deferred.

Suggested wheel command: `python -m pip wheel --no-deps --no-index --no-build-isolation .`. The reviewer used `--ignore-requires-python` on Python 3.13; that does not replace Python 3.11 verification.

## Phase 21: Correctness and Integration

1. Done — Z scale in collision bounds (`test_scaled_height_is_used_for_collision_z_bounds`).
2. Done — placement preserves `height_cm` (`test_placement_preserves_requested_height_cm`).
3. Done — duplicate placement IDs across same-kind specs (`test_placement_ids_are_unique_across_specs_of_the_same_kind`).
4. Done — auto-flatten writes back to `HeightmapGround` and revalidates the full world (`test_correct_object_auto_flatten_writes_heightmap_ground_samples`; `test_auto_flatten_revalidates_objects_outside_flattened_area`; `test_flatten_footprint_uses_position_and_radius_in_frame_units`).
5. Done — `row_zero_world_y="max"` bilinear direction (`test_row_zero_world_y_max_reverses_bilinear_direction_and_normal_is_upward`; `test_row_zero_world_y_min_keeps_existing_bilinear_direction`).
6. Done — JSON-safe bounds (`test_get_bounds_serializes_non_finite_values_as_null`; `test_get_bounds_keeps_finite_object_values_unchanged`).
7. Done — connected buildable regions with area/width/slope metadata (`tests/test_phase21_flat_regions.py`).
8. Done — routed build, placement, correction, validation, and revalidation surface lookups through `SurfaceRegistry`, with heightmap-only compatibility coverage in `tests/test_phase21_registry_wiring.py`.
9. Done — shared local-footprint transform and AABB documentation (`tests/test_phase21_transform.py`).
10. Done — world reports fail for placement, settlement, road, and unresolved-correction failures (`tests/test_phase21_pass_integrity.py`).
11. Done — export includes sidecar/mesh files and static validation detects missing manifest files (`tests/test_phase21_export.py`).

Phase 21 status: all eleven items done.

## Phase 22: Transactional batch edit API

Transactional batch edit API.

1. Done — stage 1 transaction core for object and feature operations, dry-run, revision checks, rollback, and CLI (`tests/test_batch_edit_core.py`; `tests/test_batch_edit_cli.py`).
2. Done — undo/redo, persisted history, and request_id idempotency (`tests/test_batch_undo_redo.py`; `tests/test_batch_undo_cli.py`).
3. Done — terrain edits, auto-grounding, bounded repair, feature move/resize, patch history, cache/index consistency (`tests/test_batch_terrain.py`).
4. Done — crash recovery, neighbour-change rejection, benchmark script/documentation, API documentation, and readable batch-edit implementation (`tests/test_batch_recovery.py`, `tests/test_batch_docs.py`, `scripts/benchmark_batch_edit.py`). Limits remain: NumPy, wheel verification, and UEFN verification.

Current limits:

- Feature regeneration is bounded to the affected region and repositioning is bounded; unsupported cases use full regeneration as the reference.
- Neighbours outside the edit area are rejected with `neighbour_changed`.
- The Phase 22-5 benchmark counts `validate_world` calls; the older batch-edit benchmark remains uninstrumented.

## Phase 22-5 (first stage of Phase 23): integrated feature edit transaction

Goal: one transaction that combines feature changes, terrain regeneration from the current feature set, dependency updates, auto-grounding, collision resolution, revalidation, and Undo/Redo.

1. Done — stage 1 feature regeneration core and bounded local regeneration (`tests/test_feature_regeneration.py`).
2. Done — stage 2: repositioning of objects, submersion, revalidation, export staleness guard, journal recovery for regeneration, undo/redo of regenerated terrain (`tests/test_phase225_repositioning.py`, `tests/test_feature_regeneration.py`, `tests/test_batch_recovery.py`, `tests/test_batch_undo_redo.py`).
3. Done — stage 3: measured benchmark, README images, and documentation for the offline scope.
4. Done — README Phase 23 preview/chart closeout, including `tests/test_readme.py`.

Required rules:

- Unsupported regeneration must never be reported as a complete world edit.
- No stale terrain is exported as matching the latest features.
- Undo/Redo covers the regenerated terrain via the same patch mechanism.

Remaining limits: no UEFN verification, no NumPy path, and feature regeneration remains the full reference for unsupported cases. Wheel verification and 4096 re-measurement stay in their own entries.

## Phase 23: NumPy-independent speed-up

NumPy-independent speed-up.

- Done — Phase 23 P0 manual terrain edit layer: `manual_edits.json` is persisted and replayed on every feature regeneration, with staged commit, undo/redo, dry-run, and recovery coverage (`tests/test_phase23_manual_layer.py`, `tests/test_feature_regeneration.py`, `tests/test_batch_terrain.py`, `tests/test_batch_undo_redo.py`, `tests/test_batch_recovery.py`).
- Done — Phase 23 P0 protected terrain: changed heightmap cells inside sidecar protected regions reject atomically with `protected_terrain`, while unchanged protected cells and border-only changes remain allowed (`tests/test_phase23_protected_terrain.py`).
- Done — Phase 23 P0 derived staleness: terrain-changing batches mark present derived artifacts stale, export refuses stale data, undo/redo restores the state bytes, and full builds reset the list (`tests/test_phase23_derived_stale.py`).
- Done — Phase 23 P1 feature kinds: mountains and ridges raise, lakes lower to a flat water level, and benchmark/render examples use kind `lake` (`tests/test_phase23_feature_kinds.py`).
- Done — Phase 23 linear ridge: endpoint-defined ridges use closest-point segment distance with squared linear falloff, while missing endpoints retain radial behavior (`tests/test_phase23_linear_ridge.py`).
- Done — Phase 23 true local scan: feature and terrain loops are window-bounded with exact visit/evaluation/write counters; local regeneration uses the affected bounds plus one cell (`tests/test_phase23_true_local.py`).
- Done — Phase 23 history compaction: zlib+base64 history entries retain exact undo/redo semantics, distinguish missing and empty files, and read stage-2 plain-base64 history (`tests/test_phase23_history_compact.py`; `docs/benchmarks/phase23_history.md`).
- Done — Phase 23 dependency index: terrain repair selects spatial candidates, includes one-hop dependants, preserves fixed/protected behavior, and reports considered records (`tests/test_phase23_dependency_index.py`; `scripts/benchmark_dependency.py`; `docs/benchmarks/phase23_dependency.md`).
- Done — Phase 23 placement grid: spacing checks use a 3 × 3 accepted-position grid after 200 placed objects, with linear behavior retained below the cutoff; equality and strict-distance regressions are covered by `tests/test_phase23_placement_grid.py`, and measurements are in `scripts/benchmark_placement.py` and `docs/benchmarks/phase23_placement.md`.
- Done — Phase 23 cave local computation: cave surface scans use per-cave bounding boxes plus one cell, preserve full-scan equality and output order, and count evaluated cells (`tests/test_phase23_cave_local.py`; `scripts/benchmark_caves.py`; `docs/benchmarks/phase23_caves.md`). The 5- and 20-cave five-repeat benchmark rows remain uncompleted due to pure-Python reference runtime.

## Phase 24: NumPy/SciPy backend

Done — desert and cliffs NumPy routing is merged in PR #123; desert and cliffs are routed with CI-verified parity and golden hashes. The Phase 24 items are otherwise done. Offline; PR #123. Real-machine items deferred to Phase 28/29 where relevant.

Feature processing is vectorized per feature, applied in order by design.

## Phase 25: AI agent optimisation

Done — agent operation table, `docs/specs/phase25.md`, and `src/agent_ops.py`. Offline; PR #126. Real-machine items deferred to Phase 28/29 where relevant.

- Planned — Phase 25-2: PCG Bridge (offline): define export and validation
  boundaries and a placement-plan artifact without UEFN calls; see
  [the PCG integration plan](docs/specs/pcg-integration.md).

## Phase 26: 3D editor and generation quality

Done — terrain material masks, `docs/specs/phase26.md`, and `src/terrain_material.py`; UEFN material application deferred. Offline; PR #128. Real-machine items deferred to Phase 28/29 where relevant.

## Phase 27: Integrated benchmark

Done — benchmark index, `scripts/build_benchmark_index.py`, and `docs/benchmarks/INDEX.md`. Offline; PR #131. Real-machine items deferred to Phase 28/29 where relevant.

## Phase 28: UEFN real-machine verification

Real-machine items deferred; the offline parts are done.

## Phase 29: UEFN PCG and official MCP integration (real machine)

The offline simulated MCP module is done (PR #122). Real-machine items are deferred: detect official MCP tools and PCG nodes at runtime, and verify graph reuse, ownership boundaries, rollback, and manual review on a real UEFN machine. See [the PCG integration plan](docs/specs/pcg-integration.md).

## Phase 30: Gameplay-aware Generation

Done — gameplay checks, `docs/specs/phase30.md`, and `src/gameplay_checks.py`. Offline; PR #125. Real-machine items deferred to Phase 28/29 where relevant.

## Phase 31: Infrastructure Generation

Done — infrastructure plan and world sync diff, `docs/specs/phase31.md`, and `src/infra_plan.py`. Offline; PR #129. Real-machine items deferred to Phase 28/29 where relevant.

## Phase 32: World Performance Optimizer

Done — performance budget estimates, `docs/specs/phase32.md`, and `src/perf_budget.py`; UEFN runtime measurement deferred. Offline; PR #130. Real-machine items deferred to Phase 28/29 where relevant.

## Phase 33: Production readiness

  - Completed — A. Safety fixes (PR #135 merged); see [docs/specs/phase33.md](docs/specs/phase33.md).
  - Completed — B. Integration pipeline (PR #136 merged); see [docs/specs/phase33.md](docs/specs/phase33.md).
  - Completed — C. 3D editor diff preview (PR #141 merged; visual check not performed here); see [docs/specs/phase33.md](docs/specs/phase33.md).
  - Completed — D. Agent skills (PR #138 merged); see [docs/specs/phase33.md](docs/specs/phase33.md).
  - Completed — E. World templates (PR #137 merged); see [docs/specs/phase33.md](docs/specs/phase33.md).
  - Completed — F. Integrated measurement (PR #140 merged; token counts not verified); see [docs/specs/phase33.md](docs/specs/phase33.md).
  - Completed — G. Python 3.11 wheel and CLI smoke test (PR #139 merged; wheel test not verified locally; opt-in locally and non-gating in CI); see [docs/specs/phase33.md](docs/specs/phase33.md).
  - Completed — H. Practical samples, README, specification, and final review (PR #142 merged); see [docs/specs/phase33.md](docs/specs/phase33.md).

## Phase 35: Intelligent world authoring

- CI verified — A. World Diff and Audit (PR #157); see [docs/specs/phase35.md](docs/specs/phase35.md).
- CI verified — B. Terrain Suitability (PR #157); see [docs/specs/phase35.md](docs/specs/phase35.md).
- CI verified — C. Terrain Seam Validation (PR #157); see [docs/specs/phase35.md](docs/specs/phase35.md).
- CI verified — D. Seed Search (PR #157); see [docs/specs/phase35.md](docs/specs/phase35.md).
- CI verified — E. World Health Check (PR #157); see [docs/specs/phase35.md](docs/specs/phase35.md).
- CI verified — F. Asset Replacement (PR #157); see [docs/specs/phase35.md](docs/specs/phase35.md).
- CI verified — G. Incremental PCG (PR #157); see [docs/specs/phase35.md](docs/specs/phase35.md).
- CI verified — H. Integration (PR #157); see [docs/specs/phase35.md](docs/specs/phase35.md).

## Resuming after the offline freeze

Resume real-machine verification in this order:

1. Follow [docs/UEFN_MANUAL_CHECKLIST.md](docs/UEFN_MANUAL_CHECKLIST.md) for package import, transform/orientation, water, grounding, collision, protection, PCG, infrastructure, and preview checks.
2. Follow [docs/PERFORMANCE_PROCEDURE.md](docs/PERFORMANCE_PROCEDURE.md) for comparable real-machine measurements.
3. Follow [docs/WHEEL_CHECK.md](docs/WHEEL_CHECK.md) for the Python 3.11 wheel and installed-CLI smoke check.

Install and run the synthetic quick start using [README.md Installation and Python requirements](README.md#installation-and-python-requirements) and [README.md Quick Start](README.md#quick-start).

Known limitations (one source for each statement):

- Configuration transforms, row orientation, sea level, and protection geometry require target measurements; an empty `orientation_checks` is configured but unverified. ([README.md](README.md#important-usage-cautions))
- Constraint checks are offline and do not correct objects or terrain automatically. ([docs/CONSTRAINTS.md](docs/CONSTRAINTS.md))
- Export artifacts are intermediate; UEFN acceptance and import remain unverified and user-run. ([docs/UEFN_EXPORT.md](docs/UEFN_EXPORT.md))
- World comparison is read-only, requires quiescent builds, and refuses differing dimensions or coordinate transforms. ([docs/WORLD_AUDIT.md](docs/WORLD_AUDIT.md))

Future work is tracked in the existing [Future Work](#future-work-not-implemented-recorded-only) section below.

## Future Work (not implemented; recorded only)

- large-world memory-efficient processing
- Checkpoint and Recovery
- world plan comparison
- Gameplay Heatmap
- multi-objective Seed Search
- Asset Footprint Analysis
- settlement generation enhancement
- multi-resolution preview
- Plugin API

Held items remain deferred: UEFN editor and runtime verification, official MCP connection, PCG connection to UEFN, real-machine performance, 4096x4096 remeasurement, formal Python 3.11 wheel check outside CI.

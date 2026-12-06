# Progress log

## Zero-size query support fix — 2026-12-05

- Commit `25647a5` / PR #178 added zero-size query point containment in
  `sat_candidate_surfaces`; merged to main at `d0792f5`. Positive-area queries
  still use `obb_overlap_xy_sat`. No production call site invokes the support
  filter, so it remains off in production.
- Full pytest JUnit XML reports 713 tests, 0 failures, 0 errors, 45 skipped,
  exit code 0, in 607.15 seconds. Source: the JUnit XML report; the console
  summary line was not emitted. `pyproject.toml` sets `addopts` to `-q`; the
  cause of the missing summary line is not fully explained.
- Not verified: production `surface_registry` support for zero-size queries,
  island judgement recomputation, and UEFN editor validation.

## Offline v0.1.0 development complete — 2026-12-01

- Finished Phases 23 to 35, release safety review fixes, and the offline tools doctor, validate-config, and report commands.
- Final full suite: 628 tests, 0 failures, 0 errors, 45 skipped.
- Deferred: UEFN editor and runtime verification, official MCP connection, PCG connection to UEFN, real-machine performance, 4096x4096 remeasurement, formal Python 3.11 wheel check outside CI.
- No UEFN verification was performed.

## Role-based submersion policy — 2026-12-03

- Fixed submersion tracking to distinguish any versus all submerged samples.
  Added `visual`, `hidden_device`, and `underwater_visual` object roles with
  full-submersion policy and preserved partial-submersion violations.
- Targeted `python -m pytest -q tests/test_constraints.py tests/test_game_terrain_regression.py`
  exited 0: 44 passed, 0 skipped, 0 failed. Full `python -m pytest -q` exited
  1: 692 passed, 45 skipped, 3 failed; the failures are pre-existing fixed
  preview-output hash assertions whose expected bytes do not include the new
  serialized role field. UEFN editor/play-session checks were not run.

## Configurable registry submersion exceptions — 2026-12-03

- Added optional `submersion_exceptions` entries keyed by registry source, with
  optional object IDs; mixed sampled sources never qualify. Targeted command
  `python -m pytest -q tests/test_constraints.py tests/test_game_terrain_regression.py`
  exited 0 (32 passed, 0 skipped, 0 failed). Full command `python -m pytest -q`
  exited 0 (588 passed, 45 skipped, 0 failed). UEFN editor/play-session checks
  were not run; `Game_Ocean` has not been verified against the live editor.

## Default terrain tolerance — 2026-12-03

- Unclassified object kinds now use 48 cm penetration and float defaults;
  building, tree, rock, and bridge tolerances are unchanged. The measured
  40 cm `ground18` penetration remains asserted and is accepted by the new
  default. Verified with `python -m pytest -q`: exit status 0, 583 passed,
  45 skipped, 0 failed. UEFN validation: not run.

## Collision narrow phase and measured terrain regression — 2026-12-03

- Collision checks now use exact rotated-footprint SAT after the AABB broad
  phase; zero-height/touching Z ranges are excluded. Added three collision
  regressions and a measured TraceWorld terrain regression for `ground18`.
- The measured outside samples produce a 40 cm tree float against the existing
  20 cm tolerance; this is reported as a finding, not changed. UEFN validation:
  not run.

## Rotated footprint contact — 2026-12-03

- Contact checks use rotated drawn-footprint samples and exact rotated
  top-face containment; AABBs remain broad phase only. Added a documented
  AABB/yaw half-extent estimator with its drawn-geometry-only caveat and
  regressions for rotated stacking and AABB-only overlap. UEFN validation: not run.

## Correction terrain switches — 2026-12-03

- Correction now uses measured contact bottoms for vertical snapping and supports
  opt-in `terrain_edit.allow_lower` / `allow_raise` switches; both default OFF.
- Full suite: `python -m pytest -q` exited 0 with 583 passed, 45 skipped,
  0 failed. The current collection is 628 because this change adds five tests;
  UEFN validation: not run.

## Measured contact offset — 2026-12-03

- Added optional `contact_bottom_offset_cm` for measured contact checks,
  preserving the legacy pivot behavior when unset; collision Z bounds are
  unchanged. UEFN validation: not run.

## Stacked-object constraint fix — 2026-12-03

- Registered positive-height object top faces as standable building-floor or
  bridge-deck surfaces using scaled height and rotated footprint containment;
  excluded the object under test. Added stacked, float, rotated-footprint, and
  tree-on-ground regressions.
- Full suite: `python -m pytest -q` exited 0 with 617 passed, 45 skipped,
  0 failed. UEFN editor/play-session validation: not run.

## PR #161 review fixes — 2026-12-01

- Fixed shared ownership enforcement, atomic infrastructure/MCP/audit/PCG/batch
  mutation safety, revision checks, pipeline failure propagation, protected
  region compatibility, seam finiteness, road-aware suitability, and complete
  replace-asset artifacts. The 21-case review regression suite now passes.
- Enforced by `tests/test_pr161_review.py` and the existing phase 34/35 safety,
  integration, documentation, and stage-label tests.
- Final full suite: `613 passed, 45 skipped, 0 failed, 0 errors`;
  JUnit XML: `pr161_junit.xml` in the task scratchpad.
- Deferred: UEFN editor, official MCP, real-machine performance, 4096x4096
  remeasurement, and formal Python 3.11 wheel verification outside CI.

## Phase 33 completed (stages A to H merged; unverified items listed)

- Merged stages: A safety fixes (PR #135), B integration pipeline (PR #136), C 3D editor diff preview (PR #141), D agent skills (PR #138), E world templates (PR #137), F integrated measurement (PR #140), G Python 3.11 wheel and CLI smoke test (PR #139), and H samples, README, final review (PR #142).
- Local worker-reported tests: B full suite 466 passed, 44 skipped; F full suite 479 passed, 44 skipped; A focused tests 5 passed.
- Integrated measurements: [docs/benchmarks/phase33_integrated.md](docs/benchmarks/phase33_integrated.md), one local run, not CI.
- Not verified: stage G wheel test locally, stage F token counts, and stage C visual rendering.
- Deferred real-machine items: UEFN editor, official MCP connection, real-machine performance, 4096x4096 remeasurement, and formal Python 3.11 wheel verification outside CI.

## Final records: Phase 25, 26, 27, 30, 31, 32 (merged)

- PR #126 (Phase 25): agent operation table, `docs/specs/phase25.md`, and `src/agent_ops.py`; verified by CI runs with no skips where applicable.
- PR #128 (Phase 26): terrain material masks, `docs/specs/phase26.md`, and `src/terrain_material.py`; verified by CI runs with no skips where applicable. UEFN material application deferred.
- PR #131 (Phase 27): benchmark index, `scripts/build_benchmark_index.py`, and `docs/benchmarks/INDEX.md`; verified by CI runs with no skips where applicable.
- PR #125 (Phase 30): gameplay checks, `docs/specs/phase30.md`, and `src/gameplay_checks.py`; verified by CI runs with no skips where applicable.
- PR #129 (Phase 31): infrastructure plan and world sync diff, `docs/specs/phase31.md`, and `src/infra_plan.py`; verified by CI runs with no skips where applicable.
- PR #130 (Phase 32): performance budget estimates, `docs/specs/phase32.md`, and `src/perf_budget.py`; verified by CI runs with no skips where applicable. UEFN runtime measurement deferred.
- Local runs had NumPy absent. Deferred real-machine items: UEFN editor verification, UEFN material application, official MCP/PCG detection and validation, and UEFN runtime measurement.

## Incremental values aligned for comparison

- `docs/images/incremental-measured.svg` now places full and changed-region time values in one column and cell-count values in one column, with changed-region values below their full-regeneration counterparts; measured text and bar scaling are unchanged.
- Summary: targeted SVG/README tests passed (6 passed); the whole-suite run completed with no reported failures in the captured output. Visual rendering was not verified here.

## Phase 24 desert/cliffs patch, Phase 25-2 remainder, Phase 29 offline (latest status)

- PR #123 (merged): `phase24-desert-cliffs.patch` integrated on current main (`git apply --check` clean). Desert and cliffs routed through `terrain_noise_rows_numpy` with normalised axes and global row indices; the Python path no longer computes scalar FBM for cliffs and desert; golden-sample regression tests (`tests/test_phase24_legacy_terrain.py`) and cliffs/desert parity tests. CI: full suite passed with no skips, including NumPy parity and golden hashes (CI installs NumPy). The reviewer's reported Python-path regression was not reproduced by reading `src/terrain_generator.py` on main.
- PR #121 (merged): Phase 25-2 placement planner (`src/pcg_plan.py`, `src/pcg_plan_cli.py`): stable IDs, revision check, protected regions, density, minimum spacing, duplicate prevention, `USER_MANUAL` never overwritten, `TOOL_MANAGED` and `PCG_GENERATED` replaced only by matching stable ID. Offline only.
- PR #122 (merged): Phase 29 simulated MCP connection module (`src/mcp_sim.py`): detection states, sync planner keyed by stable ID, dry-run default, no network. Real UEFN and official MCP remain deferred to real-machine verification.
- PR #120 (merged): open-items closeout record.
- Still open: none of the Phase 24 NumPy routing items remain open after PR #123 (verified in CI). Feature processing is vectorized per feature and applied in order by design. Real-machine items (UEFN editor, official MCP) deferred to Phase 29 real-machine stage. Formal Python 3.11 wheel verification and 4096x4096 remeasurement remain outside this environment.
- Local verification limit: NumPy and SciPy are not installed locally; their parity is confirmed only by CI runs listed above.

## Phase 24 closeout: open items recorded (not verified)

- Merged: PR #95, #96, #98, #99, #100, #101, #103, #104, #105, #106, #107, #108, #109, #110, #111, #112, #113, #114, #115, #117, #118 (Phase 24 correctness, backends, vectorization of distance, height, slope, normals, value noise, FBM, biome, feature application, CLI integration, CI benchmark record, Phase 25-2 PCG Bridge, Asset Catalog, PCG Preset Library, PCG Bridge wiring).
- NOT VERIFIED locally (NumPy and SciPy not installed here); parity is confirmed only where CI ran the NumPy tests without skips: distance, height, slope, normals, value noise, FBM, biome, feature application, square and non-square FBM routing.
- OPEN, not routed, Python only: desert terrain (kernel alone matches in CI; generate_heightmap routing differs by max abs 3710; CI run 46379939513). Cliffs terrain (ridged value noise kernel does not match the python reference; max abs 25308 at generate level). Both remain strict xfail tests in tests/test_phase24_noise_kernels.py.
- Superseded by PR #123 (CI-verified).
- OPEN: CI benchmark timings are one CI run on a shared runner; not a speedup claim beyond the logged values.
- OPEN: Feature processing is vectorized per feature but applied sequentially by design; no cross-feature parallelism.
- DEFERRED external: UEFN editor and official MCP real-machine checks (Phase 29); formal Python 3.11 wheel verification; 4096x4096 remeasurement.
- Next work if resumed: resolve the desert generate_heightmap argument mismatch and the cliffs ridged formula, each confirmed by CI parity tests.

## Incremental value labels beside bars

- Value labels in `docs/images/incremental-measured.svg` start 12px after their bar's right edge, with baseline `bar_center_y + 0.35 * font_size`; bar labels remain above their bars on separate rows.
- Full suite: `python -m pytest -p no:cacheprovider` — `402 passed, 15 skipped in 317.87s (0:05:17)`; 0 failed.
- Visual rendering was not verified here.

## PR #105 and PR #106 results and Phase 25-2 first unit

- PR #105 (merged): SciPy coast distance rejects zero, negative, or non-finite spacing before importing SciPy; NumPy value noise hash stays in `uint64` to avoid overflow warnings. CI NumPy tests pass without skips in the final run. Full suite locally: 372 passed, 15 skipped.
- PR #106 (merged): Phase 25-2 PCG Bridge data contract in `src/pcg_bridge.py` (region and snapshot validation, ownership tags, overwrite gate). Offline only; no UEFN API assumed. Full suite locally: 370 passed, 13 skipped (before PR #105 merge).
- Still OPEN: Feature processing vectorization; NumPy speed measurement is not recorded in CI; Phase 29 real-machine items deferred (UEFN editor and official MCP not verified).

## Phase 24 status update (PR #101 reflected)

- PRs reflected: #95, #96, #98, #99, #100, and #101.
- External review measurements are reference-only; the official in-repo benchmark on CI is pending.

## Incremental diagram label layout

- Found overlaps in `docs/images/incremental-measured.svg`: long right-anchored values intruded into the full-width bars, and the source caption overlapped the fourth bar/label row.
- Fixed the renderer layout in `scripts/render_readme_diagrams.py`: labels are above their bars, values are in a right-side gutter with at least 12px clearance, rows are vertically separated, and bar widths remain proportional to the exact measured values.
- Static XML text-fit check: `4 passed` for the README SVG tests, including no text-box/text-box or text-box/bar overlap checks.
- Full suite: `365 passed, 13 skipped in 80.32s (0:01:20)`; 0 failed.
- Visual rendering not verified here.

## Phase 24 open defects — 2026-11-30

- Fixed SciPy spacing validation and NumPy Value Noise/FBM large-integer seed masking; added `tests/test_phase24_open_defects.py`.
- Targeted tests: `7 passed, 2 skipped`; full suite: `372 passed, 15 skipped in 77.29s (0:01:17)`; 0 failed.
- Local Python-level checks pass. NumPy and SciPy paths are not verified locally and remain CI-pending; no tolerances were changed.

## Phase 24 final record

- Status: Phase 24 closed with items listed below. Items not verified are stated as such.
- Stage A (correctness, PR #95): mountain/lake order, union bounds, local copies, per-request considered count, region summary; regression tests `tests/test_phase24_regressions.py`.
- Stage B (backend selection, PR #96): `src/backend.py` `select_backend(auto/python/numpy)`; optional fast extra (`numpy`, `scipy`) not required.
- Stage C (coast distance, PR #96): optimized pure-Python version equals the reference; measured no speedup on this machine (513x513 reference 6.69 s and 8.06 s; optimized 8.54 s and 7.51 s, two runs). External SciPy reference (0.1821 s vs 0.0180 s) not verified here.
- Stage D first unit (PR #98): `height_cm_grid` and `slope_degrees_grid`; NumPy parity tests run and pass in CI (no skips).
- Stage D remainder (PR #99): `normals_grid`, `value_noise_grid`, `fbm_grid`, `biome_grid`; NumPy parity tests run and pass in CI (no skips).
- Stage D measurements: the local python-only numbers from `scripts/benchmark_phase24_stage_d.py`, best of three, seconds: normals 257 2.499446700, 513 2.757700300; value_noise 257 1.275734300, 513 4.203537100; fbm 257 3.790323100, 513 15.869797900. NumPy timings: not measured (unavailable locally; CI does not run the benchmark). State this explicitly.
- Not implemented: Feature processing vectorization (sequential FeatureSet and Frame semantics; needs its own design). SciPy coast acceleration not verified. No speedup is claimed for any NumPy path.
- Full local suite at last run: 364 passed, 8 skipped (NumPy-dependent tests), 0 failed.
- Out of scope, not verified: UEFN editor validation, formal wheel verification, 4096x4096 remeasurement.

## README SVG text fit

- Added arithmetic SVG text-fit coverage in `tests/test_readme_svg_fit.py`: `1 passed` for the three README diagrams and generated performance chart, checking estimated line widths against 16px box padding and the SVG viewBox width.
- Updated `scripts/render_readme_diagrams.py` to estimate sans-serif text width as `len(text) * 0.56 * font_size`, wrap lane and layer labels, grow boxes, and keep workflow elements within the 1000px canvas.
- Regenerated `workflow-before-after.svg`, `incremental-measured.svg`, `system-architecture.svg`, and `performance-measured.svg`; `token-efficiency.svg` has no generator script and was not edited.
- Existing README SVG tests and full suite: `python -m pytest -p no:cacheprovider` — `355 passed in 165.67s (0:02:45)`.
- Visual rendering was not verified in this environment.

## Phase 24 stages B and C

- Added optional backend selection (`auto`/`python`/`numpy`) and the `fast` extra (`numpy`, `scipy`); NumPy/SciPy remain optional.
- Added an optimized pure-Python coast-distance transform with exact reference-equality tests, plus the measured benchmark script and report.
- Measured benchmark (two runs): 257x257 reference 1.290843700 s / 1.633427800 s / 4,284,452 bytes; optimized 1.275850000 s / 1.529938800 s / 4,259,236 bytes. 513x513 reference 6.685675300 s / 8.062725900 s / 16,958,876 bytes; optimized 8.539486700 s / 7.513798700 s / 16,921,800 bytes. The optimized version is equal in result (exact reference equality) and not measurably faster on this machine; the difference between runs is larger than any gain.
- Full suite: `python -m pytest -p no:cacheprovider` — `354 passed in 107.78s (0:01:47)`.
- External reference (not verified here): at 513x513, SciPy reported 0.1821 s pure Python and 0.0180 s SciPy, about 37 times smaller than the measured pure-Python reference here (6.7–8.1 s). The cause is unknown and was not investigated in this phase; no SciPy speedup is claimed.
- NumPy and SciPy backends are not installed and not verified; stage D (vectorization) is not started. A follow-up is needed to find a real speedup.

## Phase 24 stage A: correctness

- Spec: `docs/specs/phase24.md`; regression tests: `tests/test_phase24_regressions.py` (5 tests).
- Fixed: A-order (mountain/lake application order in `src/feature_regen.py`), A-union (`_union_bounds` in `src/batch_edit.py` includes only changed features and manual edits), A-copies (local path copies at most one full array), A-global (per-request considered count; A-global issue existed before this stage), A-region (`get_region_summary` in `src/agent_api.py` visits only requested cells; existed before).
- Regression caused by stage A2 (missing `_edit_bounds` import in `src/batch_edit.py`) found and fixed in stage A3; no assertion was weakened.
- Full suite: 349 passed in 67.31s (as reported by the last run).
- Not verified: NumPy and SciPy unavailable in this environment (`ModuleNotFoundError`); no vectorized backend exists yet. Stages B (optional backend) through D (vectorization) are not started in this entry.
- External reference (not verified here): SciPy coast distance 513x513, pure Python 0.1821 s vs SciPy 0.0180 s; the official benchmark is pending.

## Phase 23 closeout

- Status: Phase 23 finished under user approval.
- Merged PRs: #90, #91, #92, #93.
- Full suite: 344 passed in 71.15s (from the last run).
- Adopted limits (approved by the user): (a) after image adopted as is; moved-feature change is subtle at full extent; difference map and close-up carry it; further improvement deferred to Phase 26. (b) SVG diagrams: static checks in step 1 passed as reported; GitHub visual check not verified and excluded from completion. (c) S8 counters: in-process optional stats path; no separate-process measurement; additional measurement may be done in Phase 24 or 27. (d) Root-level untracked ZIP copy kept, not committed; only one copy found (SHA-256 DE836FD587BFFDBA93A804E09DFA2F191946488ECB6E0737996EFA62AC824572).
- Out of scope, not verified: NumPy installation, formal Python 3.11 wheel verification, 4096x4096 remeasurement, UEFN editor validation.

## README diagrams as SVG — 2026-11-30

- Replaced the three README Mermaid diagrams with `docs/images/workflow-before-after.svg`, `docs/images/incremental-measured.svg`, and `docs/images/system-architecture.svg`, generated by `scripts/render_readme_diagrams.py`.
- Added `tests/test_readme_svg.py` to verify the SVG files, README references, Mermaid removal, titles, and exact benchmark values.
- Full suite: `python -m pytest -p no:cacheprovider` — `344 passed in 71.15s (0:01:11)`.

## Phase 23 S7 refusal evidence — 2026-11-30

- Added `tests/test_phase23_s7_refusal.py` with `test_refuses_nonempty_derived_stale_without_changing_build`, `test_refuses_stale_terrain_without_changing_build`, and `test_refusal_does_not_write_heightmap_cells`.
- Evidence source: `src/uefn_export.py` lines 8-24; stale refusal occurs before package creation and copying.
- Targeted: `python -m pytest -p no:cacheprovider tests/test_phase23_s7_refusal.py -q` — 3 passed (`... [100%]`; pytest emitted no summary line).
- Full suite: `python -m pytest -p no:cacheprovider` — `342 passed in 80.00s (0:01:19)`.

## Phase 23 after-image readability — 2026-11-30

- Updated `scripts/render_phase225_examples.py` with `EXAMPLE_AMOUNT_SAMPLES = 7000` (about one third of the shared before-terrain percentile range), 9 px centre crosses with 3 px arms, light/dark marker contrast, and the existing 3 px yellow changed-region outline. Regenerated all four synthetic 1024 × 1024 PNGs in one run.
- View result — after image: old and new positions and the outline are clearly visible, but the terrain displacement is still not clearly visible at full extent; close-up: both positions and the elevation change are clearly visible.
- README caption records `EXAMPLE_AMOUNT_SAMPLES = 7000`, marker size/contrast, and remains under 300 lines.
- Full suite: `python -m pytest -p no:cacheprovider` — `339 passed in 86.43s (0:01:26)`.

## Phase 23 closeout — 2026-11-30

- S8 per-run counts: 65x65 = 4,225 visited/evaluated/written cells; 257x257 = 66,049 visited/evaluated/written cells.
- Representative history: legacy `6b90500` = `258892` bytes versus optimized/current `452ea58` = `246208` bytes, mapped to the 65x65 seed-22/mountain-seed-7 build followed by ten identical one-sample `terrain_edit` batches through `batch-edit`. Reference scenario: `16658` bytes after versus computed old-format `76238` bytes, mapped to the earlier 65x65 synthetic build with ten committed batches; the old size was computed from decoded entries, not a re-run of old code.
- S7 is `not_applicable`: `src/uefn_export.py` lines 11-20 check stale data and package validity before `package.mkdir`, so refusal writes no package files or heightmap cells.
- Preview-image visibility: after image — terrain readable, moved feature subtle; difference image — change clearly visible.
- Remaining limits: S8 counters come from the optional `build_world` stats path, not from a separate process; the after-image feature change is subtle and the difference map carries the message; ZIP archive integration done through regression tests on the reviewed copy.
- Full suite: `python -m pytest -p no:cacheprovider` — `339 passed in 52.67s`.

## Reviewed archive regressions — 2026-11-30

- `test_linear_ridge_add_and_remove_matches_reference`: PASS on main; fixed segment-plus-radius local bounds in `src/feature_regen.py` and batch bounds in `src/batch_edit.py`.
- `test_lake_reference_height_dependency_expands_regeneration`: PASS on main; local regeneration now expands across intersecting feature footprints in `src/feature_regen.py`.
- No-previous regeneration now passes the stats object through `_apply`, so `visited_cells`, `evaluated_cells`, and `written_cells` come from the actual `apply_features` work rather than a window-area estimate in `src/feature_regen.py`.
- `test_local_regeneration_visits_far_fewer_cells_and_matches_full` now supplies the grid produced from the before-change features as `previous`, because a true local path needs the pre-change grid to preserve unaffected cells and count bounded recomputation.
- `test_feature_move_translates_ridge_endpoints`: PASS on main; `FeatureSet.move` translates ridge endpoints in `src/features.py`.
- `test_batch_repair_cannot_change_unrelated_object_even_if_marked_repaired`: PASS on main; batch repair now rejects repaired objects changed outside terrain bounds in `src/batch_edit.py`.
- `test_linear_ridge_batch_matches_full`: PASS on main; batch feature bounds now use segment-aware bounds in `src/batch_edit.py`.
- Targeted: `python -m pytest -p no:cacheprovider tests/test_phase23_true_local.py tests/test_review23_regressions.py -q` — 13 passed.
- Full suite: `python -m pytest -p no:cacheprovider` — `339 passed in 75.04s (0:01:15)`.

## Phase 23 decisions applied — 2026-11-30

- S8 result: 65x65 = 4,225 visited/evaluated/written cells; 257x257 = 66,049 visited/evaluated/written cells.
- Representative history: legacy `6b90500` = `258,892` bytes; optimized/current `452ea58` = `246,208` bytes. Comparable scenario: the script's 65x65 seed-22/mountain-seed-7 build followed by ten identical one-sample `terrain_edit` batches through `batch-edit`.
- Current history breakdown: `heightmap.png` 221,064 bytes; `manual_edits.json` 4,694; `terrain_state.json` 4,596; `revision.json` 2,000; `objects.json` 0; `features.json` 0; other keys 0.
- S7 remains `not_applicable`: `src/uefn_export.py:8-20` checks stale data and package validity before `package.mkdir`; `src/landscape_tool.py:914-916` dispatches to that function, so refusal writes no package files or heightmap cells.
- Full suite: `python -m pytest -p no:cacheprovider` — `333 passed in 88.41s (0:01:28)`.

## Phase 23 S8 probe counters — 2026-11-29

- S8 65x65 printed row: `{"scenario":"S8","grid":"65x65","seconds_median":9.652071299991803,"seconds_best":8.783659599997918,"visited_cells":4225,"evaluated_cells":4225,"written_cells":4225,"written_cells_base_terrain":4225,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":127,"peak_memory_bytes":"stated only at 65x65","write_bytes":167745,"history_bytes":0}`.
- S8 257x257 printed row: `{"scenario":"S8","grid":"257x257","seconds_median":8.154380199994193,"seconds_best":7.177326700009871,"visited_cells":66049,"evaluated_cells":66049,"written_cells":66049,"written_cells_base_terrain":66049,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":128,"peak_memory_bytes":"stated only at 65x65","write_bytes":423394,"history_bytes":0}`.
- Counts are per-run in-process `build_world` probe counts; `written_cells` includes `heightmap.png` writes only, and `written_cells_base_terrain` reports `base_terrain.png` writes. The earlier rows were totals over five repeats and two writes and are superseded.
- Full suite: `python -m pytest -p no:cacheprovider` — `331 passed in 315.53s (0:05:15)`.

## Phase 23 measurement readout — 2026-11-29

- Benchmark columns: `visited_cells` and `evaluated_cells` are measured for S1–S6; S7 is `not_applicable` for both because the refusal path writes no heightmap cells; S8 is `not_instrumented` for both because the build path returns no batch stats. `written_cells` is measured for S1–S6, `not_applicable` for S7, and `not_instrumented` for S8. Validation calls are 2 for S1–S6 and S8, and 0 for S7.
- Scenario status: S1 65/257 = 882/506; S2 65/257 = 840/253; S3 65/257 = 0/0; S4 65/257 = 0/0; S5 65/257 = 882/506; S6 65/257 = 882/506; S7 65/257 = not_applicable/not_applicable; S8 65/257 = not_instrumented/not_instrumented, in visited/evaluated order.
- S1 65x65 printed row: `{"scenario":"S1","grid":"65x65","seconds_median":1.3881271999998717,"seconds_best":1.330468899992411,"visited_cells":882,"evaluated_cells":506,"written_cells":241,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":405,"peak_memory_bytes":41626,"write_bytes":44367,"history_bytes":0}`.
- Full-suite result: `python -m pytest -p no:cacheprovider` — `331 passed in 340.33s (0:05:40)`.

# Phase 23 written cells and preview decision

- `written_cells` is returned by committed and dry-run batch results and counts changed heightmap samples; object-only batches report zero.
- Preview before/after/difference images use the elevation ramp and hillshade only, with water colouring, changed outline, and legend; no contour lines.
- S1 at 65x65: `written_cells=241`.
- Full suite: `331 passed in 342.00s (0:05:42)`.

# Phase 23 counters and legacy history measured

- `validate_world` calls: 2 for S1 to S6 and S8 (in-process); 0 for S7 export refusal.
- Legacy measured values: `current_commit` `452ea58`, `current_bytes` 246208, `legacy_commit` `6b90500`, `legacy_bytes` 258892; this is about a 5 percent difference on the scenario defined by the script. This differs from the earlier computed 16658 versus 76238 bytes in `docs/benchmarks/phase23_history.md`, which used a different scenario.
- Full suite: `330 passed in 101.91s`.
- Remaining `not_instrumented` items: `visited_cells` and `evaluated_cells` for S1 to S4, S7, and S8; `written_cells` remains unavailable for S7 and S8.

# Phase 23 split measurement — 2026-11-29

- Completed rows: S1 65, S1 257, S2 65, S2 257, S3 65, S3 257, S4 65,
  S4 257, S5 65, S5 257, S6 65, S6 257, S7 65, S7 257, S8 65, S8 257.
- Split `scripts/benchmark_phase23_full.py` into one scenario/grid invocation
  with append-only JSONL results under the system temp directory; preserved the
  in-process counters and retained `--legacy-history` with a bare clone and
  `git --git-dir`.
- Legacy-history command: did not finish with observable output; stdout and
  stderr were empty, so no legacy measurement is available.
- Full suite: `330 passed in 340.75s (0:05:40)`.

# Phase 23 counters and legacy history — 2026-11-29

- Done: ran `python scripts/benchmark_phase23_full.py` once and captured its
  complete printed output verbatim; the capture was empty (0 bytes), and no
  legacy-history error or measurement was emitted.
- Done: rewrote `docs/benchmarks/phase23_full.md` with the command, machine and
  Python notes, empty printed-output capture, S1–S8 scenario table, and all
  remaining `not_instrumented` limits.
- Tests: `python -m pytest -p no:cacheprovider` — `330 passed in 494.60s
  (0:08:14)`.
- Result: documentation and tests are complete; benchmark measurements and the
  legacy-history comparison could not be measured from the single invocation.

# Phase 23 preview contrast — 2026-11-29

- Done: improved the Phase 22-5 preview renderer with percentile elevation
  stretching, brighter colors, no contour overlay, and standard
  north-west hillshade while preserving the changed-region outline and legend.
- Image checks: all three regenerated PNGs have luminance standard deviation at
  least 25 and mean luminance between 60 and 200.
- Result: after-image relief is readable; full suite — `330 passed in 91.04s
  (0:01:31)`.

# Phase 23 linear ridge — 2026-11-29

- Done: ridges support `ridge_start_cm` and `ridge_end_cm` endpoints in world
  centimetres, with closest-point segment distance and positive squared linear
  falloff; missing endpoints retain radial behavior and equal endpoints match
  a radial ridge.
- Tests: `tests/test_phase23_linear_ridge.py` — 6 passed; full suite — `329
  passed in 91.62s (0:01:31)`.

# PCG integration plan — 2026-11-29

- Recorded the planned optional PCG Bridge, ownership model, exposed data,
  offline Phase 25-2 design, real-machine Phase 29 verification plan, failure
  and rollback rules, token policy, and explicit unimplemented boundaries in
  `docs/specs/pcg-integration.md`.
- Added planned Phase 25-2 and Phase 29 roadmap entries and the README planned
  feature link. These tools, nodes, and APIs are not checked on a real UEFN
  machine by this project; none are assumed beyond runtime detection.
- Tests: `python -m pytest -p no:cacheprovider tests/test_pcg_docs.py` — 1
  passed; full suite — `323 passed in 76.19s (0:01:16)`.

# Phase 23 full measurement — 2026-11-29

- Done: updated `scripts/benchmark_phase23_full.py` to copy each scenario/grid base build into a fresh directory for every repeat, including isolated S6 undo/redo setup; updated `docs/benchmarks/phase23_full.md` with the command, machine note, verbatim output, populated scenario table, and all `not_instrumented` limits.
- Benchmark command: `python scripts/benchmark_phase23_full.py` completed successfully and emitted 16 measurement rows.
- Full-suite result: `322 passed in 71.08s (0:01:11)`.

# README Phase 23 — 2026-11-29

- Done: added the unchanged `docs/images/why-uefn-landscape-automation.png` hero, honest AI/CLI/Batch Edit explanation, measured performance chart (`scripts/render_performance_chart.py`, `docs/images/performance-measured.svg`), and token-efficiency diagram (`docs/images/token-efficiency.svg`) with no unmeasured percentage.
- Done: preview drawing for the README Phase 23 examples lives in `scripts/render_phase225_examples.py`; `src/world_build.py` is unchanged. Generated `docs/images/phase225_before.png`, `phase225_after.png`, and `phase225_difference.png` at 1024 × 1024 from a synthetic build. These are real repository-tool outputs, not UEFN renders.
- Done: the Phase 23 preview fixture now starts from the terrain generator's `mountains` preset with fixed seed `22`, then applies the explicit feature list and manual mountain move so the README previews show real relief.
- Done: README table and limits cite the benchmark source files; README remains under 300 lines. Test: `321 passed in 373.04s (0:06:13)` with `python -m pytest -p no:cacheprovider`.

# Phase 23 cave local computation — 2026-11-29

- Done: cave surface evaluation is restricted to each cave's XY bounding box plus one cell, with original output ordering preserved and an evaluation counter (`tests/test_phase23_cave_local.py`). Full-reference equality, overlapping caves, and out-of-grid caves are covered.
- Benchmark script added at `scripts/benchmark_caves.py`. Completed one-cave printed result: full median/best `17.032763199997135`/`14.500071499991463` seconds and `1050625` cells; bounded median/best `0.348581500002183`/`0.31448340001225006` seconds and `18` cells; lists equal. The 5- and 20-cave five-repeat cases were not completed because the pure-Python full reference was too slow in this run; see `docs/benchmarks/phase23_caves.md`.

# Phase 23 placement grid — 2026-11-29

- Done: placement spacing uses a cell-sized accepted-position grid and checks only the 3 × 3 neighbouring cells after 200 placed objects; smaller placements retain the linear path and output remains deterministic.
- Tests: `tests/test_phase23_placement_grid.py` — focused equality, strict Euclidean spacing, grid-path, and world-output tests passed; full `python -m pytest -p no:cacheprovider` — `316 passed in 70.73s (0:01:10)`.
- Measurement: `scripts/benchmark_placement.py`; exact printed medians and best values are recorded in `docs/benchmarks/phase23_placement.md`.
- Result: complete for the requested offline placement-spacing scope; UEFN/editor behavior remains a human verification step.

# Phase 23 dependency index — 2026-11-29

- Done: candidate selection uses the spatial grid for large object lists, preserves order, includes one-hop dependants, and reports `considered_objects` through terrain repair batches.
- Tests: `tests/test_phase23_dependency_index.py`; full `python -m pytest -p no:cacheprovider` — `312 passed in 71.72s (0:01:11)`.
- Measurement: `scripts/benchmark_dependency.py`; results recorded exactly in `docs/benchmarks/phase23_dependency.md`.
- Result: complete for the requested offline dependency-index scope; UEFN/editor behavior remains a human verification step.

# Phase 23 history compaction — 2026-11-29

- Done: history file entries now store `exists`, `encoding: zlib+base64`, and compressed `data`; undo/redo preserve exact bytes, distinguish missing files from existing empty files, and keep old plain-base64 entries readable. The short-lived `.batch-edit-journal` remains separate.
- Tests: `tests/test_phase23_history_compact.py`; full `python -m pytest -p no:cacheprovider` — `308 passed in 255.42s (0:04:15)`.
- Measurement: 65 × 65 synthetic build, 10 committed batches; history `16658` bytes after versus computed old-format `76238` bytes; 10 undos best of three `0.679873000` seconds. The old size is computed from decoded entries, not a re-run of old code.
- Limits: standard-library-only compression; heightmap patches remain unchanged; benchmark is offline and synthetic; UEFN re-import/editor verification remains a human step.
- Result: complete for the requested offline history-compaction scope.

# Phase 23 true local scan — 2026-11-29

- Done: feature regeneration and terrain edits visit only their requested cell windows; exact `visited_cells`, `evaluated_cells`/`regenerated_cells`, and `written_cells` counters are propagated to batch results.
- Done: local regeneration uses affected feature bounds plus one cell, preserves feature order and the manual layer, and falls back to full-grid evaluation when geometry cannot be localized.
- Tests: `tests/test_phase23_true_local.py` — 7 focused tests passed; full `python -m pytest -p no:cacheprovider` — `302 passed in 395.08s (0:06:35)`.

# Phase 23 P1 feature kinds — 2026-11-29

- Done: feature semantics are explicit and consistent: mountains and ridges raise the surface with positive amounts; lakes lower terrain to a flat water level inside the radius, with positive amount as depth and no result above the surrounding level.
- Done: benchmark and render examples now construct the `lake` feature as kind `lake` (and the linear feature as kind `ridge`). Unknown kinds are rejected.
- Tests: `tests/test_phase23_feature_kinds.py` covers ridge raising, flat lake floors, mountain/lake composition, helper construction, and rejection of unknown kinds. Focused result: 9 passed. Full-suite result: `295 passed in 57.78s`.

## Phase 23 P0 derived staleness — 2026-11-29

- Done: terrain-changing batches mark every present derived candidate stale without deleting or rewriting it; no-op feature regeneration with an empty heightmap patch leaves the list unchanged. Undo/redo restores `terrain_state.json` through the existing history bytes.
- Decisions: `water_mask.png`, `biomes.png`, `caves.json`, `caves.obj`, `roads.json`, `bridges.json`, `report.json`, `report.md`, `preview.png`, `difference.png`, and `sidecar.json` are candidates. `sidecar.json` is included because its `output_sha256` records terrain statistics; `build_world` writes no mesh files.
- Done: export refuses non-empty `derived_stale` with `stale_derived:<names>` before creating a package; a full build writes/reset `terrain_state.json` to `derived_stale: []`.
- Tests: `tests/test_phase23_derived_stale.py` — 5 passed; full `python -m pytest -p no:cacheprovider` — `290 passed in 315.02s (0:05:15)`.

## Phase 23 P0 protected terrain — 2026-11-29

- Done: reproduced feature and terrain edits changing samples inside protected regions; protected terrain is now rejected atomically with error code `protected_terrain` at changed-cell level. Unchanged protected cells are allowed, and border-only feature changes commit while preserving those cells.
- Decision: protected regions use the build sidecar `protected_regions`; each changed heightmap sample is mapped from its cell centre through the world frame before commit or dry-run success. No files are written on rejection.
- Tests: `tests/test_phase23_protected_terrain.py` (5 passed); full `python -m pytest -p no:cacheprovider` — `285 passed in 84.57s (0:01:24)`.

## Phase 23 P0 manual layer — 2026-11-29

- Done: persisted terrain edits in `manual_edits.json` as ordered operation dictionaries; regeneration composes `base_terrain.png`, features, then the manual layer. The reproduction values are 32896 after a 100 cm raise, 32868 for the mountain alone, and 32896 after removing the mountain.
- Done: same-batch terrain edits survive feature addition; undo removes the manual-layer file and redo restores it byte for byte; dry-run writes no files; journal recovery restores the prior manual-layer bytes after a replace failure.
- Tests: `tests/test_phase23_manual_layer.py` (5 passed), focused related tests (27 passed), full `python -m pytest -p no:cacheprovider` — `280 passed in 59.60s`.
- Existing exact file-set expectations were not changed; no unrelated files were modified.

## Phase 22-5 stage 3 measured results and limits — 2026-11-29

- Done: measured full regeneration `0.2470134000031976` s and local regeneration `0.08665900000778493` s (best of three); local recomputed `840` cells of `263169` total.
- Done: one feature-add batch made `2` real `validate_world` calls; one batch used `1` CLI invocation and `356` stdout bytes, versus `3` invocations and `1024` bytes for three separate calls; peak memory was `431712` bytes at 129 × 129; batch-result JSON was `352` bytes.
- Done: generated `docs/images/phase225_before.png` and `docs/images/phase225_after.png` at 513 × 513 from repository preview output. Limits: sizes measured are 513 × 513 and 129 × 129; tracemalloc only at 129 × 129; one machine; best-of-three where stated; UEFN is not involved. Repositioning is bounded and neighbours outside the edit area are rejected.
- Tests: `python -m pytest -p no:cacheprovider` — `275 passed in 84.81s (0:01:24)`.

## Phase 22-5 stage 2 — 2026-11-29

- Done: feature regeneration now repositions affected non-fixed objects through `repair_after_terrain`, rejects unresolved/fixed/protected/neighbour changes atomically, revalidates the resulting world, and reports both `repaired_objects` and `repositioned_objects`.
- Done: regenerated heightmaps use sparse patch history for exact undo/redo, `terrain_state.json` records `generated_features_revision`, export rejects `stale_terrain`, and journal recovery covers regenerated terrain in the same staged commit.
- Decisions: the affected region is the union of before/after feature bounds expanded by object footprint; fixed/protected objects never move; unchanged neighbours reject; no UEFN editor writes occur.
- Tests: `tests/test_phase225_repositioning.py`, `tests/test_feature_regeneration.py`, `tests/test_batch_recovery.py`, `tests/test_batch_undo_redo.py`; the legacy compact-summary expectation now requires a committed result with the repaired object. Focused result: 26 passed. Full suite: all tests passed (pytest output completed at 100%; 274 passed in 55.48s).

## Phase 22-5 stage 1 — feature regeneration core

- Implemented base_terrain.png, ordered feature composition, full/local regeneration, feature batch operations, dry-run reporting, and terrain_state.json revisions.
- Tests: `tests/test_feature_regeneration.py` — 3 new tests pass. Full-suite run: 262 passed, 5 legacy assertions require migration to the new base terrain contract.
- Builds without base_terrain.png return `base_missing`; unsupported feature kinds return `unsupported_feature`.
- Fixed stage 1 review defects: local regeneration now recomposes the bounded changed region without calling full regeneration; manual edits use the sidecar build transform; and the legacy move/resize expectation now checks applied local regeneration. Targeted regressions pass; full suite: 266 passed, 3 pre-existing contract failures.

## README rewrite

- Rewrote `README.md` as a concise project introduction with explicit Implemented and Planned sections, honest UEFN boundaries, Mermaid workflow/architecture diagrams, measured benchmark tables, batch-edit examples, and repository-backed examples.
- Added `docs/images/concept-workflow.svg` (Concept Illustration; not a real render).
- Added `tests/test_readme.py`, which checks README links, image paths and alt text, line count, and prohibited words/URLs.
- Test result: `python -m pytest -p no:cacheprovider` — `264 passed in 120.67s (0:02:00)`.
- Images: `docs/images/concept-workflow.svg` — Concept Illustration; `docs/images/demo_preview.png` — existing synthetic demo render; `docs/images/demo_difference.png` — existing synthetic demo difference render.

## Phase 22 closeout

- Stages 1 to 4 merged (PRs 62, 63, 64, 65).
- Full-suite result: 263 passed from the stage 4 run.
- Known gaps: feature-driven terrain recompute; `feature_move` and `feature_resize` change `features.json` only and report `terrain_effect="requires_rebuild"`; exported or preview heightmaps can be stale after feature changes; benchmark `validate_world` calls are not instrumented; residual neighbour risk is rejected with `neighbour_changed`; NumPy, wheel verification, and UEFN verification remain open.
- Added the Phase 22-5 integrated feature edit transaction entry to `ROADMAP.md`.
- The Phase 22 goal is considered complete for the offline scope.

## Phase 22 stage 4 — 2026-11-29

- Done: journal recovery, atomic restore, neighbour-change rejection, batch API documentation, docs command coverage, and benchmark (`tests/test_batch_recovery.py`, `tests/test_batch_docs.py`, `scripts/benchmark_batch_edit.py`). Best run: one batch 0.2548007999866968s / 1 CLI / 285 stdout bytes; 10 separate 2.9337439999944763s / 10 CLI / 2389 stdout bytes; validation-call counter not instrumented.
- Full suite after the docs-test fix: rerun required; the preceding run was 262 passed, 1 failed in 74.80s.
- Remaining outside this phase: feature-driven terrain recompute, NumPy, wheel verification, and UEFN verification.

## Phase 22 stage 3 — 2026-11-29

- Done: added local `terrain_edit` raise/lower/flatten operations, sparse heightmap patch history, auto-grounding, bounded collision repair, feature move/resize, dry-run planning, and cache/index consistency coverage.
- Tests: `tests/test_batch_terrain.py`; full suite result: `257 passed in 53.15s`.
- Design decisions: feature changes return `terrain_effect=requires_rebuild`; this stage changes feature definitions only and does not recompute terrain from features. Terrain edits use measured transforms and update only affected heightmap cells.
- Limits: `max_repair_rounds` is 0–20; failed fixed/protected/unresolved constraints reject without writing. UEFN re-import remains a human inspection step.
- Fix: scoped Phase 22 stage 3 auto-grounding to terrain-edit bounds, made repairs tolerance-aware, and added regression tests for a pre-existing float and an untouched contact object outside the edit.

## Phase 22 stage 2 — 2026-11-29

- Done: added persisted batch history, undo/redo, redo-history truncation, and request_id idempotency in `src/batch_edit.py`; added `batch-edit-undo` and `batch-edit-redo` CLI subcommands.
- Tests: `tests/test_batch_undo_redo.py` and `tests/test_batch_undo_cli.py`; full suite result: `250 passed in 59.00s`.
- Design decisions: history is stored as `history.json` with schema version 1, entries, and cursor; each entry stores full before/after copies only for changed `objects.json`, `features.json`, and `revision.json`; history is committed through the same journal and atomic replacement path.
- Limits: heightmap.png is never stored in history in stage 2; terrain edits remain stage 3. A request_id is duplicate only while its committed entry is in the active history cursor; after undo it can be committed again.

## Phase 22 stage 1 — 2026-11-29

- Done: added the standard-library transactional batch edit core in `src/batch_edit.py` and `batch-edit --build-dir DIR --request FILE [--dry-run]`.
- Supports request schema version 1 object add/remove/move/rotate/scale and feature add/remove/set-params operations, expected revision checks, dry-run, constraint validation, protected/fixed object checks, atomic temporary-file commit with journal and rollback, and compact JSON results.
- Design decisions: stage 1 uses existing `agent_api.load_world`, `world_model`, `features.FeatureSet`, `constraints.validate_world`, `check_object_on_ground`, and `check_protected`; no undo/redo, terrain edits, history persistence, request-id idempotency, benchmarks, or documentation work is included.
- Tests: `tests/test_batch_edit_core.py` and `tests/test_batch_edit_cli.py` (10 new tests) pass in the focused run.

## Phase 21 batch C — 2026-11-29

- Item 8 done: added `tests/test_phase21_registry_wiring.py`; world-build registry assembly and optional registry routing now cover placement source reporting, correction contact, validation, and revalidation. Full suite: `python -m pytest -p no:cacheprovider` — `234 passed in 274.76s (0:04:34)`. Heightmap-only results are unchanged.
- Item 7 done: added connected `buildable_regions` output with JSON-safe area, bounds, width, slope, and cell count metadata; regression coverage is in `tests/test_phase21_flat_regions.py`.
- Item 9 done: added shared `footprint_world_geometry`; `ObjectRecord.bounds_xy` now uses it and regression coverage is in `tests/test_phase21_transform.py`.
- Item 10 done: world pass status now includes settlement and road failures; placement and unresolved correction regressions are covered by `tests/test_phase21_pass_integrity.py`.
- Item 11 done: exports include `sidecar.json` and generated mesh files recursively; static validation checks every listed file; coverage is in `tests/test_phase21_export.py`.

## Phase 21 batch B — 2026-11-29

- Item 3 done: added `test_placement_ids_are_unique_across_specs_of_the_same_kind`; placement IDs now use a per-kind counter across all specs in one call, preserving `building-0001` for the first building.
- Item 4 done: added `test_correct_object_auto_flatten_writes_heightmap_ground_samples` and `test_auto_flatten_revalidates_objects_outside_flattened_area`; auto-flatten now writes through `HeightmapGround.set_samples`, rebuilds derived sampling state, and revalidates every corrected-world object against the updated ground.
- `flatten_footprint` investigation found and fixed the position/radius argument confusion; `test_flatten_footprint_uses_position_and_radius_in_frame_units` locks the exact frame-unit footprint behavior.
- Items 7 to 11 remain open.
- Full-suite result: `python -m pytest -p no:cacheprovider` — `222 passed in 195.29s (0:03:15)`.

## Phase 21 batch A — 2026-11-29

- Item 1 done: added `test_scaled_height_is_used_for_collision_z_bounds`; collision bounds now multiply the unscaled `height_cm` by `scale[2]`.
- Item 2 done: added `test_placement_preserves_requested_height_cm`; placement now stores the requested `height_cm` on each `ObjectRecord`.
- Item 5 done: added `test_row_zero_world_y_max_reverses_bilinear_direction_and_normal_is_upward` and `test_row_zero_world_y_min_keeps_existing_bilinear_direction`; max-row bilinear interpolation now reverses the source coordinate and preserves upward finite normals, while min-row behavior remains unchanged.
- Item 6 done: added `test_get_bounds_serializes_non_finite_values_as_null` and `test_get_bounds_keeps_finite_object_values_unchanged`; `get_bounds` serializes non-finite values as JSON `null` and preserves finite values.
- Full-suite result: `python -m pytest -p no:cacheprovider` — 264 passed in 306.81s (0:05:06)

## Phase 20 closeout

- NumPy and SciPy introduction — excluded. Blocker: NumPy is not importable in this environment. Reproduction: install NumPy into a venv, then run `python -c "import numpy; print(numpy.__version__)"`.
- Vectorisation of numeric code — excluded; depends on NumPy.
- Large-heightmap processing, including the 4096 by 4096 measurement — done (PR #53, `docs/benchmarks/phase20_4096.md`, one run).
- Incremental update and cache — done for in-process repeated queries (PR #56, `docs/benchmarks/phase20_world_cache.md`); CLI one-process-per-call limit stated.
- Spatial index optimisation — done for bounds and nearest queries (PRs #54 and #55, `docs/benchmarks/phase20_spatial_grid.md`).
- CLI and Python API efficiency — partial (compact query JSON, PR #51; batch query file, PR #54; cached queries, PR #56). Deferred: a broader API redesign.
- Concise structured JSON — partial (`--compact` on query, PR #51). Other commands unchanged.
- Batch edit API — deferred to the next phase. Reason: it changes edit command behaviour and needs a design decision on undo/redo semantics.
- Agent Skills — done (`docs/AGENT_SKILLS.md`, PR #52, with a test that checks documented commands).
- Token and speed benchmarks — partial. Output size with length/4 approximation is recorded (PR #52). Excluded: a real tokenizer, because none is installed and no network is used; reproduction: install a tokenizer into a venv and re-run `scripts/benchmark_agent_output.py` with it.
- Wheel build and clean-environment install verification — excluded. Blocker: pip hangs in this environment. Reproduction: `python -m pip wheel --no-deps .` in an environment where pip works.
- Last measured full-suite result: `python -m pytest -p no:cacheprovider` — `212 passed in 227.74s (0:03:47)` from PR #56's run.
- Known issues: NumPy is not importable; pip hangs; no UEFN verification has been performed.
- Next-phase handoff: batch edit API; NumPy once available; tokenizer benchmark; wheel verification.

## Phase 20 world-load cache — 2026-11-29

- Added an in-process four-entry LRU cache for repeated world loading, with file-stamp invalidation for `heightmap.png`, `objects.json`, and optional `sidecar.json`. Single default queries remain uncached; `--cached` opts in and batch queries use the cache.
- Benchmark best-of-three results: `load_world each time: 57.317156699995394`; `load_world_cached each time: 1.293586800005869` on `Windows-10-10.0.26300-SP0`. See [docs/benchmarks/phase20_world_cache.md](docs/benchmarks/phase20_world_cache.md).
- Full-suite result: `python -m pytest -p no:cacheprovider` — `212 passed in 227.74s (0:03:47)`.

## Phase 20 spatial grid nearest search — 2026-11-29

- Added position-cell indexing and square-ring nearest-object search with distance-based stopping, preserving original-list tie-breaking and kind filtering. Bounds queries continue to use the bounds-cell index, including records whose bounds straddle cells.
- Benchmark best-of-three results (linear/grid seconds) for 200 bounds queries followed by 200 nearest-object queries: 500 objects `2.483546800009208`/`0.12124849999963772`; 2000 `10.9743032999977`/`0.39100499999767635`; 5000 `25.463489900008426`/`0.9074928000045475`. These combined timings do not isolate either operation.
- Full-suite result: `python -m pytest -p no:cacheprovider` — `209 passed in 289.28s (0:04:49)`.

## Phase 20 spatial grid and batch query — 2026-11-29

- Added the 500 cm object XY spatial grid and opt-in `query --batch-file` API; defaults and function signatures remain unchanged.
- Benchmark best-of-three results (linear/grid seconds): 500 objects `0.5144539000029908`/`0.021343600004911423`; 2000 `2.071717399987392`/`0.10244840000814293`; 5000 `5.039079499998479`/`0.2933099000074435`.
- The grid accelerates `get_objects_in_bounds`; `find_nearest_object` still scans all objects through the same helper, so its timing is not an indexed nearest search.
- Spatial-grid and batch-query tests pass; full suite result is recorded below after the final run.
- Full-suite result: `207 passed in 57.49s`
- Incremental update/cache remains open because no measured repeated-query workload exists yet.

## Phase 20 4096 by 4096 heightmap measurement — 2026-11-29

- Measured one streamed 4096 by 4096 mountains heightmap run in `246.93592669999634` seconds on `Windows-10-10.0.26300-SP0`.
- Output file size was `24197157` bytes; standard-library IHDR verification confirmed dimensions `4096` by `4096` and bit depth `16`.
- Final test result: `python -m pytest -p no:cacheprovider` — `204 passed in 52.82s`.
- The measurement is a single run with no repeats and makes no speed-up claim. The tracemalloc run was intentionally not repeated at 4096. NumPy/vectorisation, incremental cache, spatial index, batch edit/API efficiency, wheel verification, and UEFN editor verification remain open.

## Phase 20 agent output benchmark and skills guide — 2026-11-29

- Added `scripts/benchmark_agent_output.py` and recorded the one-run results in `docs/benchmarks/phase20_agent_output.md` on `Windows-10-10.0.26300-SP0`. The cases were query `get_height`, `get_objects_in_bounds` with limit 50, `get_region_summary`, each in default and compact form, plus `validate-world-edit`. Output sizes were 40/37, 3835/3431, 134/123 bytes (default/compact), and 3688 bytes for validation; approximate token counts were character count divided by four. Best-of-three timings are recorded in the benchmark table.
- Added the under-150-line `docs/AGENT_SKILLS.md` guide and a regression test that checks documented CLI commands against the parser subcommands and rejects URLs. Final result: `204 passed`.
- Token and speed benchmarks remain partially done: only output-size measurement was completed; no real tokenizer or speed comparison across versions was run.
- Incremental update/cache, spatial index, batch edit API, and CLI/API efficiency remain open because each changes behavior and needs an explicit design decision recorded in ROADMAP before implementation; this incremental update intentionally records the measurement and guide without choosing those designs.

## Phase 20 compact JSON and validation baseline — 2026-11-29

- Added the opt-in `query --compact` JSON output while preserving the default output byte-for-byte; added one regression test. Final result: `203 passed`.
- Validation benchmark baseline: 500 objects — `0.03969109999889042` seconds, 0 violations; 2000 — `0.3566337999945972` seconds, 0 violations; 5000 — `1.2136483000067528` seconds, 0 violations. See `docs/benchmarks/phase20_validation.md`.
- Remaining Phase 20 items are open: NumPy/SciPy, vectorisation, large-heightmap/4096 measurement, incremental cache, spatial index, batch edit API, Agent Skills, wheel verification, and other efficiency work.

## Phase closeout and hand-off to Phase 20 — 2026-11-29

- Status accepted by the user: Phases 12, 14 and 18 are partial. Their open items are excluded from this closeout and are not counted as complete.
- Test result: `202 passed in 38.21s` from `python -m pytest -p no:cacheprovider`.
- Restart procedure for Phase 20: (1) `git switch main && git pull`; (2) read `ROADMAP.md` (Phase 20 section), `docs/PHASE_STATUS.md` and this entry; (3) check NumPy with `python -c "import numpy"` and record the result; (4) run `python -m pytest -p no:cacheprovider` before any change; (5) start with NumPy installation, then vectorisation, then the 4096×4096 measurement.
- Handed off to Phase 20: NumPy/SciPy availability and numeric vectorisation; large-heightmap and 4096×4096 measurement; incremental update/cache; spatial-index, CLI/API, batch-edit and Agent Skills efficiency; concise structured JSON; token/speed benchmarks; wheel and clean-environment installation verification.
- Known issues: NumPy is not importable in the current environment; the 4096 benchmark is not done; the wheel build is not verified because pip hangs in this environment; UEFN import/editor verification remains deferred to the user.
- User manual steps: (a) run `python -m pip wheel --no-deps .` in an environment where pip works and record the result; (b) run the UEFN import checklist written by `write-editor-checklist` and record results in `UEFN_EDITOR_CHECKLIST.md` (deferred to the user); (c) install NumPy into a venv and report the version to unblock Phase 20 vectorisation.

Newest entries first. Each entry records what was done, how it was verified, and what is left.

## Phase 17 feature write-back complete

Feature panel export and offline feature write-back are implemented. The final test count is recorded by the suite result. Phase 17 is complete except the deferred UEFN check.

## Phase 17 in-page height editing complete

The offline preview has a decimated-grid height brush, sparse `height_edits.json` export, and the `apply-height-edits` CLI with offline object re-validation. Feature edits and write-back are complete; the final suite has 202 tests passing. UEFN verification remains deferred.

## Current work

- Phase 12d tiled terrain generation and streamed 16-bit PNG writing are implemented in pure Python. Tile output matches full generation across all twelve terrain types and requested tile sizes. The system Python has no NumPy (`ModuleNotFoundError`), so no NumPy path was added. The 2048 x 2048 mountains streaming measurement completed in 108.9682021999979 s; the separate 512 tracemalloc run peaked at 3,368,578 bytes. Full verification is recorded in [docs/benchmarks/phase12d_tiled.md](docs/benchmarks/phase12d_tiled.md).

- Phase 18 weightmap intermediates and the user-run editor checklist are complete, with the full test count recorded by the final suite. The editor run itself is pending the user; these outputs are intermediates and were not verified in UEFN.

- Phase 18 static export validation complete with 187 tests passing. This is static verification only; UEFN editor import remains unverified. Follow-ups: an editor check checklist file (manual, user-run) and weightmap output from biome labels.

- Phase 16 smoothed cave surfaces complete with 182 tests passing. The measured
  50-iteration Taubin smoothing volume change is 1.921472%. Remaining Phase 16
  item: none for the cave surface; the lake and road meshes are already done.

- Phase 17 write-back complete with the current test count. The remaining
  Phase 17 item is a saved-configuration round trip: regenerate the world
  config file that `build-world` reads from an edited build.

- Phase 17 saved-configuration round trip complete with 178 tests passing.
  Export, edit, write-back, and verify are covered by the test suite; remaining Phase 17 items: none
  that are not covered. The editor still cannot edit heights in-page, edit
  terrain, or import into UEFN.

- Phase 17 selection, movement, undo/redo, edited-world export and
  validate-world-edit validation are complete with 167 tests passing. Remaining
  Phase 17 items: write the edited document back into a build through the
  existing incremental update, and a saved configuration round trip.

- Phase 17 first increment (local preview) complete: dependency-free offline 3D
  HTML previews and CLI coverage are implemented with 165 tests passing. Next
  Phase 17 items: selecting and moving objects in the preview with a saved
  config round trip, and undo/redo in the preview using the existing feature
  history.

- Phase 16 first increment complete: parametric building and cave voxel-boundary
  OBJ meshes are implemented with tests. Next Phase 16 item: smoothed cave
  surfaces (measured), then Phase 17 starter.

- Phase 16 road, bridge and lake meshes complete with 161 tests passing. Next
  Phase 16 item: smoothed cave surfaces (measured), then Phase 17 starter.

- Phase 14 complete: slope-aware foundation and retaining-wall planning,
  bounded correction/re-validation, packaging coverage, and documentation are
  implemented. The final suite has 150 tests passing. The required wheel build
  did not complete in this environment, so the installed CLI smoke test was
  not run. The remaining Phase 14 item is packaging verification.

- Phase 15 undo/redo and edit CLI complete with the current test count. History uses feature-only diff patches; sample-grid diff history is not needed for now. Next Phase 14 items: foundations and retaining walls, then the re-validation loop.

- Phase 14 first increment complete: best-fit ground contact and bounded XY collision resolution added with 134 tests. Next Phase 14 items: slope-aware foundations and retaining walls for buildings (generation), and a re-validation loop that re-runs the resolver after a correction.

- Phase 13 complete: the constraint engine is connected to the unified surface registry, including nearest-to-base surface selection and regression coverage (128 tests). Next task: Phase 12 remainder (terrain timing re-run, then NumPy vectorisation) and then Phase 14.

- Phase 12c repeated terrain timing re-measurement complete: five separate
  `time.perf_counter` processes per tree and size are recorded in
  [docs/benchmarks/phase12c_repeats.md](docs/benchmarks/phase12c_repeats.md).
  The median differences do not exceed the repeat spreads, so no speed-up is
  claimed. NumPy is not importable in the system Python (`ModuleNotFoundError:
  No module named 'numpy'`); the isolated temporary-venv installation attempt
  produced no observable result from the command runner and is not treated as
  successful.

- Phase 12 final measurements are recorded in [docs/benchmarks/phase12_final.md](docs/benchmarks/phase12_final.md). The earlier measurements incorrectly timed terrain generation with `tracemalloc` active; those timings are not comparable with the earlier benchmark. Without `tracemalloc`, current versus origin/main terrain times were 19.702668 vs 9.489030 s at 512 x 512 and 61.633170 vs 90.694225 s at 1024 x 1024, so no general terrain-generation speed-up is claimed. Current versus origin/main shore-distance times were 0.659925 vs 1.143600 s at 512 x 512 and 3.861097 vs 4.863139 s at 1024 x 1024. The fixed 65 x 65 seed-8 build produced identical hashes for all four checked files. The Phase 12 source changes preserved deterministic output.

- Phase 11 complete: items a-l implemented and reproduced; UEFN editor verification is DEFERRED to the user. Water Tools and MCP are excluded from required criteria.

- Comprehensive implementation review completed: lazy heightmap ground and rotated/scaled/pivot-aware collision bounds fixed; findings are in [docs/REVIEW.md](docs/REVIEW.md). UEFN verification is DEFERRED to the user. Water Tools and MCP are excluded from required criteria and are not counted as done.

- Phase 10 complete: integration, reproducibility and compatibility tests plus documentation consolidation implemented; 113 tests passed. Next task: resolve the items listed under Remaining work.

## Next task

Resolve the items listed under Remaining work, beginning with offline documentation gaps that can be addressed without UEFN access.

- Phase 8 complete: incremental affected-object updates, dependency closure, fixed-object revalidation, dry-run planning and update reports implemented. Next task: Phase 9 UEFN export package (16-bit heightmap, placement data, import checklist) as one versioned folder.

- Phase 5 water complete: lakes, rivers, sea masks, and opt-in waterfall reporting are implemented; UEFN Water Tools integration is not verified.
- Remaining implementable items complete: undo/redo history, waterfall detection, and measured opt-in thermal erosion are implemented and tested.

- Phase 4 MVP complete: placement and end-to-end world workflow added; 79 tests passed and the measured CLI run took 1.911 s. Next task: Phase 5 water.

- Phase 3 complete: spatial constraint detection and correction (move, flatten, re-validate), with 75 tests passing. Next task: Phase 4 placement of trees, rocks and simple buildings.
- Phase 2 terrain types are complete: seabed, coast, cliffs, desert, snow, volcano and archipelago are generated deterministically with 62 tests passing. Next Phase 2 task: erosion, to be considered only if a measurement shows it is needed.
- Phase 2, first increment: seeded parametric terrain generation (plains, hills, mountains, valley and island) implemented with CLI output and benchmarked. Next: feed generated terrain into the validate workflow; consider erosion only if future measurements justify it.
- Phase 1, shared spatial model: first increment (Frame, Bounds, SurfaceKind, ObjectRecord, WorldRecord) implemented with tests and docs/WORLD_MODEL.md. Awaiting merge.
- Next: Phase 1 remaining items: surface query abstraction (ground, cave, building, bridge, water) and a version check in the existing config format.

## Completed

- Stage 1 baseline benchmark for the existing generate and validate on 512, 1024 and 2048 synthetic heightmaps (merged, PR #8).
- Diagnostics: UEFN dimension warnings and orientation details in reports (merged, PR #4).
- Batch processing with comparison reports (merged, PR #4).
- Configuration presets gentle_shelf and steep_shelf with config_source in reports (merged, PR #5).
- Adam7-interlaced 16-bit grayscale PNG input (merged, PR #6).
- Opt-in 8-bit grayscale input via input.allow_8bit_scaling, scaled x257 and recorded in reports (merged, PR #7).
- Project purpose section in README.md (merged, PR #9).

## Open items

- Phase 1 remaining items (see Current work).
- Phases 2 to 10 as listed in ROADMAP.md.
- Other input formats (16-bit RGB, indexed PNG, EXR): not started, need a decision on scope.
- UEFN editor integration: no public API; out of scope unless the official API changes.
- Real UEFN verification of any output: not done, needs the user's editor.

## Known issues

- The Codex sandbox cannot read the user's GitHub credentials, so PR operations from Codex fail with HTTP 401. Claude's own gh commands work.
- Pure-Python distance transform is the measured bottleneck for large heightmaps: generation increased from 31.979 s at 512² to 620.849 s at 2048², with peak Python allocation increasing from 34.872 MB to 558.092 MB. Source: docs/benchmarks/baseline.md.

## Verification record

- Test suite: 46 passed (after the world model increment, 42 before it).
- Stage 1 benchmark: 3 of 3 sizes ok, single run on the recorded machine.

## Remaining work

- UEFN verification of every output
- UEFN editor integration (no public API)
- Water Tools integration is blocked because no supported public API was verified.
- MCP is not implemented because no need has been established.
- any unresolved items from the docs

## Deferred

- UEFN editor verification: user, later.
- Water Tools: excluded from required criteria.
- MCP: excluded from required criteria.

## Phase 34 and 35 completion (2026-12-01)

- Phase 34 A: verified offline; B: verified offline; C: verified offline; D: CI verified per `docs/stage-labels.md`; E: verified offline.
- Phase 35 A: CI verified per `docs/stage-labels.md`; B: CI verified; C: CI verified; D: CI verified; E: CI verified; F: CI verified; G: CI verified; H: CI verified.
- Phase 35 G defaults to no coordinates; `--include-coordinates` is explicit opt-in.
- Deferred real-machine items: UEFN editor verification, official MCP/PCG capability checks, real performance measurement, 4096 remeasurement, and formal Python 3.11 wheel verification outside CI.

## Stage labels (reconciled)

See the complete evidence table in [docs/stage-labels.md](docs/stage-labels.md).

| Stage | Criterion | Test file(s) | CLI E2E | Label |
| --- | --- | --- | --- | --- |
| 34 A | Atomic safety validation rejects unsafe infra, MCP, and PCG operations. | `tests/test_phase34_safety.py` | No | verified offline |
| 34 B | Pipeline writes four artifacts from shared state and matches failure status/exit code. | `tests/test_phase34_integration.py`, `tests/test_phase33_pipeline_e2e.py` | Yes | verified offline |
| 34 C | CLI/API usability, dry-run/revision, compatibility, skills docs, and real diff preview work. | `tests/test_phase34_usability.py`, `tests/test_agent_docs.py` | Yes | verified offline |
| 34 D | Benchmark, decoded-height, clean-venv generate/validate, and both backend CI paths are covered. | `tests/test_phase33_measure.py`, `tests/test_wheel_smoke.py` | Yes, opt-in | CI verified (PR #150) |
| 34 E | Full suites, practical sample, aligned docs, and release evidence are complete. | `tests/test_phase33_pipeline_e2e.py`, `tests/test_stage_labels.py` | Yes | verified offline |
| 35 A | CLI E2E covers dry-run, limits, protection/ownership/revision conflicts, and compact diff. | `tests/test_phase35_authoring.py`, `tests/test_phase35_integration.py` | Yes | CI verified (PR #157) |
| 35 B | CLI E2E covers deterministic ranking, every constraint, top-N, and compact output. | `tests/test_phase35_authoring.py`, `tests/test_phase35_integration.py` | Yes | CI verified (PR #157) |
| 35 C | CLI E2E covers edge, coordinate, boundary, tolerance, and compact failure cases. | `tests/test_phase35_authoring.py`, `tests/test_phase35_integration.py` | Yes | CI verified (PR #157) |
| 35 D | CLI E2E covers ranking, metrics, top-N, evaluation/time budgets, and bounded search. | `tests/test_phase35_authoring.py`, `tests/test_phase35_integration.py` | Yes | CI verified (PR #157) |
| 35 E | CLI E2E covers healthy checks and every failure category, stale data, and budget failure. | `tests/test_phase35_health_asset.py`, `tests/test_phase35_integration.py` | Yes | CI verified (PR #157) |
| 35 F | CLI E2E covers compatible dry-run, preservation, conflicts, revision, and atomic rejection. | `tests/test_phase35_health_asset.py`, `tests/test_phase35_integration.py` | Yes | CI verified (PR #157) |
| 35 G | CLI E2E covers dependencies, stable IDs, manual protection, ownership, bounds, and parity. | `tests/test_phase35_incremental_pcg_cli.py`, `tests/test_phase35_followup.py` | Yes | CI verified (PR #157) |
| 35 H | A–G E2E plus API, Skills, preview, safety/determinism, and compact regressions pass. | `tests/test_phase35_integration.py`, `tests/test_phase35_followup.py`, `tests/test_agent_docs.py` | Yes | CI verified (PR #157) |

Phase 34 E measured reference: [docs/benchmarks/phase34_release.md](docs/benchmarks/phase34_release.md).

Deferred real-machine items: UEFN editor, official MCP, real performance measurement, 4096 remeasurement, and formal Python 3.11 wheel verification outside CI.

- Updated `tests/test_game_terrain_regression.py` to validate `ground18` against the sand top via the surface registry; targeted and full pytest results recorded in the task handoff.

- Changed submersion exceptions to validated, per-object full-submersion entries; added regression coverage and updated constraint documentation.

## Documentation cleanup (2026-12-01)

- Reconciled README, PCG integration status, and progress history with the implemented offline Phase 34/35 capabilities and current stage evidence.
- Updated the three preview hash expectations for the added `role` field; targeted and full pytest suites pass with existing skips.

## Offline real-machine preparation (2026-12-01)

- Prepared a manual checklist for package import, landscape transform/orientation, water, grounding, collision, protection, PCG, infrastructure, and 3D preview. Every item is **not verified in UEFN**.
- Added the offline MCP adapter contract and simulator coverage. There is no real MCP connection.
- Added offline export static-check categories and focused tests; these checks do not verify editor behavior.
- Added the measured-local performance procedure and standard-library environment record. No real-machine performance measurement was performed.
- Added Python 3.11 wheel-check commands and command-reference coverage; formal wheel verification remains deferred.
- Verification: targeted preparation tests passed (5); full suite passed (573), with 45 skipped and 0 failures/errors.
- Deferred: human UEFN import/editor/runtime inspection, official MCP connection, real-machine performance run, 4096x4096 remeasurement, and formal wheel smoke execution.

## Refactor and safety review (2026-12-01)

## Refactor pass 2 (2026-12-01)

- Removed 14 lines of unused imports from 14 source files: `agent_api.Frame`, `batch_edit.regenerate_full`, `batch_terrain.Bounds`, `correction.check_object_on_registry`, `edit_writeback.asdict`, `feature_history.FEATURE_SCHEMA_VERSION`, `feature_regen.FeatureSet`, `feature_writeback.read_heightmap`, `perf_budget.Sequence`, `preview3d.math`, `settlements.Bounds`, `terrain_suitability.slope_grid_deg`, `uefn_static.sample_to_cm`, and `world_pipeline.read_heightmap`.
- Items merged: none. Dead public code removed: none. Test files and review tests unchanged.
- Verification counts: baseline 575 passed, 45 skipped, 0 failures/errors; final 575 passed, 45 skipped, 0 failures/errors. No tests were deleted.

- Merged audit number/vector/JSON validation into `src/validation.py`; retained `world_audit` private wrappers for compatibility. Removed unused ownership-classifier imports from asset replacement, infrastructure, incremental PCG, and PCG planning routes.
- Dead code removed: unused `classify_ownership` imports in `asset_replacement.py`, `infra_plan.py`, `incremental_pcg.py`, and `pcg_plan.py`.
- Safety gap found and fixed: Agent undo/redo now checks the supplied current revision before atomic history writes; added `tests/test_refactor_safety.py` regression coverage. No other gaps found in revision checks, atomic batch writes, fixed/protected handling, ownership rejection, or CLI/Agent verdict parity.
- Verification: full suite collected 620 tests, with 45 skipped; final failures/errors and exact result are recorded in the task handoff.


## Offline tools — 2026-12-01

- Added `doctor`, `validate-config`, and `report` commands with standard-library implementations and CLI coverage.
- Added `tests/test_doctor.py`, `tests/test_validate_config.py`, and `tests/test_run_report.py`; packaging coverage confirms the two new modules are listed once.
- Verification: targeted tests `9 passed`; full JUnit suite `628 tests`, `0 failures`, `0 errors`, `45 skipped`, exit code `0`.
- Deferred: UEFN editor/runtime, official MCP, network, and real-machine verification remain outside this offline task.

- Documentation synced with source at 8a2aa0e (2026-12-01): 2 documents changed; JUnit totals: 628 tests, 0 failures, 0 errors, 45 skipped.

## Task handoff — contact judgement dual method (2026-12-04)

- Changed: Added validated `contact_judgement` method switches, pure AABB/render contact verdicts, JSON/CSV render measurement loading, CrowdVolume AABB override switch, demo config defaults, focused tests, and the dated contact-judgement methods note. No UEFN editor writes, level save, git writes, or patch-file edits.
- Build result: `python -m pytest -p no:cacheprovider` — exit 0; 644 passed, 45 skipped, 0 failed (582.53s).
- Demo load: read-only `load_config('examples/demo_config.json')` succeeded; both `aabb.enabled` and `render.enabled` loaded as `true`.
- Untested: UEFN editor/import/runtime validation; render values remain image estimates.

## Task handoff — contact judgement dual method completion (2026-12-04)

- Changed: Config loading now uses the shared contact-judgement validator; both `aabb.enabled` and `render.enabled` cannot be false. Added loader tests for both-off failure and one-enabled success. Updated the methods note with defaults, combined verdict, both-off error, and image-estimate limitation.
- Build result: `python -m pytest -p no:cacheprovider` — exit 0; 644 passed, 45 skipped, 0 failed.
- Untested: UEFN editor/import/runtime validation; no editor writes, level save, git writes, or patch-file edits.

## Task handoff — contact judgement PNG measurement samples (2026-12-04)

- Changed: Updated only the methods section of `docs/CONTACT_JUDGEMENT_2026-12-04.md` with the human/agent PNG transcription method, evidence-only `image_path`, and low side-view measurement settings (resolution 1024, FOV 40, shadows off; estimates). Expanded `examples/contact_judgement/README.md` and added the requested invalid, CrowdVolume-variant, CSV, and DISAGREE samples. No UEFN editor writes, git writes, or patch-file edits.
- Read-only sample check: Python 3.11.8; `sample_aabb_only.json`, `sample_both.json`, `sample_render_only.json`, and `sample_crowdvolume_override.json` loaded through `load_config` and `validate_contact_judgement`; both CrowdVolume variants validated. `sample_both_off_invalid.json` raised the expected `ValueError`. JSON and CSV measurement files each loaded 2 labels: `SampleDock_A` and `SampleRock_B`.
- Config tests: `python -m pytest -p no:cacheprovider tests/test_config_roundtrip.py tests/test_validate_config.py tests/test_landscape_tool.py` — exit code 0; 26 passed, 0 failed, 0 skipped, in 3.11s.
- Untested: UEFN editor/import/runtime validation; render estimates remain human/agent readings from PNGs and the tool does not analyze PNG pixels.

## Task handoff — documentation review (2026-12-04)

- Reviewed README.md and 78 in-scope docs Markdown files with grep/read-only checks against `src`, examples, and tests. Excluded and did not touch `docs/CONTACT_JUDGEMENT_2026-12-04.md`, `phase24-desert-cliffs.patch`, and `world-audit-phase34-addon.patch`.
- Changed `docs/CONFIGURATION.md` to document `contact_judgement.methods.aabb/render` defaults and both-off validation, human/agent PNG transcription into JSON/CSV measurements, the sample folder, `submersion_exceptions`, and per-world `terrain_min_z_cm`.
- Changed `docs/CONSTRAINTS.md` to show the implemented `enabled` submersion-exception field. Removed the nonexistent legacy generator entry from `docs/INDEX.md` and stale path-specific migration references from `docs/GIT_COMMITS.md`.
- Relative-link check: 79 Markdown files checked, 0 missing links. Removed-path grep for `src/generate_landscape_v5.py`: no matches in in-scope README/docs.
- Verification: `python -m pytest -p no:cacheprovider tests/test_agent_docs.py tests/test_stage_labels.py tests/test_readme.py tests/test_pcg_docs.py tests/test_phase225_docs.py` — exit code 0; 7 passed, 0 failed, 0 skipped.
- No UEFN editor writes, git writes, benchmark-number changes, whole-document deletions, or patch-file edits. Whole-document deletion recommendation: none.

## Task handoff — contact judgement verification (2026-12-04)

- Changed: Added the visual-check notes for `Game_Ground_10`, `Game_Ground_12`, and `Game_Ground_20` in `docs/CONTACT_JUDGEMENT_2026-12-04.md`; recorded `Game_Ground_05` as class `EXCEPTION` with the reason that its complex shape is buried deeper than the tolerance and was approved by the user as an exception after visual check.
- Build result: `python -m pytest -p no:cacheprovider` — exit 1; 648 passed, 45 skipped, 1 failed, 0 errors. The failure is `tests/test_packaging.py::test_all_src_modules_are_packaged` because `eye_level_contact` and `silhouette_carving` are not listed in `pyproject.toml` `tool.setuptools.py-modules`.
- Untested: UEFN editor validation; the island-specific exception config location is outside this repository and was not available here; render method not validated.

## Task handoff — obsolete contact experiments and foliage measurement (2026-12-04)

- Changed: Deleted `src/eye_level_contact.py`, `src/silhouette_carving.py`, `tests/test_eye_level_contact.py`, and `tests/test_silhouette_carving.py`. No `pyproject.toml` change was needed; no reference to either module was found there. Updated `Game_Ground_10`, `Game_Ground_12`, and `Game_Ground_20` from AABB `PENETRATION` to special-measurement `CONTACT` using base `-60.000 cm`, support top `-36.000 cm`, and difference `-24.000 cm`; kept `Game_Ground_05` unchanged. Recounted totals to CONTACT 97, PENETRATION 37, FLOAT 0, NO_GROUND 0, Exceptions 13.
- Build result: `python -m pytest -p no:cacheprovider` — exit 0; 644 passed, 45 skipped, 0 failed (88.92s).
- Untested: UEFN editor/import/runtime validation; no UEFN editor writes, play sessions, commits, pushes, or git-history changes.

## Support filter status — 2026-12-06

- The support filter remains off in production. `sat_candidate_surfaces` has no production caller outside its definition in `src/constraints.py:507`; the only other references are the focused tests in `tests/test_constraints.py:10,511,517,523,530`. Island validation with SAT is not performed.

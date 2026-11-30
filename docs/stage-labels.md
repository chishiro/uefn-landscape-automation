# Stage evidence reconciliation

Labels use the exact spec vocabulary: `implemented`, `verified offline`, `CI
verified`, and `not verified`. A stage is not raised above `not verified`
unless its tests exercise the stated completion criterion.

| Stage | Spec completion criterion (one line) | Test file(s) covering it | CLI E2E? | Evidence label |
| --- | --- | --- | --- | --- |
| Phase 34 A | Safety validation is atomic and rejects unsafe infra, MCP, and PCG operations. | `tests/test_phase34_safety.py` | No | verified offline |
| Phase 34 B | Pipeline writes four artifacts from shared state and agrees on failure status/exit code. | `tests/test_phase34_integration.py`, `tests/test_phase33_pipeline_e2e.py` | Yes (`tests/test_phase34_integration.py`) | verified offline |
| Phase 34 C | Agent API/CLI usability, dry-run/revision behavior, compatibility, skills docs, and real diff preview work. | `tests/test_phase34_usability.py`, `tests/test_agent_docs.py` | Yes (`tests/test_phase34_usability.py`) | verified offline |
| Phase 34 D | Benchmark separation, decoded height comparison, clean-venv generate/validate, and both backend CI paths are covered. | `tests/test_phase33_measure.py`, `tests/test_wheel_smoke.py` | Yes (`tests/test_wheel_smoke.py`, opt-in) | not verified — clean-venv test is opt-in and no Phase 34 CI run is recorded |
| Phase 34 E | Full regression/end-to-end/full suites, practical sample, aligned docs, and release evidence are complete. | `tests/test_phase33_pipeline_e2e.py`, `tests/test_stage_labels.py` | Yes (`tests/test_phase33_pipeline_e2e.py`) | verified offline |
| Phase 35 A | CLI E2E covers allowed dry-run, volume limits, protection/ownership/revision conflicts, and compact diff. | `tests/test_phase35_authoring.py`, `tests/test_phase35_integration.py` | Yes (`tests/test_phase35_authoring.py`) | not verified — the current tests do not cover every required limit/conflict case in one E2E test |
| Phase 35 B | CLI E2E covers deterministic suitability ranking, every constraint, top-N, and compact output. | `tests/test_phase35_authoring.py`, `tests/test_phase35_integration.py` | Yes (`tests/test_phase35_authoring.py`) | not verified — constraint-by-constraint CLI coverage is incomplete |
| Phase 35 C | CLI E2E covers matching/mismatched tile edges, coordinates, boundaries, tolerance equality, and compact failures. | `tests/test_phase35_authoring.py`, `tests/test_phase35_integration.py` | Yes (`tests/test_phase35_authoring.py`) | not verified — coordinate/boundary failure cases are missing |
| Phase 35 D | CLI E2E covers deterministic seed ranking, metrics, top-N, evaluation/time budgets, and bounded search. | `tests/test_phase35_authoring.py`, `tests/test_phase35_integration.py` | Yes (`tests/test_phase35_authoring.py`) | not verified — time-budget and ordering coverage is incomplete |
| Phase 35 E | CLI E2E covers healthy health checks and every failure category, including stale data and budget failure. | `tests/test_phase35_health_asset.py`, `tests/test_phase35_integration.py` | Yes (`tests/test_phase35_integration.py`) | not verified — healthy and all categorized CLI failure paths are not covered together |
| Phase 35 F | CLI E2E covers compatible dry-run, preservation, ownership/metadata/revision conflicts, and atomic unchanged rejection. | `tests/test_phase35_health_asset.py`, `tests/test_phase35_integration.py` | Yes (`tests/test_phase35_health_asset.py`) | not verified — metadata/dimensions/collision rejection coverage is incomplete |
| Phase 35 G | CLI E2E covers dependency expansion, stable IDs, manual protection, ownership, bounds, and dry-run/apply parity. | `tests/test_phase35_incremental_pcg_cli.py`, `tests/test_phase35_followup.py` | Yes (`tests/test_phase35_incremental_pcg_cli.py`) | not verified — bounded-region and all apply parity requirements are not covered in one complete E2E |
| Phase 35 H | Every A–G CLI E2E plus Agent API, Skills, preview, safety/determinism, and compact-output regression coverage passes. | `tests/test_phase35_integration.py`, `tests/test_phase35_followup.py`, `tests/test_agent_docs.py` | Yes (`tests/test_phase35_integration.py`) | not verified — the required complete integration suite is not established |

Phase 34 E's measured reference is [phase34_release.md](benchmarks/phase34_release.md).

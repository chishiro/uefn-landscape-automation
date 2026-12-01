# Phase 22-5 regeneration benchmark

command: python scripts/benchmark_phase225.py
machine: Windows-10-10.0.26300-SP0

| Measurement | Value |
| --- | ---: |
| full_regeneration_seconds_best_of_3 | 0.2470134000031976 |
| local_regeneration_seconds_best_of_3 | 0.08665900000778493 |
| local_region_cells (calculated from the changed-region bounds, not an instrumented operation count) | 840 |
| total_cells | 263169 |
| validate_world_calls_one_feature_add_batch | 2 |
| one_batch_cli_invocations | 1 |
| one_batch_stdout_bytes | 356 |
| three_separate_cli_invocations | 3 |
| three_separate_stdout_bytes | 1024 |
| peak_memory_bytes_tracemalloc_129x129 | 431712 |
| batch_result_json_bytes | 352 |

## Limits

- Sizes measured: 513 × 513 for regeneration and 129 × 129 for tracemalloc.
- tracemalloc was used only at 129 × 129 because it is slow.
- Measurements are from one machine.
- Best-of-three applies to the regeneration timings where stated.
- UEFN is not involved.

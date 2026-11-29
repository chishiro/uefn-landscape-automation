# Phase 23 dependency benchmark

Command:

```text
python scripts/benchmark_dependency.py
```

Machine note: Windows-10-10.0.26300-SP0, Intel64 Family 6 Model 186 Stepping 2, GenuineIntel; Python 3.11.8.

The benchmark uses a 4096 x 4096 cm area, a 300 x 300 cm changed region, and 200 queries per operation. Each timing is the best of three runs. The repair fixture contains one building 30 cm into the ground inside the changed region.

Printed values:

```text
command: python scripts/benchmark_dependency.py
python: 3.11.8
machine: Windows-10-10.0.26300-SP0 (Intel64 Family 6 Model 186 Stepping 2, GenuineIntel)
area_cm: 4096x4096; changed_region_cm: 300x300; query_loops: 200; timing: best of three
500 objects: linear_candidates=1, grid_candidates=1, linear_best_seconds=1.097076000, grid_best_seconds=0.812139300, candidate_sets_equal=True
2000 objects: linear_candidates=12, grid_candidates=12, linear_best_seconds=3.973011900, grid_best_seconds=3.325565600, candidate_sets_equal=True
5000 objects: linear_candidates=27, grid_candidates=27, linear_best_seconds=9.924275700, grid_best_seconds=5.444928300, candidate_sets_equal=True
500 objects repair: repaired_objects=1, repair_best_seconds=0.021366500
5000 objects repair: repaired_objects=1, repair_best_seconds=0.246016200
```

## Limits

- The two-operation comparison is the candidate selection.
- The repair timing covers one batch.
- No speed-up is claimed beyond the printed numbers.

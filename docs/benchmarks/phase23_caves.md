# Phase 23 cave local computation benchmark

Command: `python scripts/benchmark_caves.py`

Machine note: Windows 10.0.26300-SP0, Python 3.11.8. The benchmark uses a 1025 by 1025 grid and five repeats in the script. The one-cave case completed before the multi-cave reference workload was stopped because the full pure-Python scan was too slow for this run.

Printed completed values:

```text
caves=1
old_full_median_seconds=17.032763199997135
old_full_best_seconds=14.500071499991463
old_full_evaluated_cells=1050625
bounded_median_seconds=0.348581500002183
bounded_best_seconds=0.31448340001225006
bounded_evaluated_cells=18
surface_lists_equal=True
```

Limits: the 5- and 20-cave five-repeat rows were not completed in this run, so no speed or equality claim is made for those rows. The benchmark is retained for a longer-running measurement environment. The bounded counters count cave/cell evaluations, while the full count is grid cells multiplied by cave count.

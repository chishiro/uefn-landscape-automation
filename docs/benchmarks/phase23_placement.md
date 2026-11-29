# Phase 23 placement spacing benchmark

Printed output from `python -u scripts/benchmark_placement.py`:

```text
machine: Windows-10-10.0.26300-SP0
python: 3.11.8
seed: 2301; area: 4096 x 4096; repeats: 5; min_spacing_cm: 1
requested=500 accepted=500
linear_median_seconds=0.053229800003464334
linear_best_seconds=0.044865400006528944
grid_median_seconds=0.017675300012342632
grid_best_seconds=0.014275099994847551
requested=2000 accepted=2000
linear_median_seconds=0.43198939999274444
linear_best_seconds=0.3138788000069326
grid_median_seconds=0.0859778999874834
grid_best_seconds=0.0722276000014972
requested=5000 accepted=5000
linear_median_seconds=2.481417999995756
linear_best_seconds=2.295886599997175
grid_median_seconds=0.20799030001217034
grid_best_seconds=0.1979228999989573
```

Machine note: Windows-10-10.0.26300-SP0, Python 3.11.8. The fixture is synthetic and uses a 1 cm frame-resolution fake ground over a 4096 × 4096 cm area. The fixed seed is 2301 and each case was repeated five times. This is an offline placement-spacing measurement, not a UEFN runtime measurement. It does not measure editor import, rendering, collision meshes, or real landscape queries.

The grid uses 3 × 3 neighbouring cells and is selected after 200 placed objects; smaller placements retain the linear path. The benchmark measures the old linear spacing check and the grid check through `place_objects`; accepted outputs were equal for every case.

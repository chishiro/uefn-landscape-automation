# Phase 20 spatial grid benchmark

Command: `python scripts/benchmark_spatial_grid.py`

Machine: `Windows-10-10.0.26300-SP0` (from `platform.platform()`)

Each number is the best of three runs for 200 bounds queries followed by 200 nearest-object queries. The grid accelerates both `get_objects_in_bounds` and nearest-object lookup for the indexed path. The combined timings below do not isolate either operation.

| objects | linear seconds | grid seconds |
|---:|---:|---:|
| 500 | 2.483546800009208 | 0.12124849999963772 |
| 2000 | 10.9743032999977 | 0.39100499999767635 |
| 5000 | 25.463489900008426 | 0.9074928000045475 |

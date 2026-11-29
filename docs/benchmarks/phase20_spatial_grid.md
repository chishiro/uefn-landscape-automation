# Phase 20 spatial grid benchmark

Command: `python scripts/benchmark_spatial_grid.py`

Machine: `Windows-10-10.0.26300-SP0` (from `platform.platform()`)

Each number is the best of three runs for 200 bounds queries followed by 200 nearest-object queries. The grid accelerates `get_objects_in_bounds`; `find_nearest_object` still scans all objects through the same helper, so these timings are not an indexed nearest search.

| objects | linear seconds | grid seconds |
|---:|---:|---:|
| 500 | 0.5144539000029908 | 0.021343600004911423 |
| 2000 | 2.071717399987392 | 0.10244840000814293 |
| 5000 | 5.039079499998479 | 0.2933099000074435 |

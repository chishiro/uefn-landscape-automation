# Terrain generation benchmark

Measured with one run per size using `time.perf_counter` on `Windows-10-10.0.26300-SP0` (Python 3.11.8).

Exact commands:

```text
python -u -c 'import sys,time,platform; sys.path.insert(0,"src"); from terrain_generator import generate_heightmap; print(platform.platform(),flush=True); start=time.perf_counter(); generate_heightmap(512,512,123,"mountains"); print(round(time.perf_counter()-start,3),flush=True)'
python -u -c 'import sys,time,platform; sys.path.insert(0,"src"); from terrain_generator import generate_heightmap; print(platform.platform(),flush=True); start=time.perf_counter(); generate_heightmap(1024,1024,123,"mountains"); print(round(time.perf_counter()-start,3),flush=True)'
```

| Map | Time |
| --- | ---: |
| 512 x 512 | 32.583 s |
| 1024 x 1024 | 63.460 s |

These are pure-Python timings and are not UEFN runtime measurements.

The Phase 2 terrain types seabed, coast, cliffs, desert, snow, volcano and
archipelago were not timed at 512 x 512 in this increment.

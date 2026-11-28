# Phase 12 baseline

Measured before the Phase 12 changes with one run per case using `time.perf_counter` and `tracemalloc`. The land mask was a disc of land in water (`radius = size * 0.3`, centred at `(size - 1) / 2`), and terrain used `generate_heightmap(size, size, 123, "mountains")`. Each measurement had a 600-second timeout.

Exact command:

```text
@'\nimport sys,time,tracemalloc,math\nsys.path.insert(0,'src')\nfrom shore_distance import euclidean_distance_to_land\nfrom terrain_generator import generate_heightmap\nfor n in (512,1024):\n land=[]; radius=n*.3; center=(n-1)/2\n for y in range(n): land.append([((x-center)**2+(y-center)**2<=radius**2) for x in range(n)])\n tracemalloc.start(); t=time.perf_counter(); euclidean_distance_to_land(land,1.,1.); dt=time.perf_counter()-t; _,p=tracemalloc.get_traced_memory(); tracemalloc.stop(); print(f'shore_{n}|{dt:.6f}|{p}',flush=True)\nfor n in (512,1024):\n tracemalloc.start(); t=time.perf_counter(); generate_heightmap(n,n,123,'mountains'); dt=time.perf_counter()-t; _,p=tracemalloc.get_traced_memory(); tracemalloc.stop(); print(f'terrain_{n}|{dt:.6f}|{p}',flush=True)\n'@ | python -u -
```

| Case | Seconds | Peak bytes | Result |
| --- | ---: | ---: | --- |
| shore 512 x 512 | 33.197320 | 14396368 | completed |
| shore 1024 x 1024 | >600 | not recorded | timed out |
| terrain 512 x 512 | not recorded | not recorded | measurement process was stopped while the 1024 shore case was still running |
| terrain 1024 x 1024 | not recorded | not recorded | measurement process was stopped while the 1024 shore case was still running |

Python: 3.11.8. NumPy: not importable.

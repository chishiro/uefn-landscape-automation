# Thermal erosion benchmark

Python 3.11.8, 129 x 129 `mountains`, seed 8, `cell_size_cm=100`, `talus_deg=20`, `rate=0.2`.

Exact command:

```text
python -c "from src.terrain_generator import generate_heightmap as g; from src.erosion import thermal_erosion as e; import time; s=g(129,129,8,'mountains'); f=lambda a:max(abs(a[r][c]-a[r+dr][c+dc])/100 for r in range(129) for c in range(129) for dr,dc in ((0,1),(1,0),(1,1),(-1,1)) if 0<=r+dr<129 and 0<=c+dc<129); print('sum_before',sum(map(sum,s)),'slope_before',f(s)); [(lambda i,t,a:print(i,'wall_s',time.perf_counter()-t,'slope',f(a),'sum_after',sum(map(sum,a))))(i,time.perf_counter(),e(s,100,20,i,.2)) for i in (0,10,50)]"
```

| iterations | wall time (s) | maximum neighbour slope (sample-units / 100 cm) | sum after |
|---:|---:|---:|---:|
| 0 | 0.001448 | 21.06 | 551444619 |
| 10 | 2.444525 | 13.85 | 551444709 |
| 50 | 12.946940 | 9.99 | 551445107 |

The source total was `551444619`; differences are 0, 90, and 488 samples, within the requested rounding-scale tolerance for 16641 cells. Measurements are machine-dependent.

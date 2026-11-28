# Cave smoothing measurement

Command used:

```text
python scripts/measure_cave_smoothing.py
```

The input is a 64 by 32 by 32 cell grid at 10 cm per cell, containing one
capsule of radius 60 cm along x. Measurements were taken once on the local
machine.

| Iterations | Vertices | Faces | Signed volume (cm³) | Boundary edges | Wall time (s) | Volume change |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 3298 | 6592 | -7168000.000000 | 0 | 0.016298800 | 0.000000% |
| 5 | 3298 | 6592 | -7183780.273888 | 0 | 0.114380300 | 0.220149% |
| 20 | 3298 | 6592 | -7223511.886452 | 0 | 0.440727100 | 0.774440% |
| 50 | 3298 | 6592 | -7305731.142767 | 0 | 1.102585600 | 1.921472% |

The smoothed surface is not claimed to be accurate to the analytic capsule.
The measured volume change shows how much the topology-preserving smoothing
changes the voxel-boundary volume; here it grows by 1.921472% after 50
iterations.

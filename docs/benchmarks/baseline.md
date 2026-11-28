# Stage 1 baseline benchmark

| Size | Generate seconds | Generate peak MB | Output MB | Validate seconds | Status |
| ---: | ---: | ---: | ---: | ---: | --- |
| 512 | 31.979 | 34.872 | 0.101 | 0.910 | ok |
| 1024 | 133.195 | 139.461 | 0.184 | 3.109 | ok |
| 2048 | 620.849 | 558.092 | 0.411 | 10.782 | ok |

## Notes

- Environment: Python 3.11.8 on Windows-10-10.0.26300-SP0; Intel64 Family 6 Model 186 Stepping 2, GenuineIntel. Total memory was not available through the standard library probe.
- Command: `python scripts/benchmark_baseline.py --output docs/benchmarks/baseline.json`
- These are single-run measurements on this machine. Peak memory is Python allocation peak from `tracemalloc`; output MB is decimal bytes divided by 1,000,000.

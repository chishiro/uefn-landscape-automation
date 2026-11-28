# Phase 12 benchmark

One run per case with `time.perf_counter` and `tracemalloc`, using the same command and synthetic inputs as [phase12_baseline.md](phase12_baseline.md). Each case had a 600-second timeout. NumPy was not importable, so only the pure-Python path was measured.

| Case | Before seconds | After seconds | Before peak bytes | After peak bytes | Speed-up |
| --- | ---: | ---: | ---: | ---: | ---: |
| shore 512 x 512 | 33.197320 | 26.012773 | 14396368 | 14380872 | 1.276x |
| shore 1024 x 1024 | timed out at 600 s | 129.309548 | not recorded | 57259868 | >4.64x |
| terrain 512 x 512 | not recorded | 348.738645 | not recorded | 10547400 | not calculated |
| terrain 1024 x 1024 | not recorded | timed out at 600 s | not recorded | not recorded | not calculated |

The distance-transform optimization helped materially and was kept. Terrain invariant hoisting preserved the fixed outputs; a before/after timing ratio could not be calculated because the pre-change terrain measurements were not completed before the 600-second run was stopped.

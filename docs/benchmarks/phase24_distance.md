# Phase 24 distance benchmark

Measured with:

```text
python scripts/benchmark_phase24_distance.py
```

Python: 3.11.8. Machine note: local Windows development workstation; exact hardware details were not captured.

The following values are measured in two runs (`time.perf_counter`; peak memory from `tracemalloc`):

```text
257x257 reference_seconds=1.290843700 / 1.633427800 reference_peak_bytes=4284452 optimized_seconds=1.275850000 / 1.529938800 optimized_peak_bytes=4259236
513x513 reference_seconds=6.685675300 / 8.062725900 reference_peak_bytes=16958876 optimized_seconds=8.539486700 / 7.513798700 optimized_peak_bytes=16921800
```

The optimized version is equal in result (exact reference equality) and not measurably faster on this machine; the difference between runs is larger than any gain.

External reference only, not verified here: at 513x513, SciPy reported 0.1821 s pure Python and 0.0180 s SciPy, about 37 times smaller than the measured pure-Python reference here (6.7–8.1 s). The cause is unknown and was not investigated in this phase; no SciPy speedup is claimed.

NumPy and SciPy backends are not installed and not verified. Stage D (vectorization) is not started; a follow-up is needed to find a real speedup.

# Phase 24 CI benchmarks

The Phase 24 benchmark step records NumPy and SciPy timings in the GitHub Actions
job log. These are measured on shared GitHub runners, not on the hardware used
for the reference measurements, so they must be labelled **CI-measured**.

They are not a speedup claim unless the job log contains NumPy/SciPy benchmark
lines with numeric timing values. The benchmark step records measurements and
does not gate the build on timing.

# Phase 33 integrated measurement

Command: `python scripts/benchmark_phase33_integrated.py --sizes 33 65 --repeats 1`

Fixed synthetic fixtures: `examples/templates/mountain.json` (seed 3301) and
`examples/templates/forest.json` (seed 3302). Python 3.11.8, backend `python`,
one warm-up per mode, one measured repeat. This is an offline measurement, not
UEFN runtime or real-machine verification. Subprocess peak memory and tokens
were not measured.

## Measured on this machine (local, one run, not CI)

```text
label|fixture|size|mode|metric|value
measured|mountain|33|in-process|wall_seconds_best_of_1|3.222735100
measured|mountain|33|in-process|peak_memory_bytes_tracemalloc|360813
measured|mountain|33|in-process|numeric_agreement_max_abs_difference|0
measured|mountain|33|in-process|operation_count_pipeline_steps|7
measured|mountain|33|in-process|output_bytes_pipeline_json|828
proxy|mountain|33|in-process|token_count|not measured
measured|mountain|33|cli|wall_seconds_best_of_1|2.514905000
proxy|mountain|33|cli|peak_memory|not measured
measured|mountain|33|cli|numeric_agreement_max_abs_difference|0
measured|mountain|33|cli|operation_count_cli_invocations|1
measured|mountain|33|cli|output_bytes_cli_stdout|497
proxy|mountain|33|cli|token_count|not measured
measured|mountain|65|in-process|wall_seconds_best_of_1|11.882600600
measured|mountain|65|in-process|peak_memory_bytes_tracemalloc|1329246
measured|mountain|65|in-process|numeric_agreement_max_abs_difference|0
measured|mountain|65|in-process|operation_count_pipeline_steps|7
measured|mountain|65|in-process|output_bytes_pipeline_json|828
proxy|mountain|65|in-process|token_count|not measured
measured|mountain|65|cli|wall_seconds_best_of_1|3.554364700
proxy|mountain|65|cli|peak_memory|not measured
measured|mountain|65|cli|numeric_agreement_max_abs_difference|0
measured|mountain|65|cli|operation_count_cli_invocations|1
measured|mountain|65|cli|output_bytes_cli_stdout|497
proxy|mountain|65|cli|token_count|not measured
measured|forest|33|in-process|wall_seconds_best_of_1|2.785984400
measured|forest|33|in-process|peak_memory_bytes_tracemalloc|360175
measured|forest|33|in-process|numeric_agreement_max_abs_difference|0
measured|forest|33|in-process|operation_count_pipeline_steps|7
measured|forest|33|in-process|output_bytes_pipeline_json|828
proxy|forest|33|in-process|token_count|not measured
measured|forest|33|cli|wall_seconds_best_of_1|2.369087100
proxy|forest|33|cli|peak_memory|not measured
measured|forest|33|cli|numeric_agreement_max_abs_difference|0
measured|forest|33|cli|operation_count_cli_invocations|1
measured|forest|33|cli|output_bytes_cli_stdout|497
proxy|forest|33|cli|token_count|not measured
measured|forest|65|in-process|wall_seconds_best_of_1|8.881838600
measured|forest|65|in-process|peak_memory_bytes_tracemalloc|1328428
measured|forest|65|in-process|numeric_agreement_max_abs_difference|0
measured|forest|65|in-process|operation_count_pipeline_steps|7
measured|forest|65|in-process|output_bytes_pipeline_json|828
proxy|forest|65|in-process|token_count|not measured
measured|forest|65|cli|wall_seconds_best_of_1|3.648340600
proxy|forest|65|cli|peak_memory|not measured
measured|forest|65|cli|numeric_agreement_max_abs_difference|0
measured|forest|65|cli|operation_count_cli_invocations|1
measured|forest|65|cli|output_bytes_cli_stdout|497
proxy|forest|65|cli|token_count|not measured
```

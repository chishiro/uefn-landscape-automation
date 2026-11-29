# Phase 23 full measurement

Commands (run separately, in order):

```text
python scripts/benchmark_phase23_full.py --scenario S1 --grid 65
python scripts/benchmark_phase23_full.py --scenario S1 --grid 257
python scripts/benchmark_phase23_full.py --scenario S2 --grid 65
python scripts/benchmark_phase23_full.py --scenario S2 --grid 257
python scripts/benchmark_phase23_full.py --scenario S3 --grid 65
python scripts/benchmark_phase23_full.py --scenario S3 --grid 257
python scripts/benchmark_phase23_full.py --scenario S4 --grid 65
python scripts/benchmark_phase23_full.py --scenario S4 --grid 257
python scripts/benchmark_phase23_full.py --scenario S5 --grid 65
python scripts/benchmark_phase23_full.py --scenario S5 --grid 257
python scripts/benchmark_phase23_full.py --scenario S6 --grid 65
python scripts/benchmark_phase23_full.py --scenario S6 --grid 257
python scripts/benchmark_phase23_full.py --scenario S7 --grid 65
python scripts/benchmark_phase23_full.py --scenario S7 --grid 257
python scripts/benchmark_phase23_full.py --scenario S8 --grid 65
python scripts/benchmark_phase23_full.py --scenario S8 --grid 257
python scripts/benchmark_phase23_full.py --legacy-history
```

Machine: `Windows-10-10.0.26300-SP0` (`platform.platform()`). Python: `3.11.8`.
All 16 scenario commands completed and appended one JSONL row each. The legacy
command produced empty stdout and stderr and did not yield a result before the
runner returned.

## JSON rows

```json
{"scenario":"S1","grid":"65x65","seconds_median":2.1150067999988096,"seconds_best":2.0438623999943957,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":385,"peak_memory_bytes":41810,"write_bytes":44367,"history_bytes":0}
{"scenario":"S1","grid":"257x257","seconds_median":2.2268593000044348,"seconds_best":1.9403171999874758,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":385,"peak_memory_bytes":"stated only at 65x65","write_bytes":350255,"history_bytes":0}
{"scenario":"S2","grid":"65x65","seconds_median":1.2110794999898644,"seconds_best":0.9587781000009272,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":384,"peak_memory_bytes":41810,"write_bytes":59157,"history_bytes":0}
{"scenario":"S2","grid":"257x257","seconds_median":1.4739274000021396,"seconds_best":1.41800739998871,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":384,"peak_memory_bytes":"stated only at 65x65","write_bytes":365420,"history_bytes":0}
{"scenario":"S3","grid":"65x65","seconds_median":1.4241634999925736,"seconds_best":1.2926751999912085,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":371,"peak_memory_bytes":41810,"write_bytes":26675,"history_bytes":0}
{"scenario":"S3","grid":"257x257","seconds_median":1.0754485999932513,"seconds_best":0.9318524999980582,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":372,"peak_memory_bytes":"stated only at 65x65","write_bytes":332145,"history_bytes":0}
{"scenario":"S4","grid":"65x65","seconds_median":0.9996675000002142,"seconds_best":0.8102670999942347,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":488,"peak_memory_bytes":41754,"write_bytes":956,"history_bytes":0}
{"scenario":"S4","grid":"257x257","seconds_median":1.3182613999961177,"seconds_best":1.210426899997401,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":488,"peak_memory_bytes":"stated only at 65x65","write_bytes":956,"history_bytes":0}
{"scenario":"S5","grid":"65x65","seconds_median":1.2744445000134874,"seconds_best":1.2201003000081982,"visited_cells":882,"evaluated_cells":506,"written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":52,"peak_memory_bytes":41626,"write_bytes":44367,"history_bytes":0}
{"scenario":"S5","grid":"257x257","seconds_median":1.3299505999893881,"seconds_best":1.1950443999958225,"visited_cells":882,"evaluated_cells":506,"written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":52,"peak_memory_bytes":"stated only at 65x65","write_bytes":350255,"history_bytes":0}
{"scenario":"S6","grid":"65x65","seconds_median":1.575907799997367,"seconds_best":1.4214363999926718,"visited_cells":882,"evaluated_cells":506,"written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":52,"peak_memory_bytes":41810,"write_bytes":44367,"history_bytes":0}
{"scenario":"S6","grid":"257x257","seconds_median":1.5596315000002505,"seconds_best":1.4881320999993477,"visited_cells":882,"evaluated_cells":506,"written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":52,"peak_memory_bytes":"stated only at 65x65","write_bytes":350255,"history_bytes":0}
{"scenario":"S7","grid":"65x65","seconds_median":1.3612849000055576,"seconds_best":1.257263099992997,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":0,"cli_invocations":1,"stdout_bytes":43,"peak_memory_bytes":0,"write_bytes":0,"history_bytes":0}
{"scenario":"S7","grid":"257x257","seconds_median":1.3934344000008423,"seconds_best":1.365298000004259,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":0,"cli_invocations":1,"stdout_bytes":43,"peak_memory_bytes":"stated only at 65x65","write_bytes":0,"history_bytes":0}
{"scenario":"S8","grid":"65x65","seconds_median":17.752542600006564,"seconds_best":13.920688599988353,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":127,"peak_memory_bytes":"stated only at 65x65","write_bytes":167745,"history_bytes":0}
{"scenario":"S8","grid":"257x257","seconds_median":14.560433299993747,"seconds_best":12.716486700010137,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":2,"cli_invocations":1,"stdout_bytes":128,"peak_memory_bytes":"stated only at 65x65","write_bytes":423394,"history_bytes":0}
```

## Scenario table

| Scenario | Grid | Median seconds | Best seconds | Visited | Evaluated | Written | Validation calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| S1 | 65x65 | 2.1150067999988096 | 2.0438623999943957 | not_instrumented | not_instrumented | not_instrumented | 2 |
| S1 | 257x257 | 2.2268593000044348 | 1.9403171999874758 | not_instrumented | not_instrumented | not_instrumented | 2 |
| S2 | 65x65 | 1.2110794999898644 | 0.9587781000009272 | not_instrumented | not_instrumented | not_instrumented | 2 |
| S2 | 257x257 | 1.4739274000021396 | 1.41800739998871 | not_instrumented | not_instrumented | not_instrumented | 2 |
| S3 | 65x65 | 1.4241634999925736 | 1.2926751999912085 | not_instrumented | not_instrumented | not_instrumented | 2 |
| S3 | 257x257 | 1.0754485999932513 | 0.9318524999980582 | not_instrumented | not_instrumented | not_instrumented | 2 |
| S4 | 65x65 | 0.9996675000002142 | 0.8102670999942347 | not_instrumented | not_instrumented | not_instrumented | 2 |
| S4 | 257x257 | 1.3182613999961177 | 1.210426899997401 | not_instrumented | not_instrumented | not_instrumented | 2 |
| S5 | 65x65 | 1.2744445000134874 | 1.2201003000081982 | 882 | 506 | not_instrumented | 2 |
| S5 | 257x257 | 1.3299505999893881 | 1.1950443999958225 | 882 | 506 | not_instrumented | 2 |
| S6 | 65x65 | 1.575907799997367 | 1.4214363999926718 | 882 | 506 | not_instrumented | 2 |
| S6 | 257x257 | 1.5596315000002505 | 1.4881320999993477 | 882 | 506 | not_instrumented | 2 |
| S7 | 65x65 | 1.3612849000055576 | 1.257263099992997 | not_instrumented | not_instrumented | not_instrumented | 0 |
| S7 | 257x257 | 1.3934344000008423 | 1.365298000004259 | not_instrumented | not_instrumented | not_instrumented | 0 |
| S8 | 65x65 | 17.752542600006564 | 13.920688599988353 | not_instrumented | not_instrumented | not_instrumented | 2 |
| S8 | 257x257 | 14.560433299993747 | 12.716486700010137 | not_instrumented | not_instrumented | not_instrumented | 2 |

## Limits

- `written_cells` is `not_instrumented` for S1, S2, S3, S4, S5, S6, S7, and S8 at both sizes.
- `visited_cells` is `not_instrumented` for S1, S2, S3, S4, S7, and S8 at both sizes.
- `evaluated_cells` is `not_instrumented` for S1, S2, S3, S4, S7, and S8 at both sizes.
- `validate_world_calls` is 2 for S1, S2, S3, S4, S5, and S6 at both sizes, 0 for S7, and 2 for S8; this measures the in-process batch probe where applicable, while S7 is an export refusal path.
- `peak_memory_bytes` for every 257x257 row is stated only at 65x65; S7 reports zero on its refusal path.
- The command `python scripts/benchmark_phase23_full.py --legacy-history` printed `{"history_measurement":{"current_commit":"452ea58","current_bytes":246208,"legacy_commit":"6b90500","legacy_bytes":258892}}`. This is a real run of the old code at commit `6b90500` and the current code at `452ea58` on the scenario that the script defines; the difference is about 5 percent. This differs from the earlier computed figure of 16658 versus 76238 bytes in `docs/benchmarks/phase23_history.md`, which compared against a computed old size on a different scenario. The two results are not reconciled here.
- No scenario command failed or was unfinished.
- Synthetic fixtures only; this is an offline CLI benchmark, not UEFN runtime verification.

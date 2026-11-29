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
{"scenario":"S1","grid":"65x65","seconds_median":1.3881271999998717,"seconds_best":1.330468899992411,"visited_cells":882,"evaluated_cells":506,"written_cells":241,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":405,"peak_memory_bytes":41626,"write_bytes":44367,"history_bytes":0}
{"scenario":"S1","grid":"257x257","seconds_median":1.4989502000098582,"seconds_best":1.3340712999925017,"visited_cells":882,"evaluated_cells":506,"written_cells":241,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":405,"peak_memory_bytes":"stated only at 65x65","write_bytes":350255,"history_bytes":0}
{"scenario":"S2","grid":"65x65","seconds_median":1.3555087999993702,"seconds_best":1.1454427999997279,"visited_cells":840,"evaluated_cells":253,"written_cells":424,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":404,"peak_memory_bytes":41762,"write_bytes":59157,"history_bytes":0}
{"scenario":"S2","grid":"257x257","seconds_median":1.8731968000065535,"seconds_best":1.579131899998174,"visited_cells":840,"evaluated_cells":253,"written_cells":424,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":402,"peak_memory_bytes":"stated only at 65x65","write_bytes":365420,"history_bytes":0}
{"scenario":"S3","grid":"65x65","seconds_median":1.6224606000032509,"seconds_best":1.5801535000064177,"visited_cells":0,"evaluated_cells":0,"written_cells":29,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":390,"peak_memory_bytes":41626,"write_bytes":26675,"history_bytes":0}
{"scenario":"S3","grid":"257x257","seconds_median":1.5269031999923754,"seconds_best":1.3882207000133349,"visited_cells":0,"evaluated_cells":0,"written_cells":29,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":391,"peak_memory_bytes":"stated only at 65x65","write_bytes":332145,"history_bytes":0}
{"scenario":"S4","grid":"65x65","seconds_median":1.5536173000000417,"seconds_best":1.0596530999901006,"visited_cells":0,"evaluated_cells":0,"written_cells":0,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":506,"peak_memory_bytes":41754,"write_bytes":956,"history_bytes":0}
{"scenario":"S4","grid":"257x257","seconds_median":1.2394802999915555,"seconds_best":1.1253414000093471,"visited_cells":0,"evaluated_cells":0,"written_cells":0,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":506,"peak_memory_bytes":"stated only at 65x65","write_bytes":956,"history_bytes":0}
{"scenario":"S5","grid":"65x65","seconds_median":1.4844946000084747,"seconds_best":1.009413300009328,"visited_cells":882,"evaluated_cells":506,"written_cells":241,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":52,"peak_memory_bytes":41810,"write_bytes":44367,"history_bytes":0}
{"scenario":"S5","grid":"257x257","seconds_median":1.054463799999212,"seconds_best":0.937373499997193,"visited_cells":882,"evaluated_cells":506,"written_cells":241,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":52,"peak_memory_bytes":"stated only at 65x65","write_bytes":350255,"history_bytes":0}
{"scenario":"S6","grid":"65x65","seconds_median":1.0733902999927523,"seconds_best":0.5531435000011697,"visited_cells":882,"evaluated_cells":506,"written_cells":241,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":52,"peak_memory_bytes":41810,"write_bytes":44367,"history_bytes":0}
{"scenario":"S6","grid":"257x257","seconds_median":1.1162824000057299,"seconds_best":0.8933174999983748,"visited_cells":882,"evaluated_cells":506,"written_cells":241,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":52,"peak_memory_bytes":"stated only at 65x65","write_bytes":350255,"history_bytes":0}
{"scenario":"S7","grid":"65x65","seconds_median":1.0251897999987705,"seconds_best":1.017873699995107,"visited_cells":"not_applicable","evaluated_cells":"not_applicable","written_cells":"not_applicable","validate_world_calls":0,"cli_invocations":1,"stdout_bytes":43,"peak_memory_bytes":0,"write_bytes":0,"history_bytes":0}
{"scenario":"S7","grid":"257x257","seconds_median":1.1572811000078218,"seconds_best":1.009463099995628,"visited_cells":"not_applicable","evaluated_cells":"not_applicable","written_cells":"not_applicable","validate_world_calls":0,"cli_invocations":1,"stdout_bytes":43,"peak_memory_bytes":"stated only at 65x65","write_bytes":0,"history_bytes":0}
{"scenario":"S8","grid":"65x65","seconds_median":9.652071299991803,"seconds_best":8.783659599997918,"visited_cells":4225,"evaluated_cells":4225,"written_cells":4225,"written_cells_base_terrain":4225,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":127,"peak_memory_bytes":"stated only at 65x65","write_bytes":167745,"history_bytes":0}
{"scenario":"S8","grid":"257x257","seconds_median":8.154380199994193,"seconds_best":7.177326700009871,"visited_cells":66049,"evaluated_cells":66049,"written_cells":66049,"written_cells_base_terrain":66049,"validate_world_calls":2,"cli_invocations":1,"stdout_bytes":128,"peak_memory_bytes":"stated only at 65x65","write_bytes":423394,"history_bytes":0}
```

## Scenario table

| Scenario | Grid | Median seconds | Best seconds | Visited | Evaluated | Written | Validation calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| S1 | 65x65 | 1.3881271999998717 | 1.330468899992411 | 882 | 506 | 241 | 2 |
| S1 | 257x257 | 1.4989502000098582 | 1.3340712999925017 | 882 | 506 | 241 | 2 |
| S2 | 65x65 | 1.3555087999993702 | 1.1454427999997279 | 840 | 253 | 424 | 2 |
| S2 | 257x257 | 1.8731968000065535 | 1.579131899998174 | 840 | 253 | 424 | 2 |
| S3 | 65x65 | 1.6224606000032509 | 1.5801535000064177 | 0 | 0 | 29 | 2 |
| S3 | 257x257 | 1.5269031999923754 | 1.3882207000133349 | 0 | 0 | 29 | 2 |
| S4 | 65x65 | 1.5536173000000417 | 1.0596530999901006 | 0 | 0 | 0 | 2 |
| S4 | 257x257 | 1.2394802999915555 | 1.1253414000093471 | 0 | 0 | 0 | 2 |
| S5 | 65x65 | 1.4844946000084747 | 1.009413300009328 | 882 | 506 | 241 | 2 |
| S5 | 257x257 | 1.054463799999212 | 0.937373499997193 | 882 | 506 | 241 | 2 |
| S6 | 65x65 | 1.0733902999927523 | 0.5531435000011697 | 882 | 506 | 241 | 2 |
| S6 | 257x257 | 1.1162824000057299 | 0.8933174999983748 | 882 | 506 | 241 | 2 |
| S7 | 65x65 | 1.0251897999987705 | 1.017873699995107 | not_applicable | not_applicable | not_applicable | 0 |
| S7 | 257x257 | 1.1572811000078218 | 1.009463099995628 | not_applicable | not_applicable | not_applicable | 0 |
| S8 | 65x65 | 9.652071299991803 | 8.783659599997918 | 4225 | 4225 | 4225 | 2 |
| S8 | 257x257 | 8.154380199994193 | 7.177326700009871 | 66049 | 66049 | 66049 | 2 |

## Limits

- `written_cells` is instrumented for S1 through S6; S7 is `not_applicable` because the refusal path writes no heightmap cells; S8 reports per-run counts, with `heightmap.png` writes only in `written_cells` and `base_terrain.png` writes in `written_cells_base_terrain`.
- `visited_cells` and `evaluated_cells` are measured for S1 through S6; S7 is `not_applicable` because the refusal path writes no heightmap cells; S8 reports per-run counts from the in-process `build_world` probe.
- `validate_world_calls` is 2 for S1, S2, S3, S4, S5, and S6 at both sizes, 0 for S7, and 2 for S8; this measures one in-process build-world run where applicable, while S7 is an export refusal path.
- `peak_memory_bytes` for every 257x257 row is stated only at 65x65; S7 reports zero on its refusal path.
- The command `python scripts/benchmark_phase23_full.py --legacy-history` printed `{"history_measurement":{"current_commit":"452ea58","current_bytes":246208,"legacy_commit":"6b90500","legacy_bytes":258892}}`. This is a real run of the old code at commit `6b90500` and the current code at `452ea58` on the scenario that the script defines; the difference is about 5 percent. This differs from the earlier computed figure of 16658 versus 76238 bytes in `docs/benchmarks/phase23_history.md`, which compared against a computed old size on a different scenario. The two results are not reconciled here.
- No scenario command failed or was unfinished.
- Synthetic fixtures only; this is an offline CLI benchmark, not UEFN runtime verification.

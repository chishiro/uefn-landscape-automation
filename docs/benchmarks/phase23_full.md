# Phase 23 full measurement

Command:

```text
python scripts/benchmark_phase23_full.py
```

Machine: `Windows-10-10.0.26300-SP0` (`platform.platform()`).

## Printed output

```text
{"scenario":"S1","grid":"65x65","seconds_median":0.9247842000040691,"seconds_best":0.7283117000042694,"visited_cells":882,"evaluated_cells":506,"written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":385,"peak_memory_bytes":41522,"write_bytes":44367,"history_bytes":0}
{"scenario":"S1","grid":"257x257","seconds_median":0.8456804000015836,"seconds_best":0.800235500006238,"visited_cells":882,"evaluated_cells":506,"written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":385,"peak_memory_bytes":"stated only at 65x65","write_bytes":350255,"history_bytes":0}
{"scenario":"S2","grid":"65x65","seconds_median":1.0760453999973834,"seconds_best":1.0305963000137126,"visited_cells":840,"evaluated_cells":253,"written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":384,"peak_memory_bytes":40621,"write_bytes":59157,"history_bytes":0}
{"scenario":"S2","grid":"257x257","seconds_median":0.5854156999994302,"seconds_best":0.5558388000063132,"visited_cells":840,"evaluated_cells":253,"written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":384,"peak_memory_bytes":"stated only at 65x65","write_bytes":365420,"history_bytes":0}
{"scenario":"S3","grid":"65x65","seconds_median":0.4764108000090346,"seconds_best":0.446912200000952,"visited_cells":0,"evaluated_cells":0,"written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":372,"peak_memory_bytes":40315,"write_bytes":26675,"history_bytes":0}
{"scenario":"S3","grid":"257x257","seconds_median":0.5306910999934189,"seconds_best":0.5032608000037726,"visited_cells":0,"evaluated_cells":0,"written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":372,"peak_memory_bytes":"stated only at 65x65","write_bytes":332145,"history_bytes":0}
{"scenario":"S4","grid":"65x65","seconds_median":0.7652558999980101,"seconds_best":0.6938500000105705,"visited_cells":0,"evaluated_cells":0,"written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":488,"peak_memory_bytes":40421,"write_bytes":956,"history_bytes":0}
{"scenario":"S4","grid":"257x257","seconds_median":0.802510199995595,"seconds_best":0.7221231000003172,"visited_cells":0,"evaluated_cells":0,"written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":488,"peak_memory_bytes":"stated only at 65x65","write_bytes":956,"history_bytes":0}
{"scenario":"S5","grid":"65x65","seconds_median":0.6925259999989066,"seconds_best":0.6593506999925012,"visited_cells":882,"evaluated_cells":506,"written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":52,"peak_memory_bytes":40373,"write_bytes":44367,"history_bytes":0}
{"scenario":"S5","grid":"257x257","seconds_median":0.7448431000084383,"seconds_best":0.6438780999887967,"visited_cells":882,"evaluated_cells":506,"written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":52,"peak_memory_bytes":"stated only at 65x65","write_bytes":350255,"history_bytes":0}
{"scenario":"S6","grid":"65x65","seconds_median":0.7316821999993408,"seconds_best":0.7086114999983693,"visited_cells":882,"evaluated_cells":506,"written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":52,"peak_memory_bytes":40663,"write_bytes":44367,"history_bytes":0}
{"scenario":"S6","grid":"257x257","seconds_median":0.41464790000463836,"seconds_best":0.38613559999794234,"visited_cells":882,"evaluated_cells":506,"written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":52,"peak_memory_bytes":"stated only at 65x65","write_bytes":350255,"history_bytes":0}
{"scenario":"S7","grid":"65x65","seconds_median":0.32249859999865294,"seconds_best":0.28537550001055934,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":43,"peak_memory_bytes":0,"write_bytes":0,"history_bytes":0}
{"scenario":"S7","grid":"257x257","seconds_median":0.3277293999999529,"seconds_best":0.31009030000132043,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":43,"peak_memory_bytes":"stated only at 65x65","write_bytes":0,"history_bytes":0}
{"scenario":"S8","grid":"65x65","seconds_median":2.593539299996337,"seconds_best":2.4549479000124848,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":127,"peak_memory_bytes":"stated only at 65x65","write_bytes":167745,"history_bytes":0}
{"scenario":"S8","grid":"257x257","seconds_median":3.298008000012487,"seconds_best":2.788828500008094,"visited_cells":"not_instrumented","evaluated_cells":"not_instrumented","written_cells":"not_instrumented","validate_world_calls":"not_instrumented","cli_invocations":1,"stdout_bytes":128,"peak_memory_bytes":"stated only at 65x65","write_bytes":423394,"history_bytes":0}
```

## Scenario table

| Scenario | Grid | Median seconds | Best seconds | Visited | Evaluated | Written | Validate calls | CLI | Stdout | Peak memory | Write bytes | History |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| S1 | 65x65 | 0.9247842000040691 | 0.7283117000042694 | 882 | 506 | not_instrumented | not_instrumented | 1 | 385 | 41522 | 44367 | 0 |
| S1 | 257x257 | 0.8456804000015836 | 0.800235500006238 | 882 | 506 | not_instrumented | not_instrumented | 1 | 385 | stated only at 65x65 | 350255 | 0 |
| S2 | 65x65 | 1.0760453999973834 | 1.0305963000137126 | 840 | 253 | not_instrumented | not_instrumented | 1 | 384 | 40621 | 59157 | 0 |
| S2 | 257x257 | 0.5854156999994302 | 0.5558388000063132 | 840 | 253 | not_instrumented | not_instrumented | 1 | 384 | stated only at 65x65 | 365420 | 0 |
| S3 | 65x65 | 0.4764108000090346 | 0.446912200000952 | 0 | 0 | not_instrumented | not_instrumented | 1 | 372 | 40315 | 26675 | 0 |
| S3 | 257x257 | 0.5306910999934189 | 0.5032608000037726 | 0 | 0 | not_instrumented | not_instrumented | 1 | 372 | stated only at 65x65 | 332145 | 0 |
| S4 | 65x65 | 0.7652558999980101 | 0.6938500000105705 | 0 | 0 | not_instrumented | not_instrumented | 1 | 488 | 40421 | 956 | 0 |
| S4 | 257x257 | 0.802510199995595 | 0.7221231000003172 | 0 | 0 | not_instrumented | not_instrumented | 1 | 488 | stated only at 65x65 | 956 | 0 |
| S5 | 65x65 | 0.6925259999989066 | 0.6593506999925012 | 882 | 506 | not_instrumented | not_instrumented | 1 | 52 | 40373 | 44367 | 0 |
| S5 | 257x257 | 0.7448431000084383 | 0.6438780999887967 | 882 | 506 | not_instrumented | not_instrumented | 1 | 52 | stated only at 65x65 | 350255 | 0 |
| S6 | 65x65 | 0.7316821999993408 | 0.7086114999983693 | 882 | 506 | not_instrumented | not_instrumented | 1 | 52 | 40663 | 44367 | 0 |
| S6 | 257x257 | 0.41464790000463836 | 0.38613559999794234 | 882 | 506 | not_instrumented | not_instrumented | 1 | 52 | stated only at 65x65 | 350255 | 0 |
| S7 | 65x65 | 0.32249859999865294 | 0.28537550001055934 | not_instrumented | not_instrumented | not_instrumented | not_instrumented | 1 | 43 | 0 | 0 | 0 |
| S7 | 257x257 | 0.3277293999999529 | 0.31009030000132043 | not_instrumented | not_instrumented | not_instrumented | not_instrumented | 1 | 43 | stated only at 65x65 | 0 | 0 |
| S8 | 65x65 | 2.593539299996337 | 2.4549479000124848 | not_instrumented | not_instrumented | not_instrumented | not_instrumented | 1 | 127 | stated only at 65x65 | 167745 | 0 |
| S8 | 257x257 | 3.298008000012487 | 2.788828500008094 | not_instrumented | not_instrumented | not_instrumented | not_instrumented | 1 | 128 | stated only at 65x65 | 423394 | 0 |

## Limits

- One machine: `Windows-10-10.0.26300-SP0`.
- Synthetic fixtures only; this is an offline CLI benchmark, not UEFN runtime verification.
- `tracemalloc` is measured at 65x65 only.
- `written_cells` and `validate_world_calls` are not instrumented for S1–S4; `validate_world_calls` is not instrumented for S5–S6; `visited_cells`, `evaluated_cells`, `written_cells`, and `validate_world_calls` are not instrumented for S7–S8.
- Peak memory for 257x257 is stated only at 65x65.

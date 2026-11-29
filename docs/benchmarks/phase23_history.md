# Phase 23 history compaction benchmark

Condition: one synthetic 65 by 65 build, after 10 committed object batches. The journal is not included in history.

Printed measurement values:

```text
width=65 height=65 batches=10
history_bytes_after=16658
history_bytes_old_computed=76238
undo_10_best_of_3_seconds=0.679873000
```

The old-format size is the computed value `76238`: the benchmark decoded each compressed entry and serialized the same entries using plain base64. It is not a re-run of the old code. The undo timing is wall-clock time for 10 undos, best of three runs, on this machine. This is an offline synthetic benchmark; it does not measure UEFN editor behavior.

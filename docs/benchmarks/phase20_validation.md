# Phase 20 validation scaling baseline

Command:

```text
python scripts/benchmark_validation.py
```

Machine: `Windows-10-10.0.26300-SP0`

Each timing is the best of three `validate_world` calls. The synthetic flat-ground
world uses objects distributed over a 4096 by 4096 cm area.

```json
{"objects":500,"seconds":0.03969109999889042,"total_violations":0}
{"objects":2000,"seconds":0.3566337999945972,"total_violations":0}
{"objects":5000,"seconds":1.2136483000067528,"total_violations":0}
```

This is a baseline measurement; it does not claim a speed-up.

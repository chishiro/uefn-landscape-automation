# Phase 20 agent output benchmark

The benchmark uses `scripts/benchmark_agent_output.py` and a temporary
synthetic build with a 65 by 65 flat heightmap and 200 objects. Approximate
tokens are `len(text) / 4`, not a tokenizer. Times are the best of three runs.

Machine: `Windows-10-10.0.26300-SP0`

Command: `python scripts/benchmark_agent_output.py`

| Case | Bytes | Approx. tokens | Best seconds (3) |
| --- | ---: | ---: | ---: |
| query get_height (default) | 40 | 10.0 | 0.012441400001989678 |
| query get_objects_in_bounds limit 50 (default) | 3835 | 958.75 | 0.01364099999773316 |
| query get_region_summary (default) | 134 | 33.5 | 0.039729399999487214 |
| query get_height (compact) | 37 | 9.25 | 0.015068799999426119 |
| query get_objects_in_bounds limit 50 (compact) | 3431 | 857.75 | 0.01619100000243634 |
| query get_region_summary (compact) | 123 | 30.75 | 0.04403820000879932 |
| validate-world-edit | 3688 | 922.0 | 0.028173699989565648 |

The compact results are smaller in this run for all three query operations.
This records output size only; it does not claim a general token-saving
percentage or a speed improvement.

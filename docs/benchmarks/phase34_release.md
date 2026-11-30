# Phase 34 release pipeline measurement

The documented sample command was run three times against the synthetic
`examples/templates/mountain.json` configuration:

```text
python src/landscape_tool.py pipeline --config examples/templates/mountain.json --output-dir <temporary-directory>
```

| Run | Seconds |
| --- | ---: |
| 1 | 2.522744 |
| 2 | 1.588940 |
| 3 | 1.661308 |
| Median | 1.661308 |
| Minimum | 1.588940 |
| Maximum | 2.522744 |

- Python: 3.11.8
- Platform: Windows-10-10.0.26300-SP0
- Label: **measured**, local single machine, not a UEFN measurement, not a gate.

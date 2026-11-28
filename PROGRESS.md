# Progress log

Newest entries first. Each entry records what was done, how it was verified, and what is left.

## Current work

- Stage 1: baseline measurement of the existing implementation (complete; all three sizes measured successfully).

## Completed

- Diagnostics: UEFN dimension warnings and orientation details in reports (merged, PR #4).
- Batch processing with comparison reports (merged, PR #4).
- Configuration presets gentle_shelf and steep_shelf with config_source in reports (merged, PR #5).
- Adam7-interlaced 16-bit grayscale PNG input (merged, PR #6).
- Opt-in 8-bit grayscale input via input.allow_8bit_scaling, scaled x257 and recorded in reports (merged, PR #7).

## Open items

- Stage 1 baseline benchmarks.
- Stages 2 to 10 as listed in ROADMAP.md.
- Other input formats (16-bit RGB, indexed PNG, EXR): not started, need a decision on scope.
- UEFN editor integration: no public API; out of scope unless the official API changes.

## Known issues

- The Codex sandbox cannot read the user's GitHub credentials, so PR operations from Codex fail with HTTP 401. Claude's own gh commands work.
- Pure-Python distance transform is the measured bottleneck for large heightmaps: generation increased from 31.979 s at 512² to 620.849 s at 2048², with peak Python allocation increasing from 34.872 MB to 558.092 MB.

## Verification record

- Test suite: 42 passed (after PR #7).

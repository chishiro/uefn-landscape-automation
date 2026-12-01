# UEFN Landscape Automation

Build worlds faster. Edit safely. Use fewer repeated steps.

<img src="docs/images/why-uefn-landscape-automation.png" alt="Concept illustration comparing manual terrain and object work with UEFN Landscape Automation: sinking objects, floating props, and repeated manual fixes on the left; auto grounding, collision detection, auto correction with revalidation, and batch edits on the right." />

Concept illustration, not a UEFN screenshot.

Natural language or JSON instructions are interpreted by an AI agent such as Claude Code or Codex, which calls this tool's CLI or Batch Edit API; failures are reported with an error and the batch is rolled back when automatic correction is not possible.

UEFN Landscape Automation is an open-source, configuration-driven Python CLI and offline Python API for generating, editing, validating, and exporting data around synthetic or user-supplied UEFN Landscape heightmaps. The current heightmap operation is non-destructive `deepen_seabed`; the wider offline world-building modules are available through the CLI/API and are tested without claiming UEFN editor integration.

> **Honesty boundary:** UEFN direct import has not been performed, and in-editor verification is the user's step. The wheel build on Python 3.11 has not been formally verified. NumPy is not used by the default path.

## Planned (see ROADMAP.md)

See [ROADMAP.md](ROADMAP.md).

## Before / after workflow

![Manual workflow versus this tool concept diagram](docs/images/workflow-before-after.svg)

Concept diagram (not measured).

An agent calls existing local algorithms rather than writing new code for each change. The expected benefit is fewer repeated steps, not a measured percentage.

## Spatial Constraint Engine

The offline checks cover penetration, floating, collision/overlap, submersion, slope limits, and protected regions. A bounded correction can repair an allowed violation; an unresolved or protected violation is reported as failure and the transaction is rejected. The cases and regression coverage are documented in [test_constraints.py](tests/test_constraints.py) and [test_correction.py](tests/test_correction.py).

| Check | Outcome |
| --- | --- |
| Ground contact, penetration, floating | snapped to the ground and re-validated; unresolved if the re-check still fails |
| Collision / overlap | reported as a failure; not corrected automatically |
| Slope | reported; flattened only when flattening is explicitly allowed (allow_flatten), otherwise unresolved |
| Submersion | reported |
| Protected region, fixed objects | reported; never moved |

## Measured performance

![Measured performance chart](docs/images/performance-measured.svg)

These are recorded measurements, not UEFN runtime claims. The chart and table use exact values printed in the benchmark files.

| Measurement | Condition | Result | Source |
| --- | --- | --- | --- |
| Spatial index vs linear search | 5,000 objects; 200 bounds plus 200 nearest queries | 25.463489900008426 s vs 0.9074928000045475 s, about 28.1× | [phase20_spatial_grid.md](docs/benchmarks/phase20_spatial_grid.md) |
| World cache vs uncached loading | best-of-three repeated loads | 57.317156699995394 s vs 1.293586800005869 s, about 44.3× | [phase20_world_cache.md](docs/benchmarks/phase20_world_cache.md) |
| Tiled generation | 4,096 × 4,096, one run | 246.93592669999634 s; 24,197,157 bytes | [phase20_4096.md](docs/benchmarks/phase20_4096.md) |
| Compact JSON output | synthetic 65 × 65 world, 200 objects | 37 bytes for compact `get_height`; 3,431 bytes for compact bounds query; 123 bytes for compact summary | [phase20_agent_output.md](docs/benchmarks/phase20_agent_output.md) |
| Batch vs individual edits | one batch vs 10 separate calls | 0.2548007999866968 s / 1 CLI / 285 bytes vs 2.9337439999944763 s / 10 CLI / 2,389 bytes; `validate_world` calls were not instrumented | [phase22_batch_edit.md](docs/benchmarks/phase22_batch_edit.md) |
| Memory | 512 × 512 tiled generation with tracemalloc | peak 3,368,578 bytes; 172.15443809999852 s | [phase12d_tiled.md](docs/benchmarks/phase12d_tiled.md) |

| Spatial grid at 5,000 objects | linear vs grid | 25.463489900008426 s vs 0.9074928000045475 s | [phase20_spatial_grid.md](docs/benchmarks/phase20_spatial_grid.md) |
| World cache | uncached vs cached | 57.317156699995394 s vs 1.293586800005869 s | [phase20_world_cache.md](docs/benchmarks/phase20_world_cache.md) |
| Placement at 5,000 objects | linear vs grid median | 2.481417999995756 s vs 0.20799030001217034 s | [phase23_placement.md](docs/benchmarks/phase23_placement.md) |
| Cave scan | full vs bounded median | 17.032763199997135 s vs 0.348581500002183 s | [phase23_caves.md](docs/benchmarks/phase23_caves.md) |
| Dependency candidates at 5,000 objects | linear vs grid best | 9.924275700 s vs 5.444928300 s | [phase23_dependency.md](docs/benchmarks/phase23_dependency.md) |

Limits: one machine and synthetic fixtures; each row is median or best exactly as stated by its source. The cave multi-cave rows were not completed. No UEFN runtime, import, or editor-speed claim is made.

## Token efficiency

![Token efficiency comparison](docs/images/token-efficiency.svg)

Three measures are separate: JSON output size in bytes is measured in [phase20_agent_output.md](docs/benchmarks/phase20_agent_output.md); CLI invocation count is measured in [phase22_batch_edit.md](docs/benchmarks/phase22_batch_edit.md); LLM token usage is not measured. Fewer repeated CLI calls and compact results are an expected benefit, not a measured token-reduction rate.

## Incremental editing

![Measured full versus changed-region regeneration](docs/images/incremental-measured.svg)

Measured values; source: docs/benchmarks/phase225_regeneration.md.

The current limit is important: feature regeneration is bounded to the affected region, and neighbours outside the edit area are rejected. This is an offline operation; UEFN inspection and import remain human steps.

## Feature regeneration (Phase 22-5)

These are tool output previews from a synthetic build, not UEFN renders. Each PNG is 1024 × 1024 and uses the same extent, camera, hillshade, and shared 2nd–98th-percentile elevation range from the before terrain. The example mountain uses `EXAMPLE_AMOUNT_SAMPLES = 7000`, chosen to make its peak about one third of that full before-terrain elevation range. The difference map is signed: red means raised, blue means lowered, and neutral grey means zero change; the 3 px yellow outline marks the changed region. The old and new feature centres are marked with 9 px crosses whose arms are 3 px thick: dark grey on light terrain and white on dark terrain. The close-up enlarges the changed region with a margin of twice the feature radius using the same colour scale.

| Before | After | Difference | Close-up |
| --- | --- | --- | --- |
| ![Synthetic feature build before a mountain move — tool output on a synthetic build](docs/images/phase225_before.png) | ![Synthetic feature build after a mountain move — tool output on a synthetic build](docs/images/phase225_after.png) | ![Signed tool-output difference on a synthetic build](docs/images/phase225_difference.png) | ![Tool-output close-up of the changed region on a synthetic build](docs/images/phase225_closeup.png) |

Script: `scripts/render_phase225_examples.py`. Reproduce with: `python scripts/render_phase225_examples.py`. Settings are reproducible: terrain seed `22`, preset `mountains`, 1024 × 1024 extent, shared before-terrain percentile range, and the moved `peak` feature target `(900, 700)`. The terrain generator provides no water output for this preset, so no water overlay is drawn.

Measured results: full regeneration `0.2470134000031976` s, local regeneration `0.08665900000778493` s, `840` local cells calculated from the changed-region bounds (not an instrumented operation count) of `263169` total, `2` `validate_world` calls, one batch `1` CLI invocation/`356` stdout bytes versus three separate calls `3`/`1024`, peak memory `431712` bytes at 129 × 129, and batch-result JSON `352` bytes. See [the Phase 22-5 regeneration benchmark](docs/benchmarks/phase225_regeneration.md).

Limits: no UEFN verification; repositioning is bounded; neighbours outside the edit area are rejected. Tracemalloc was measured only at 129 × 129, and the benchmark is a one-machine offline measurement.

## Transactional batch edit

Supported/documented capabilities in [BATCH_EDIT.md](docs/BATCH_EDIT.md): atomic transactions, batch operations, dry-run, undo and redo, revision control, request deduplication through `request_id`, rollback, and journal recovery.

```bash
python src/landscape_tool.py batch-edit --build-dir build/world --request request.json
```

```json
{"schema_version": 1, "operations": [], "request_id": "example-1", "expected_revision": 0}
```

The `batch-edit`, `batch-edit-undo`, and `batch-edit-redo` commands exist in [landscape_tool.py](src/landscape_tool.py).

## Example gallery

All examples are synthetic configurations; none is a real island render.

| Configuration | Seed | Command | Image |
| --- | --- | --- | --- |
| [examples/demo_config.json](examples/demo_config.json) | not applicable to `deepen_seabed` | `python scripts/make_demo_heightmap.py --output assets/input/demo_heightmap_505.png` then `python src/landscape_tool.py generate --input assets/input/demo_heightmap_505.png --config examples/demo_config.json --output-dir outputs/demo` | [synthetic preview](docs/images/demo_preview.png) |
| [examples/presets/gentle_shelf.json](examples/presets/gentle_shelf.json) | not applicable to `deepen_seabed` | `python src/landscape_tool.py generate --input assets/input/demo_heightmap_505.png --config examples/presets/gentle_shelf.json --dry-run` | image not yet generated |
| [examples/presets/steep_shelf.json](examples/presets/steep_shelf.json) | not applicable to `deepen_seabed` | `python src/landscape_tool.py generate --input assets/input/demo_heightmap_505.png --config examples/presets/steep_shelf.json --dry-run` | image not yet generated |

## System architecture

![Component layers in the offline architecture](docs/images/system-architecture.svg)

Concept diagram (not measured).

These are offline source modules. The PCG Bridge and plan validation details are in the [PCG integration specification](docs/specs/pcg-integration.md). The 3D editor is an external human-operated endpoint; direct import and in-editor verification have not been performed.

## Offline world comparison

`uefn-landscape compare-worlds --before outputs/baseline --after outputs/candidate` compares decoded height samples and object records without writing either build. Optional limits reject excessive height or object changes; protected baseline terrain and fixed/protected objects are checked automatically. See [offline world audit](docs/WORLD_AUDIT.md) for options, exit codes and limitations.

## Installation and Python requirements

The supported reference is Python 3.11.8. Check it with:

```bash
python --version
```

The default runtime uses the Python standard library. `pytest` is needed only for developer tests. An editable install is optional:

```bash
python -m pip install -e .
uefn-landscape --help
```

The wheel build on Python 3.11 has not been formally verified.

## Quick Start

From the repository root:

```bash
python scripts/make_demo_heightmap.py --output assets/input/demo_heightmap_505.png
python src/landscape_tool.py generate --input assets/input/demo_heightmap_505.png --config examples/demo_config.json --output-dir outputs/demo
python src/landscape_tool.py validate --input assets/input/demo_heightmap_505.png --candidate outputs/demo/heightmap.png --config examples/demo_config.json
```

Use a new output directory by default. Review `preview.png`, `difference.png`, `report.json`, and `report.md`; import only after human inspection. Exit code `0` means passed and `1` means failed. The source heightmap is never overwritten.

The offline CLI also provides `health`, `replace-asset`, and `incremental-pcg` for bounded world checks, asset replacement planning, and incremental PCG planning. These commands do not connect to or modify UEFN.

## Important usage cautions

The configuration transform, row orientation, sea-level sample, and protection geometry must be measured for the target landscape; a PNG alone does not establish them. An empty `orientation_checks` list means configured but not independently verified. Do not infer verified UEFN compatibility from a successful offline run. Keep private/game assets out of public commits. Never reimport automatically; the human must inspect generated files and perform any UEFN import. UEFN editor, official MCP, real-machine performance, 4096x4096 remeasurement, and formal Python 3.11 wheel outside CI are not verified.

## Author and licence

**Project author:** [Hiroyuki Chishiro](https://github.com/chishiro) · **License:** [BSD-2-Clause](LICENSE)

See [CONFIGURATION.md](docs/CONFIGURATION.md), [AGENT_SKILLS.md](docs/AGENT_SKILLS.md), and [UEFN_EXPORT.md](docs/UEFN_EXPORT.md) for details.


# Phase 25-2: PCG Bridge, Asset Catalog, PCG Preset Library

## Goal

Define an offline-only, versioned PCG Bridge plan, an asset catalog schema, and
data-only placement presets. The bridge must remain optional: existing terrain
generation, editing, validation, and export behavior continues to work without
UEFN or an MCP connection.

## Reuse of existing modules

The design reuses existing in-repository capabilities rather than inventing a
second terrain model:

- `src/world_model.py` and `src/world_build.py` for world identity, revisions,
  and build outputs.
- `src/backend.py` for height, slope, normals, noise, and biome calculations.
- `src/coords.py` for configured coordinate transforms and world units.
- `src/constraints.py`, `src/placement.py`, and `src/spatial_grid.py` for
  protection, candidate placement, and spatial queries.
- `src/features.py`, `src/feature_history.py`, and `src/incremental.py` for
  managed features, revisions, and changed-region reasoning.
- `src/agent_api.py` for read-only world and region summaries.
- `src/uefn_static.py`, `src/uefn_checklist.py`, and `src/landscape_api_probe.py`
  only for static checks or capability detection; they do not establish a live
  UEFN integration.

## PCG Bridge data contract

Every plan is versioned and includes `schema_version`, `world_id`, `revision`,
`coordinate_frame`, `units`, source configuration identity, and bounded
`changed_region` records. Distances and heights use centimetres (`cm`), and
slope uses degrees (`deg`). Unknown values are unavailable with a reason, not
invented defaults.

| Field | Required shape and units |
| --- | --- |
| `terrain_height` | Sample/cell elevation in `cm`; includes coordinate and sampling metadata. |
| `slope` | Local slope angle in `deg`; includes sampling method. |
| `biome` | Deterministic label and optional normalized weights; source revision required. |
| `water` | Presence/type, level in `cm`, and source/sea-level metadata. |
| `protected_region` | Explicit bounded geometry in `cm`, reason, and policy. |
| `spline` | Named ordered world-coordinate points in `cm`, width in `cm`, and source revision. |
| `density` | Placement density with declared unit/meaning and rule identifier. |
| `seed` | Deterministic integer seed and derivation scope. |
| `revision` | Exact terrain/world revision used to produce the plan. |
| `changed_region` | Bounded geometry in `cm`, reason code, prior/current revision, and affected fields. |

The contract also carries deterministic placement keys, validation results,
ownership namespace, and the configured row orientation and measured XY/Z
transform. A plan is not an actor manifest and does not prove that a PCG node
exists.

## Ownership separation

PCG-generated instances, tool-managed objects, and user-manual objects use
separate namespaces and stable ownership records. PCG may create or refresh
only instances whose ownership tag, source plan, graph identity, and revision
match the requested scope. Tool-managed objects remain owned by the offline
tool. Manual or missing/changed/untagged objects are protected and are never
overwritten or silently deleted; adoption or deletion requires an explicit
user-approved transaction with before/after records. Placement keys must be
deterministic, and a new revision cannot erase an older revision without a
validated replacement and an approved cleanup policy.

## Asset Catalog

Catalog records are data only and must not imply that an asset is installed or
available on a UEFN machine. Each asset record contains:

- `asset_id` and display metadata;
- `dimensions_cm` and `pivot` in the declared coordinate frame;
- `collision_shape` and collision metadata;
- `reference_path` as an opaque project/reference string;
- `placement_conditions` such as slope, biome, water clearance, protection,
  spline distance, and required support;
- `category` (for example vegetation, rock, building, road, or prop);
- `availability` with status, source, version, and verification state.

## PCG Preset Library

Presets are data-only rule bundles, not generated graphs or API calls. The
initial library names are `forest`, `grassland`, `rocky`, `snowfield`, `city`,
`village`, and `road-side`. Each preset declares allowed catalog categories,
biome/slope/water/protection conditions, density, seed policy, spacing and
clearance rules, and revision scope. It must not claim that an external graph,
node, or asset exists.

## Verification levels

1. **OFFLINE VERIFIED**: schemas, deterministic plans, protection checks,
   changed-region calculations, and synthetic fixtures pass without UEFN.
2. **SIMULATED CONNECTION**: a local stub/replay exercises request and result
   handling with explicit simulated labels; it is not evidence of a real tool.
3. **UEFN REAL-MACHINE**: deferred until a designated machine detects and probes
   the supported official surfaces. It requires human-approved test scope and
   records exact detection results; no documentation claim substitutes for it.

## Stages and completion criteria

1. **Contract and fixtures (offline only)** — schemas, units, ownership rules,
   synthetic catalog entries, and all seven presets validate; no invented UEFN
   API is called.
2. **Plan generation and validation (offline only)** — valid configuration,
   transforms, sea level, protection geometry, revision, duplicate keys, edge
   behavior, and changed regions are checked; failed plans produce no
   import-ready claim.
3. **Simulated exchange (optional, offline only)** — replayed responses cover
   success, mismatch, missing ownership, partial failure, and rollback reports.
4. **Real-machine detection (deferred)** — use an officially supported API only
   after verified tool detection and record the exact probe; otherwise remain
   `UNKNOWN`/unverified.

## Tests to add

- Contract schema, required units, unavailable-field reasons, and round trips.
- Protection, edge, revision mismatch, duplicate-key, and changed-region
  validation.
- Ownership filtering proving manual and mismatched objects are preserved.
- Deterministic placement keys and seed behavior.
- Catalog field validation and all seven preset data-only records.
- Simulated exchange/replay failure and rollback reporting.
- Small non-square distance comparisons against brute-force Euclidean results.

## Out of scope

Live UEFN import, editor or Landscape modification, actor placement, Ocean
material changes, graph/node generation, automatic publishing, real-island
data, guessed MCP clients, and any claim of real-machine compatibility without
verified detection are out of scope.

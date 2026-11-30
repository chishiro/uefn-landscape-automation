# Documentation and module index

All workflows are offline. No item below has been verified by importing into or
running inside UEFN.

| Path | Purpose | Status |
| --- | --- | --- |
| `docs/CONFIGURATION.md` | Heightmap configuration schema and units | implemented; UEFN unverified |
| `docs/INCREMENTAL.md` | Incremental update behavior and limits | implemented; undo/redo not implemented |
| `docs/MVP_WORKFLOW.md` | Offline world build and manual import checklist | implemented; UEFN unverified |
| `docs/ROADS.md` | Road routing and bridge-span reporting | implemented; UEFN unverified |
| `docs/SF_Island_Layout_V5.md` | Historical synthetic/project-specific measurement record | approximate; not a public runtime workflow |
| `docs/SF_Ocean_Tuning_V5.md` | Human-only ocean tuning notes | not implemented/verified by this project |
| `docs/UEFN_EXPORT.md` | Export package and manifest verification | implemented; UEFN unverified |
| `docs/WATER.md` | Offline water masks, lakes, rivers and sea | implemented; Water Tools unverified |
| `docs/WORLD_MODEL.md` | Spatial model, records and coordinate conventions | implemented; UEFN unverified |
| `docs/terrain_pipeline.md` | Seeded terrain generation workflow | implemented; UEFN unverified |
| `docs/PHASE33.md` | Phase 33 integrated workflow and practical mountain sample | implemented; UEFN unverified |
| `docs/templates.md` | Synthetic world template catalog | implemented; UEFN unverified |
| `skills/landscape-automation/SKILL.md` | Landscape automation agent skill contract | implemented; UEFN unverified |
| `docs/benchmarks/phase33_integrated.md` | Phase 33 integrated measurements | measured offline; UEFN unverified |
| `src/agent_api.py` | Structured offline world queries | implemented; UEFN unverified |
| `src/biomes.py` | Deterministic biome classification | implemented; UEFN unverified |
| `src/caves.py` | Capsule cave surfaces | implemented; UEFN unverified |
| `src/constraints.py` | Placement validation and collision constraints | implemented; UEFN unverified |
| `src/correction.py` | Placement correction and revalidation | implemented; UEFN unverified |
| `src/heightmap_png.py` | Standard-library PNG read/write | implemented; UEFN unverified |
| `src/hydrology.py` | Offline lake, river and sea helpers | implemented; Water Tools unverified |
| `src/incremental.py` | Affected-object planning and updates | implemented; undo/redo not implemented |
| `src/landscape_tool.py` | CLI commands | implemented; UEFN unverified |
| `src/landscape_api_probe.py` | Offline API capability probe helpers | approximate; no UEFN API verified |
| `src/placement.py` | Seeded object placement | implemented; UEFN unverified |
| `src/roads.py` | Offline road routing and bridge reports | implemented; UEFN unverified |
| `src/settlements.py` | Deterministic settlement placement | implemented; UEFN unverified |
| `src/shore_distance.py` | Exact shore-distance calculations | implemented; UEFN unverified |
| `src/surface_query.py` | Ground and surface queries | implemented; UEFN unverified |
| `src/terrain_generator.py` | Seeded parametric heightmaps | implemented; UEFN unverified |
| `src/uefn_export.py` | Package creation and hash verification | implemented; UEFN unverified |
| `src/world_build.py` | End-to-end offline world build | implemented; UEFN unverified |
| `src/world_model.py` | Serializable spatial records | implemented; UEFN unverified |
| `src/generate_landscape_v5.py` | Legacy seabed generation entry point | approximate; UEFN unverified |

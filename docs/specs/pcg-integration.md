# UEFN PCG integration plan

## Status and source

Offline bridge and plan validation are implemented (see README). UEFN graph verification and official MCP connection remain planned and not verified.

The project has not checked these tools, nodes, or APIs on a real UEFN machine.
In particular, these tools, nodes, and APIs have not been checked on a real
UEFN machine by this project, and none are assumed to exist beyond what is
detected at runtime.

The following source pages were supplied for future verification:

- [Procedural Content Generation Framework for Fortnite](https://dev.epicgames.com/documentation/fortnite/procedural-content-generation-framework-for-fortnite)
- [Working with PCG and LLMs using UEFN MCP for Fortnite](https://dev.epicgames.com/documentation/fortnite/working-with-pcg-and-llms-using-uefn-mcp-for-fortnite)
- [UEFN MCP](https://dev.epicgames.com/documentation/fortnite/uefn-mcp)
- [Python scripting with UEFN MCP](https://dev.epicgames.com/documentation/fortnite/python-scripting-with-uefn-mcp)

The supplied source information says UEFN v43.00 introduced PCG and the
official MCP PCG Toolset on 2026-11-01. This repository records that statement
as unverified project input, not as an implementation claim.

## Goal

The tool remains the terrain design, editing, spatial-constraint, and
transaction engine. An optional PCG Bridge will expose concise, versioned
terrain facts and placement constraints so UEFN PCG can generate large numbers
of environmental assets.

The intended division of work is:

1. This tool designs and edits the heightfield and managed spatial objects.
2. This tool validates protection, water, slope, collisions, and transactions.
3. PCG generates mass assets such as forests, vegetation, rocks, buildings,
   and road surroundings.
4. A bridge exchanges plans and results without making UEFN a dependency of
   the offline processor.

PCG Bridge is an optional integration module. All existing offline features
must continue to work when it is absent, disabled, or unsupported.

## Non-goals

- This plan does not import or edit a UEFN project.
- This plan does not launch UEFN or modify live Landscape proxies.
- This plan does not place actors or alter Ocean materials.
- This plan does not implement a guessed MCP client or guessed PCG API.
- This plan does not rebuild a PCG graph for every request.
- This plan does not make PCG the owner of terrain or managed objects.
- This plan does not treat self-generated examples as real-machine evidence.
- This plan does not remove protection, edge validation, or transaction checks.
- This plan does not promise that an official tool or node is installed.
- This plan does not replace human inspection before any manual UEFN import.

## Ownership model

The offline tool owns the heightmap, terrain edits, water and biome masks,
protected regions, splines, managed object records, revisions, and transaction
history. It is the source of truth for these records.

PCG owns only the generated instances explicitly created from a PCG placement
plan. A PCG-generated forest tree, rock, building, or road-surrounding asset
must carry the plan revision and PCG graph identity that produced it.

| Item | Owner | Required identity |
| --- | --- | --- |
| Heightmap and terrain edits | Offline tool | world ID and terrain revision |
| Water, biome, slope, and protection masks | Offline tool | mask name and source revision |
| Managed objects and manual placements | Offline tool | stable managed object ID |
| PCG graph asset | UEFN project, if detected | graph path/name reported at runtime |
| PCG-generated instances | PCG/UEFN, if detected | PCG namespace, graph ID, plan ID, revision |
| Human manual edits in UEFN | Human/UEFN | editor-owned marker, if detectable |

Managed IDs and PCG IDs must use separate namespaces. A suggested shape is
`managed:<world>:<object>` for this tool and
`pcg:<graph>:<plan-revision>:<instance>` for bridge-created output. The exact
UEFN-side identifier is not prescribed until runtime capabilities are detected.

Tags must include an ownership marker, source plan ID, source revision, and
generation timestamp. The bridge must never infer ownership from an asset name
alone.

Manual edits are protected by default. A refresh may replace only instances
whose ownership tag and source plan match the requested PCG namespace. Missing,
changed, or untagged instances are reported for human review and are not
silently deleted. A user-approved adoption or deletion must be an explicit
transaction with a before/after record.

Duplicate placement is prevented by deterministic placement keys derived from
the graph identity, plan revision, cell/seed, and asset rule. A new revision
does not erase an older revision until the bridge has a validated replacement
and the user has approved the cleanup policy.

## Data exposed to PCG

The bridge exposes data in the world coordinate frame used by the offline
configuration: X increases across columns, Z is elevation, and Y follows the
configured row orientation (`row_zero_world_y`). Heights are reported in the
configured vertical unit, normally centimetres; XY distances are reported in
the configured world unit, normally centimetres. The configuration's measured
XY/Z transform and sea-level sample are required metadata, not inferred facts.

Every export includes `schema_version`, `world_id`, `revision`, coordinate
frame, units, source configuration identity, and a concise bounds record.

The planned fields are:

- `height`: terrain elevation at a sample or cell, in vertical world units.
- `slope`: local slope angle in degrees, with the sampling method recorded.
- `biome`: deterministic biome label and optional normalized weights.
- `water`: water presence/type and level in vertical world units.
- `protected_regions`: explicit geometry, reason, and protection policy.
- `splines`: named centerlines with ordered world-coordinate points and width.
- `placement_attributes`: rule-specific attributes such as density, scale,
  rotation constraints, clearance, seed, and allowed asset class.
- `revision`: the exact terrain/world revision used to produce the export.
- `changed_regions`: bounded regions and reason codes affected by the revision.

No field is meaningful without its units and coordinate frame. Unknown or
unavailable fields are represented as unavailable with a reason; they are not
filled with defaults that look verified.

## PCG Bridge offline design (Phase 25-2)

Phase 25-2 is an offline export and validation phase. It must run without UEFN,
without an MCP connection, and without a live PCG graph.

The bridge reads a validated world/configuration and writes a placement plan
file. The plan contains the source revision, coordinate frame, units, managed
ownership namespace, candidate regions, placement attributes, protected
geometry, deterministic keys, and a validation summary. The bridge writes the
plan; it does not call UEFN.

The plan is intended for a future bridge or human review. It is not an actor
manifest and it is not evidence that any PCG node exists. Static validation
must reject missing units, missing transforms, missing sea-level metadata,
invalid protected geometry, revision mismatches, duplicate keys, and candidates
inside protected regions.

Validation must also check edge behavior, expected changed regions, and that a
plan cannot overwrite managed objects. A failed validation produces a concise
failure report and no import-ready claim.

The first implementation should reuse existing PCG graphs and the official
`Skill_PCGGraphGenerationSkill` when that skill is detected and approved. AI
must not regenerate graph structure for each placement request. Graph names,
skills, and node capabilities are runtime observations only.

## UEFN verification plan (Phase 29)

Phase 29 is real-machine verification and remains planned. On a designated
UEFN machine, the verifier will first detect available official MCP tools,
PCG toolsets, graph operations, nodes, and Python surfaces at runtime.

The verifier records the detected names, versions where available, capability
inputs/outputs, and the exact probe result. It must distinguish detected,
available-but-failed, unavailable, and not-probed. It must never assume an API
from documentation, a prior machine, a version number, or a plausible name.

A probe may use a disposable synthetic project or user-approved test area. It
must not alter a real island, private configuration, or live Landscape without
explicit human direction. Results are summarized for the agent, with detailed
logs retained locally under the user's control.

Successful detection is not the same as successful integration. Verification
must separately cover graph reuse, ownership tags, manual-edit preservation,
protected-region behavior, changed-region refresh, rollback, and human review.

## Failure and rollback rules

- Validate the complete plan before writing bridge output.
- Do not import or apply a failed plan.
- Treat revision mismatch as a hard conflict requiring a fresh export.
- Treat missing ownership tags as manual or unknown content.
- Never delete or overwrite unknown, manual, or mismatched instances silently.
- On partial bridge failure, retain the plan and a failure report; do not claim
  that UEFN state matches the plan.
- Roll back only instances created by the same transaction and ownership scope.
- Preserve the prior plan, revision, and transaction record for recovery.
- If rollback cannot be proven complete, stop and require human inspection.
- Keep existing offline outputs usable when PCG detection or export fails.

## Token policy

Large masks, candidate lists, graph data, and instance records are processed
locally. AI-facing responses return concise summaries: counts, bounds, revision,
warnings, failures, and a small sample only when needed for diagnosis.

The bridge must report truncation counts and stable references when a response
is shortened. It must not hide validation failures to meet a token budget.
Full artifacts remain files that a human or a later tool can inspect.

## What is explicitly not done yet

- No PCG Bridge implementation exists in source code.
- No placement plan file format is implemented by this task.
- No PCG graph or node has been detected on a real UEFN machine.
- No official MCP tool call has been made or validated by this project.
- No Python scripting integration with UEFN has been implemented.
- No UEFN import, actor placement, or live Landscape update has occurred.
- No real-island configuration has been used as a public example.
- No performance or compatibility claim is made for UEFN v43.00.

These tools, nodes, and APIs are not checked on a real UEFN machine by this project. None are assumed to exist beyond what is detected at runtime.


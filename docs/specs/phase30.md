# Phase 30 — Gameplay-aware Generation

## Goal

Provide deterministic offline checks for spawn and POI reachability, destination reachability, route passability, occlusion sampling, cave connectivity, and building entrance access. These checks constrain generated terrain and placements without editing UEFN content.

## Inputs and outputs

Inputs are heightmap samples as a rectangular 2-D list (centimetres), cell size in centimetres (one value or `(x, y)`), a slope limit in degrees, and a boolean water mask. Gameplay points and footprints use `(row, column)` cells.

Checks return a structured dictionary or list of dictionaries containing pass/fail information, reasons, and counts. The implementation is pure Python and has no NumPy dependency.

## Completion criteria

- Terrain passability: compute central-difference slope and exclude water or cells above the slope limit.
- Reachability: verify 4-neighbour BFS between valid spawn/POI/destination cells.
- Route and spawn checks: report per-point status and deterministic component counts.
- Occlusion: sample a segment and reject any terrain sample above the sight line.
- Cave/connectivity sanity: report component count and largest component size.
- Building entrance: require a walkable entrance and an adjacent walkable cell outside the footprint.

## Verification level

Offline pure-Python only. This specification and its checks do not verify UEFN editor import, runtime navigation, collision, or gameplay behavior.

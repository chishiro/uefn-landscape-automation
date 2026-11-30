# Phase 26: Terrain material masks and weightmaps

## Goal

Generate deterministic, offline terrain material masks from height, slope,
biome, and water inputs. UEFN material application is deferred to
real-machine verification.

## Inputs

- `height_cm`: a rectangular 2-D list of elevation values in centimetres.
- `slope_deg`: a rectangular 2-D list of slope values in degrees.
- `biome_labels`: a rectangular 2-D list of biome labels.
- `water_mask`: a rectangular 2-D list of truthy water flags.
- Layer rules describing height and slope ranges, optional biome inclusion,
  and water exclusion.

## Outputs

Per-layer 2-D weight grids with values in `0..1`. At every cell, weights for
all layers sum to `1.0`; cells with no matching layer use the `base` layer.

## Stage completion criteria

- Pure Python, deterministic generation of height, slope, biome, and water
  material weights.
- Invalid ranges and mismatched input shapes are rejected.
- Unit tests cover feathering, filtering, fallback, normalisation, and
  repeatability.
- Packaging includes the new module.
- UEFN material application remains deferred pending real-machine
  verification.

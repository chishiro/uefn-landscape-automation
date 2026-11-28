# Phase 5 water

Water generation is an opt-in, offline heightmap operation. Priority-flood filling raises enclosed depressions, D8 flow directions and sorted accumulation identify rivers, and connected raised-by-filling regions approximate lakes. Rivers are D8 paths on the heightmap. River carving lowers only selected cells, never raises samples or goes below zero.

The optional `water` configuration contains `enabled`, `river_threshold_cells`, `river_depth_samples`, and `sea_level_sample`. Enabled builds add an 8-bit `water_mask.png` and water counts to the reports. Lakes are flood-fill approximations and their levels are approximate; sea coverage is the below-sea region connected to the border.

UEFN Water Tools and water bodies are not verified or used. The output is only a heightmap and a mask; inspect them before any manual UEFN import.

When `water.waterfalls` is true, the water report also contains waterfall positions and drops. A waterfall is only a single-step D8 drop on the heightmap; it is not a UEFN water feature. `water.min_drop_m` defaults to 5.

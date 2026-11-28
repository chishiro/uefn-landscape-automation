# Agent API

The API loads an offline build and returns JSON summaries only; it never returns raw height grids. Every result has `schema_version: 1`.

Operations include `get_height`, `get_slope`, `get_normal`, `get_bounds`, `get_region_summary`, `get_objects_in_bounds`, `find_flat_regions`, `find_nearest_object`, `check_collision`, and `validate_world_summary`. Their outputs contain heights, slopes, bounds, object IDs/kinds/positions, regions, violations, or validation counts as applicable.

Example: `python src/landscape_tool.py query --build-dir build/world --op get_height --x-cm 0 --y-cm 0`.

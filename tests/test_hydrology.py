import sys
sys.path.insert(0, "src")

from hydrology import (carve_rivers, extract_rivers, fill_depressions,
                       flow_accumulation, flow_direction, water_surfaces)
from surface_query import Surface
from world_model import SurfaceKind


def test_fill_bowl_does_not_mutate_input():
    source = [[5.0] * 5 for _ in range(5)]
    source[2][2] = 0.0
    result = fill_depressions(source, 100)
    assert result[2][2] == 5.0
    assert source[2][2] == 0.0
    assert result[0] == source[0]


def test_filled_cells_flow_to_border():
    heights = [[float(r + c) for c in range(5)] for r in range(5)]
    heights[2][2] = -10
    filled = fill_depressions(heights, 100)
    directions = flow_direction(filled)
    for start in [(r, c) for r in range(5) for c in range(5)]:
        seen = set(); pos = start
        while pos not in seen and directions[pos[0]][pos[1]] >= 0:
            seen.add(pos); dc, dr = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))[directions[pos[0]][pos[1]]]
            pos = (pos[0] + dr, pos[1] + dc)
        assert directions[pos[0]][pos[1]] == -1


def test_accumulation_and_river_threshold():
    plane = [[float(c) for c in range(3)] for _ in range(3)]
    directions = flow_direction(plane)
    accumulation = flow_accumulation(plane, directions)
    assert accumulation[0] == [2, 1, 1]
    assert extract_rivers(accumulation, 9) == set()


def test_carve_rivers_only_lowers_selected_cells():
    source = [[10, 20], [30, 40]]
    assert carve_rivers(source, {(0, 1)}, 7) == [[10, 13], [30, 40]]
    assert source == [[10, 20], [30, 40]]


def test_water_surface_is_not_standable():
    surfaces = water_surfaces({(1, 2)}, [4], 100, None)
    surface = surfaces[(2, 1)][0]
    assert isinstance(surface, Surface)
    assert surface.kind is SurfaceKind.WATER_SURFACE
    assert surface.standable is False

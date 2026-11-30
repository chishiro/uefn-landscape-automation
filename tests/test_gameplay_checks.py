import math
import pytest
from gameplay_checks import (slope_grid_deg, walkable_mask, check_reachable,
    check_spawn_points, connected_components_summary, line_of_sight,
    check_building_entrance)


def test_flat_and_ramp_slope():
    assert slope_grid_deg([[10, 10], [10, 10]], 100, 100) == [[0.0, 0.0], [0.0, 0.0]]
    assert not walkable_mask([[0, 0, 200], [0, 0, 200]], [[False]*3 for _ in range(2)], 100, 100, 30)[0][1]


def test_bfs_corridor_wall_and_water():
    corridor = [[True, True, False, True], [False, False, False, True]]
    assert check_reachable(corridor, (0, 0), (0, 1))
    assert not check_reachable(corridor, (0, 0), (0, 3))
    assert not walkable_mask([[0, 0]], [[False, True]], 1, 1, 1)[0][1]


def test_spawn_outside_and_components():
    result = check_spawn_points([[True, False], [True, True]], [(0, 0), (9, 9), (1, 1)])
    assert result[1] == {"point": (9, 9), "walkable": False, "reachable": False}
    assert connected_components_summary([[True, False], [True, True]]) == {"count": 1, "largest_component_size": 3}


def test_line_of_sight_and_entrance():
    assert not line_of_sight([[0, 100, 0]], 100, 100, (0, 0), (0, 2), 1)
    assert line_of_sight([[0, 0, 0]], 100, 100, (0, 0), (0, 2), 1)
    grid = [[True, True, False], [False, True, False]]
    assert check_building_entrance(grid, {(0, 1)}, (0, 1))
    assert not check_building_entrance([[True, True]], {(0, 0), (0, 1)}, (0, 1))


def test_invalid_values_and_determinism():
    with pytest.raises(ValueError): slope_grid_deg([[math.nan]], 1, 1)
    with pytest.raises(ValueError): slope_grid_deg([[0]], -1, 1)
    args = ([[0, 0], [0, 0]], [[False, False], [False, False]], 1, 1, 45)
    assert walkable_mask(*args) == walkable_mask(*args)
    assert check_spawn_points([[True]], [(0, 0)]) == check_spawn_points([[True]], [(0, 0)])

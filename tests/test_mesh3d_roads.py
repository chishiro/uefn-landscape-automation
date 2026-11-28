import math

import pytest

from mesh3d import bridge_deck_mesh, lake_surface_mesh, road_strip_mesh, shore_loop


def normal(mesh, face):
    a, b, c = (mesh.vertices[index] for index in face)
    u = tuple(b[i] - a[i] for i in range(3))
    v = tuple(c[i] - a[i] for i in range(3))
    return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])


def test_straight_road_strip_has_upward_triangles():
    mesh = road_strip_mesh([(0, 0), (100, 0)], [10, 10], 20, 5)
    assert len(mesh.faces) == 2
    assert all(normal(mesh, face)[2] > 0 for face in mesh.faces)


def test_bridge_deck_faces_point_away_from_centre():
    mesh = bridge_deck_mesh((0, 0, 10), (100, 0, 10), 20, 10)
    centre = (50, 0, 10)
    assert len(mesh.faces) == 12
    for face in mesh.faces:
        n = normal(mesh, face)
        point = mesh.vertices[face[0]]
        assert sum(n[i] * (point[i] - centre[i]) for i in range(3)) > 0


def test_zero_length_bridge_span_is_rejected():
    with pytest.raises(ValueError):
        bridge_deck_mesh((0, 0, 0), (0, 0, 0), 10, 2)


def test_adjacent_lake_quads_share_vertices():
    mesh = lake_surface_mesh({(0, 0), (0, 1)}, 25, 10, (0, 0))
    assert len(mesh.faces) == 4
    # Two adjacent quads share an edge: 8 unique vertices would be wrong; expect 6.
    assert len(mesh.vertices) == 6


def test_single_lake_cell_has_four_shore_edges():
    assert len(shore_loop({(4, 7)})) == 4


def test_lake_vertices_are_at_level():
    mesh = lake_surface_mesh({(0, 0), (1, 0)}, 37.5, 10, (2, 3))
    assert all(math.isclose(vertex[2], 37.5) for vertex in mesh.vertices)

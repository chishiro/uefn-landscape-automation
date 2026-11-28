import math
import pytest

from mesh3d import Mesh, cave_voxel_boundary, parametric_building, voxelise_capsule, write_obj


def test_building_faces_point_outward():
    mesh = parametric_building(10, 20, 8, 4, (0, 0, 0))
    centroid = tuple(sum(v[i] for v in mesh.vertices) / len(mesh.vertices) for i in range(3))
    for a, b, c in mesh.faces:
        u = tuple(mesh.vertices[b][i] - mesh.vertices[a][i] for i in range(3))
        v = tuple(mesh.vertices[c][i] - mesh.vertices[a][i] for i in range(3))
        normal = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        away = tuple(mesh.vertices[a][i] - centroid[i] for i in range(3))
        assert sum(normal[i] * away[i] for i in range(3)) > 0
    assert len(mesh.faces) == 16


def test_voxel_boundary_counts_and_is_watertight():
    one = cave_voxel_boundary([[[True]]], 1, (0, 0, 0))
    two = cave_voxel_boundary([[[True, True]]], 1, (0, 0, 0))
    assert len(one.faces) == 12 and len(two.faces) == 20
    edges = {}
    for face in two.faces:
        for a, b in zip(face, face[1:] + face[:1]):
            edge = tuple(sorted((a, b)))
            edges[edge] = edges.get(edge, 0) + 1
    assert set(edges.values()) == {2}


def test_capsule_marks_axis_not_far_cells():
    grid = voxelise_capsule((0, 0, 0), (40, 0, 0), 8, 10, (-10, -30, -10), (50, 30, 10))
    assert any(grid[0][2][x] for x in range(6))
    assert not any(grid[z][y][x] for z in range(2) for y in (0, 5) for x in range(6))


def test_obj_output_and_no_overwrite(tmp_path):
    path = tmp_path / "mesh.obj"
    write_obj(Mesh([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)]), path, "tri")
    text = path.read_text()
    assert text.count("\nv ") == 3 and text.count("\nf ") == 1
    assert "f 1 2 3" in text
    with pytest.raises(FileExistsError):
        write_obj(Mesh([], []), path, "again")


def test_invalid_inputs():
    with pytest.raises(ValueError): Mesh([(0, 0, math.nan)], [])
    with pytest.raises(ValueError): Mesh([(0, 0, 0)], [(0, 1, 0)])
    with pytest.raises(ValueError): cave_voxel_boundary([[[True], [False, True]]], 1, (0, 0, 0))

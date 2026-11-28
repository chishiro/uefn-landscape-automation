import pytest

from mesh3d import Mesh, cave_voxel_boundary, mesh_stats, mesh_volume, taubin_smooth


def box():
    return cave_voxel_boundary([[[True, True], [True, True]], [[True, True], [True, True]]], 1, (0, 0, 0))


def test_smoothing_preserves_topology_and_input():
    mesh = box()
    original = (mesh.vertices[:], mesh.faces[:])
    smoothed = taubin_smooth(mesh, 5)
    assert taubin_smooth(mesh, 0).vertices == mesh.vertices
    assert len(smoothed.vertices) == len(mesh.vertices)
    assert len(smoothed.faces) == len(mesh.faces)
    assert (mesh.vertices, mesh.faces) == original


def test_closed_box_stays_watertight_and_volume_stable():
    mesh = taubin_smooth(box(), 10)
    assert mesh_stats(mesh)["boundary_edge_count"] == 0
    assert abs(mesh_volume(mesh) - mesh_volume(box())) / mesh_volume(box()) < 0.05


def test_invalid_smoothing_parameters():
    mesh = box()
    for arguments in ((-1,), (201,), (1.5,), (1, 0), (1, 1), (1, 0.5, -0.5), (1, 0.5, -0.4)):
        with pytest.raises(ValueError):
            taubin_smooth(mesh, *arguments)


def test_unit_cube_volume():
    vertices = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0),
                (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
    faces = [(0, 3, 2), (0, 2, 1), (4, 5, 6), (4, 6, 7),
             (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
             (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    assert mesh_volume(Mesh(vertices, faces)) == pytest.approx(1.0)


"""Small standard-library 3D mesh helpers for offline OBJ generation."""

from __future__ import annotations

import math
from pathlib import Path


class Mesh:
    def __init__(self, vertices, faces):
        self.vertices = [tuple(float(value) for value in vertex) for vertex in vertices]
        self.faces = [tuple(int(index) for index in face) for face in faces]
        if any(len(vertex) != 3 or any(not math.isfinite(value) for value in vertex)
               for vertex in self.vertices):
            raise ValueError("vertices must contain finite 3D points")
        if any(len(face) < 3 or any(index < 0 or index >= len(self.vertices) for index in face)
               for face in self.faces):
            raise ValueError("faces contain an out-of-range index")


def vertex_neighbours(mesh: Mesh):
    """Return the set of face-edge neighbours for every vertex."""
    neighbours = [set() for _ in mesh.vertices]
    for face in mesh.faces:
        for first, second in zip(face, face[1:] + face[:1]):
            if first != second:
                neighbours[first].add(second)
                neighbours[second].add(first)
    return neighbours


def taubin_smooth(mesh: Mesh, iterations, lam=0.5, mu=-0.53):
    """Return a topology-preserving Taubin-smoothed copy of *mesh*."""
    if isinstance(iterations, bool) or not isinstance(iterations, int) or not 0 <= iterations <= 200:
        raise ValueError("iterations must be an integer from 0 through 200")
    lam, mu = float(lam), float(mu)
    if not math.isfinite(lam) or not math.isfinite(mu) or not 0 < lam < 1 or not -1 < mu < 0 or mu >= -lam:
        raise ValueError("lam must be in (0, 1), mu in (-1, 0), and mu less than -lam")
    positions = [tuple(vertex) for vertex in mesh.vertices]
    neighbours = vertex_neighbours(mesh)
    for _ in range(iterations):
        for factor in (lam, mu):
            updated = []
            for index, vertex in enumerate(positions):
                if neighbours[index]:
                    average = tuple(sum(positions[n][axis] for n in neighbours[index]) / len(neighbours[index]) for axis in range(3))
                    updated.append(tuple(vertex[axis] + factor * (average[axis] - vertex[axis]) for axis in range(3)))
                else:
                    updated.append(vertex)
            positions = updated
    return Mesh(positions, mesh.faces)


def mesh_volume(mesh: Mesh):
    """Return the signed volume enclosed by outward-oriented triangle faces."""
    volume = 0.0
    for face in mesh.faces:
        anchor = mesh.vertices[face[0]]
        for index in range(1, len(face) - 1):
            b, c = mesh.vertices[face[index]], mesh.vertices[face[index + 1]]
            volume += sum(anchor[axis] * (b[(axis + 1) % 3] * c[(axis + 2) % 3] - b[(axis + 2) % 3] * c[(axis + 1) % 3]) for axis in range(3)) / 6
    return volume


def mesh_stats(mesh: Mesh):
    """Return basic size, signed-volume, and boundary-edge measurements."""
    edges = {}
    for face in mesh.faces:
        for first, second in zip(face, face[1:] + face[:1]):
            edge = tuple(sorted((first, second)))
            edges[edge] = edges.get(edge, 0) + 1
    return {"vertex_count": len(mesh.vertices), "face_count": len(mesh.faces),
            "volume": mesh_volume(mesh),
            "boundary_edge_count": sum(count == 1 for count in edges.values())}


def write_obj(mesh: Mesh, path, name: str) -> None:
    path = Path(path)
    if path.exists():
        raise FileExistsError(path)
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(f"o {name}\n")
        for vertex in mesh.vertices:
            handle.write("v " + " ".join(f"{value:.6f}" for value in vertex) + "\n")
        for face in mesh.faces:
            handle.write("f " + " ".join(str(index + 1) for index in face) + "\n")


def _quad(faces, a, b, c, d):
    faces.extend(((a, b, c), (a, c, d)))


def _finite(values, message):
    if any(not math.isfinite(float(value)) for value in values):
        raise ValueError(message)


def road_strip_mesh(path_xy_cm, heights_cm, width_cm, deck_clearance_cm):
    points = [tuple(map(float, point)) for point in path_xy_cm]
    heights = [float(value) for value in heights_cm]
    width, clearance = float(width_cm), float(deck_clearance_cm)
    if len(points) < 2 or len(points) != len(heights):
        raise ValueError("road path needs at least two points and one height per point")
    _finite((*[value for point in points for value in point], *heights, width, clearance),
            "road values must be finite")
    if any(len(point) != 2 for point in points) or width <= 0:
        raise ValueError("road points must be XY pairs and width must be positive")
    vertices = []
    for index, ((x, y), height) in enumerate(zip(points, heights)):
        if index == 0:
            dx, dy = points[1][0] - x, points[1][1] - y
        elif index == len(points) - 1:
            dx, dy = x - points[index - 1][0], y - points[index - 1][1]
        else:
            dx = points[index + 1][0] - points[index - 1][0]
            dy = points[index + 1][1] - points[index - 1][1]
        length = math.hypot(dx, dy)
        if length == 0:
            raise ValueError("road path contains duplicate points")
        nx, ny = -dy / length, dx / length
        z = height + clearance
        vertices.extend(((x + nx * width / 2, y + ny * width / 2, z),
                         (x - nx * width / 2, y - ny * width / 2, z)))
    faces = []
    for index in range(len(points) - 1):
        left, right, next_left, next_right = 2 * index, 2 * index + 1, 2 * index + 2, 2 * index + 3
        faces.extend(((left, right, next_right), (left, next_right, next_left)))
    return Mesh(vertices, faces)


def bridge_deck_mesh(span_start_xyz, span_end_xyz, width_cm, thickness_cm):
    start, end = tuple(map(float, span_start_xyz)), tuple(map(float, span_end_xyz))
    width, thickness = float(width_cm), float(thickness_cm)
    _finite((*start, *end, width, thickness), "bridge values must be finite")
    if len(start) != 3 or len(end) != 3 or width <= 0 or thickness <= 0:
        raise ValueError("bridge span and dimensions must be positive and finite")
    axis = tuple(end[i] - start[i] for i in range(3))
    length = math.sqrt(sum(value * value for value in axis))
    if length == 0:
        raise ValueError("bridge span length must be positive")
    axis = tuple(value / length for value in axis)
    side = (-axis[1], axis[0], 0.0)
    side_length = math.sqrt(sum(value * value for value in side))
    if side_length == 0:
        side = (1.0, 0.0, 0.0)
    else:
        side = tuple(value / side_length for value in side)
    up = (axis[1] * side[2] - axis[2] * side[1], axis[2] * side[0] - axis[0] * side[2], axis[0] * side[1] - axis[1] * side[0])
    vertices = []
    for point in (start, end):
        for side_sign, up_sign in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vertices.append(tuple(point[i] + side_sign * side[i] * width / 2 + up_sign * up[i] * thickness / 2 for i in range(3)))
    faces = [(0, 3, 2), (0, 2, 1), (4, 5, 6), (4, 6, 7),
             (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
             (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return Mesh(vertices, faces)


def lake_surface_mesh(lake_cells, level_cm, cell_cm, origin_xy_cm):
    cells = set(tuple(cell) for cell in lake_cells)
    level, cell = float(level_cm), float(cell_cm)
    origin = tuple(map(float, origin_xy_cm))
    _finite((*origin, level, cell), "lake values must be finite")
    if cell <= 0 or any(len(item) != 2 for item in cells):
        raise ValueError("lake cell size must be positive and cells must be row/column pairs")
    vertices, faces, vertex_map = [], [], {}
    def vertex(point):
        if point not in vertex_map:
            vertex_map[point] = len(vertices); vertices.append(point)
        return vertex_map[point]
    for row, column in sorted(cells):
        x, y = origin[0] + column * cell, origin[1] + row * cell
        ids = [vertex((x, y, level)), vertex((x + cell, y, level)),
               vertex((x + cell, y + cell, level)), vertex((x, y + cell, level))]
        _quad(faces, ids[0], ids[3], ids[2], ids[1])
    return Mesh(vertices, faces)


def shore_loop(lake_cells):
    cells = set(tuple(cell) for cell in lake_cells)
    segments = []
    for row, column in sorted(cells):
        edges = [((column, row), (column + 1, row)),
                 ((column + 1, row), (column + 1, row + 1)),
                 ((column + 1, row + 1), (column, row + 1)),
                 ((column, row + 1), (column, row))]
        neighbours = [(row - 1, column), (row, column + 1), (row + 1, column), (row, column - 1)]
        for edge, neighbour in zip(edges, neighbours):
            if neighbour not in cells:
                segments.append(edge)
    return segments


def parametric_building(width_cm, depth_cm, height_cm, roof_height_cm, origin_xyz):
    width, depth, height, roof = map(float, (width_cm, depth_cm, height_cm, roof_height_cm))
    if width <= 0 or depth <= 0 or height <= 0 or roof < 0:
        raise ValueError("building dimensions must be positive and roof height non-negative")
    ox, oy, oz = (float(value) for value in origin_xyz)
    if not all(math.isfinite(value) for value in (ox, oy, oz)):
        raise ValueError("origin_xyz must be finite")
    x0, x1, y0, y1, z0, z1 = ox, ox + width, oy, oy + depth, oz, oz + height
    xm = (x0 + x1) / 2
    vertices = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
                (xm, y0, z1 + roof), (xm, y1, z1 + roof)]
    faces = []
    _quad(faces, 0, 3, 2, 1)       # bottom
    _quad(faces, 0, 1, 5, 4)       # near wall
    _quad(faces, 1, 2, 6, 5)       # right wall
    _quad(faces, 2, 3, 7, 6)       # far wall
    _quad(faces, 3, 0, 4, 7)       # left wall
    faces.append((4, 5, 8))         # near roof slope
    faces.append((7, 9, 6))         # far roof slope
    faces.extend(((4, 8, 9), (4, 9, 7), (0, 4, 7), (0, 7, 3)))
    return Mesh(vertices, faces)


def cave_voxel_boundary(solid, cell_cm, origin_xyz):
    cell = float(cell_cm)
    if cell <= 0 or not math.isfinite(cell):
        raise ValueError("cell_cm must be positive and finite")
    levels = [list(plane) for plane in solid]
    depth = len(levels)
    rows = len(levels[0]) if depth else 0
    cols = len(levels[0][0]) if rows else 0
    if not depth or not rows or not cols or any(len(plane) != rows or any(len(row) != cols for row in plane) for plane in levels):
        raise ValueError("solid must be a non-empty rectangular 3D grid")
    ox, oy, oz = (float(value) for value in origin_xyz)
    vertices, faces, vertex_map = [], [], {}
    directions = [((1, 0, 0), ((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0))),
                  ((-1, 0, 0), ((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1))),
                  ((0, 1, 0), ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1))),
                  ((0, -1, 0), ((0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 0, 0))),
                  ((0, 0, 1), ((0, 0, 1), (0, 1, 1), (1, 1, 1), (1, 0, 1))),
                  ((0, 0, -1), ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)))]
    def index(point):
        if point not in vertex_map:
            vertex_map[point] = len(vertices)
            vertices.append((ox + point[0] * cell, oy + point[1] * cell, oz + point[2] * cell))
        return vertex_map[point]
    for z, plane in enumerate(levels):
        for y, row in enumerate(plane):
            for x, filled in enumerate(row):
                if not filled:
                    continue
                for (dx, dy, dz), corners in directions:
                    nx, ny, nz = x + dx, y + dy, z + dz
                    if 0 <= nx < cols and 0 <= ny < rows and 0 <= nz < depth and levels[nz][ny][nx]:
                        continue
                    ids = [index((x + px, y + py, z + pz)) for px, py, pz in corners]
                    _quad(faces, *ids)
    return Mesh(vertices, faces)


def voxelise_capsule(a, b, radius_cm, cell_cm, bounds_min, bounds_max):
    a, b = tuple(map(float, a)), tuple(map(float, b))
    radius, cell = float(radius_cm), float(cell_cm)
    minimum, maximum = tuple(map(float, bounds_min)), tuple(map(float, bounds_max))
    if len(a) != 3 or len(b) != 3 or len(minimum) != 3 or len(maximum) != 3 or radius <= 0 or cell <= 0 or any(lo > hi for lo, hi in zip(minimum, maximum)):
        raise ValueError("invalid capsule or grid bounds")
    if any(not math.isfinite(value) for value in (*a, *b, radius, cell, *minimum, *maximum)):
        raise ValueError("capsule values must be finite")
    delta = tuple(b[i] - a[i] for i in range(3))
    length_squared = sum(value * value for value in delta)
    shape = [int(math.ceil((maximum[i] - minimum[i]) / cell)) for i in range(3)]
    if any(size <= 0 for size in shape):
        raise ValueError("bounds must contain at least one cell")
    result = [[[False for _ in range(shape[0])] for _ in range(shape[1])] for _ in range(shape[2])]
    for z in range(shape[2]):
        for y in range(shape[1]):
            for x in range(shape[0]):
                point = tuple(minimum[i] + (index + 0.5) * cell for i, index in enumerate((x, y, z)))
                offset = tuple(point[i] - a[i] for i in range(3))
                factor = 0.0 if length_squared == 0 else max(0.0, min(1.0, sum(offset[i] * delta[i] for i in range(3)) / length_squared))
                closest = tuple(a[i] + factor * delta[i] for i in range(3))
                result[z][y][x] = math.sqrt(sum((point[i] - closest[i]) ** 2 for i in range(3))) <= radius
    return result

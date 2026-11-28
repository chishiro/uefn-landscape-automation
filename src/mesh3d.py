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

"""Limited-volume capsule caves and their surface-query representation."""

from dataclasses import dataclass
import math
import re
from typing import Iterable, Mapping

from surface_query import Surface
from world_model import Frame, SurfaceKind

_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")


@dataclass(frozen=True)
class Capsule:
    a: tuple[float, float, float]
    b: tuple[float, float, float]
    radius_cm: float

    def __post_init__(self) -> None:
        for name, value in (("a", self.a), ("b", self.b)):
            point = tuple(float(item) for item in value)
            if len(point) != 3:
                raise ValueError(f"{name} must contain 3 values")
            object.__setattr__(self, name, point)
        radius = float(self.radius_cm)
        if radius <= 0:
            raise ValueError("radius_cm must be positive")
        object.__setattr__(self, "radius_cm", radius)


@dataclass(frozen=True)
class Cave:
    id: str
    capsules: tuple[Capsule, ...]
    description: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id or not _ID_RE.fullmatch(self.id):
            raise ValueError("id must be a non-empty string containing only letters, digits, dash, or underscore")
        capsules = tuple(self.capsules)
        if not capsules:
            raise ValueError("cave must contain at least one capsule")
        if not all(isinstance(capsule, Capsule) for capsule in capsules):
            raise ValueError("capsules must contain Capsule values")
        object.__setattr__(self, "capsules", capsules)


def _distance_to_segment(point, capsule: Capsule) -> float:
    delta = tuple(capsule.b[i] - capsule.a[i] for i in range(3))
    offset = tuple(point[i] - capsule.a[i] for i in range(3))
    length_squared = sum(value * value for value in delta)
    factor = 0.0 if length_squared == 0 else max(0.0, min(1.0, sum(offset[i] * delta[i] for i in range(3)) / length_squared))
    closest = tuple(capsule.a[i] + factor * delta[i] for i in range(3))
    return math.sqrt(sum((point[i] - closest[i]) ** 2 for i in range(3)))


def contains(cave: Cave, x: float, y: float, z: float) -> bool:
    """Return whether a world-space point is inside any capsule, including end caps."""
    return any(_distance_to_segment((float(x), float(y), float(z)), capsule) <= capsule.radius_cm
               for capsule in cave.capsules)


def vertical_extent_at(cave: Cave, x: float, y: float, z_step_cm: float = 50.0) -> list[tuple[float, float]]:
    """Sample and group cave intervals; returned ends are approximate within one z step."""
    if z_step_cm <= 0:
        raise ValueError("z_step_cm must be positive")
    minimum = min(min(capsule.a[2], capsule.b[2]) - capsule.radius_cm for capsule in cave.capsules)
    maximum = max(max(capsule.a[2], capsule.b[2]) + capsule.radius_cm for capsule in cave.capsules)
    start = math.floor(minimum / z_step_cm) * z_step_cm
    end = math.ceil(maximum / z_step_cm) * z_step_cm
    inside = []
    index = 0
    current = start
    while current <= end + 1e-9:
        if contains(cave, x, y, current):
            if not inside or index != inside[-1][1] + 1:
                inside.append([index, index])
            else:
                inside[-1][1] = index
        index += 1
        current += z_step_cm
    return [(start + first * z_step_cm, start + last * z_step_cm) for first, last in inside]


def cave_surfaces(caves: Iterable[Cave], frame: Frame, xy_grid: Iterable[tuple[int, int]],
                  stats: dict[str, int] | None = None) -> dict[tuple[int, int], list[Surface]]:
    """Create cave surfaces, evaluating each cave only in its local XY bounding box."""
    caves = tuple(caves)
    grid = [(int(u), int(v)) for u, v in xy_grid]
    grid_set = set(grid)
    per_position: dict[tuple[int, int], dict[int, list[Surface]]] = {}
    for cave_index, cave in enumerate(caves):
        minimum_x = min(min(capsule.a[0], capsule.b[0]) - capsule.radius_cm for capsule in cave.capsules)
        maximum_x = max(max(capsule.a[0], capsule.b[0]) + capsule.radius_cm for capsule in cave.capsules)
        minimum_y = min(min(capsule.a[1], capsule.b[1]) - capsule.radius_cm for capsule in cave.capsules)
        maximum_y = max(max(capsule.a[1], capsule.b[1]) + capsule.radius_cm for capsule in cave.capsules)
        margin = frame.unit_cm
        start_u = math.ceil((minimum_x - margin - frame.origin_xy_cm[0]) / frame.unit_cm)
        end_u = math.floor((maximum_x + margin - frame.origin_xy_cm[0]) / frame.unit_cm)
        start_v = math.ceil((minimum_y - margin - frame.origin_xy_cm[1]) / frame.unit_cm)
        end_v = math.floor((maximum_y + margin - frame.origin_xy_cm[1]) / frame.unit_cm)
        for v in range(start_v, end_v + 1):
            for u in range(start_u, end_u + 1):
                position = (u, v)
                if position not in grid_set:
                    continue
                if stats is not None:
                    stats["evaluated_cells"] = stats.get("evaluated_cells", 0) + 1
                x, y = frame.local_to_world(u, v)
                surfaces = []
                for floor, ceiling in vertical_extent_at(cave, x, y):
                    surfaces.extend((Surface(SurfaceKind.CAVE_FLOOR, floor, (0, 0, 1), cave.id, True),
                                     Surface(SurfaceKind.CAVE_CEILING, ceiling, (0, 0, -1), cave.id, False)))
                if surfaces:
                    per_position.setdefault(position, {})[cave_index] = surfaces
    result: dict[tuple[int, int], list[Surface]] = {}
    for position in grid:
        by_cave = per_position.get(position)
        if by_cave:
            result[position] = [surface for cave_index in range(len(caves))
                                for surface in by_cave.get(cave_index, [])]
    return result


def merge_surfaces(ground_set_positions: Mapping[tuple[int, int], list[Surface]],
                   cave_positions: Mapping[tuple[int, int], list[Surface]]) -> dict[tuple[int, int], list[Surface]]:
    """Keep every ground surface and append every cave surface at each position."""
    merged = {position: list(surfaces) for position, surfaces in ground_set_positions.items()}
    for position, surfaces in cave_positions.items():
        merged.setdefault(position, []).extend(surfaces)
    return merged

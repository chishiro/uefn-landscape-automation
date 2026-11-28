"""Surface queries for the shared offline world model."""

from dataclasses import dataclass
import math
from typing import Iterable, Mapping

from world_model import Frame, SurfaceKind


@dataclass(frozen=True)
class Surface:
    kind: SurfaceKind
    height_cm: float
    normal: tuple[float, float, float]
    object_id: str | None
    standable: bool


class SurfaceNotFound(ValueError):
    """Raised when a surface query has no matching result."""


class SurfaceSet:
    def __init__(self, surfaces_by_position: Mapping[tuple[int, int], list[Surface]], frame: Frame):
        self._surfaces = {
            (int(u), int(v)): sorted(list(surfaces), key=lambda surface: surface.height_cm)
            for (u, v), surfaces in surfaces_by_position.items()
        }
        self.frame = frame

    def query_at(self, x_cm: float, y_cm: float) -> list[Surface]:
        u, v = self.frame.world_to_local(x_cm, y_cm)
        position = (round(u), round(v))
        if not math.isclose(u, position[0], abs_tol=1e-9) or not math.isclose(v, position[1], abs_tol=1e-9):
            return []
        return list(self._surfaces.get(position, []))

    def filter(self, surfaces: Iterable[Surface], kinds: Iterable[SurfaceKind] | None = None,
               min_height_cm: float | None = None, max_height_cm: float | None = None,
               standable_only: bool = False) -> list[Surface]:
        allowed_kinds = set(kinds) if kinds is not None else None
        return [surface for surface in surfaces
                if (allowed_kinds is None or surface.kind in allowed_kinds)
                and (min_height_cm is None or surface.height_cm >= min_height_cm)
                and (max_height_cm is None or surface.height_cm <= max_height_cm)
                and (not standable_only or surface.standable)]

    def nearest_standable(self, x_cm: float, y_cm: float,
                          kinds: Iterable[SurfaceKind] | None = None,
                          min_height_cm: float | None = None,
                          max_height_cm: float | None = None, *,
                          reference_height_cm: float | None = None) -> Surface:
        surfaces = self.filter(self.query_at(x_cm, y_cm), kinds, min_height_cm, max_height_cm, True)
        if not surfaces:
            raise SurfaceNotFound("No matching standable surface at the requested position")
        reference = surfaces[0].height_cm if reference_height_cm is None else reference_height_cm
        return min(surfaces, key=lambda surface: abs(surface.height_cm - reference))


class HeightmapGround:
    def __init__(self, samples: list[list[int]], transform: Mapping[str, object], frame: Frame):
        if not samples or not samples[0] or any(len(row) != len(samples[0]) for row in samples):
            raise ValueError("samples must be a non-empty rectangular 2D list")
        scale_x, scale_y, scale_z = (float(value) for value in transform["scale_xyz_cm"])
        location_z_cm = float(transform["location_z_cm"])
        rows, columns = len(samples), len(samples[0])

        def height(sample: int) -> float:
            # This arithmetic must match landscape_tool._world_height.
            return location_z_cm + (sample - 32768) * scale_z / 128

        def sample_height(row: int, column: int) -> float:
            return height(samples[max(0, min(rows - 1, row))][max(0, min(columns - 1, column))])

        positions: dict[tuple[int, int], list[Surface]] = {}
        for row in range(rows):
            for column in range(columns):
                dx = (sample_height(row, column + 1) - sample_height(row, column - 1)) / (2 * scale_x)
                dy = (sample_height(row + 1, column) - sample_height(row - 1, column)) / (2 * scale_y)
                length = math.sqrt(dx * dx + dy * dy + 1.0)
                positions[(column, row)] = [Surface(
                    SurfaceKind.GROUND, height(samples[row][column]),
                    (-dx / length, -dy / length, 1.0 / length), None, True)]
        self.surface_set = SurfaceSet(positions, frame)

    def query_at(self, x_cm: float, y_cm: float) -> list[Surface]:
        return self.surface_set.query_at(x_cm, y_cm)

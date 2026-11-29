"""Surface queries for the shared offline world model."""

from dataclasses import dataclass
import math
from typing import Iterable, Mapping

from world_model import Frame, SurfaceKind
from coords import sample_to_cm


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
    def __init__(self, samples: list[list[int]], transform: Mapping[str, object], frame: Frame,
                 row_zero_world_y: str = "min"):
        if not samples or not samples[0] or any(len(row) != len(samples[0]) for row in samples):
            raise ValueError("samples must be a non-empty rectangular 2D list")
        scale_x, scale_y, scale_z = (float(value) for value in transform["scale_xyz_cm"])
        location_z_cm = float(transform["location_z_cm"])
        rows, columns = len(samples), len(samples[0])
        if row_zero_world_y not in ("min", "max"):
            raise ValueError("row_zero_world_y must be 'min' or 'max'")

        def height(sample: int) -> float:
            # This arithmetic must match landscape_tool._world_height.
            return sample_to_cm(sample, location_z_cm, scale_z)

        def sample_height(row: int, column: int) -> float:
            return height(samples[max(0, min(rows - 1, row))][max(0, min(columns - 1, column))])

        self._samples, self._rows, self._columns = samples, rows, columns
        self._height, self._sample_height = height, sample_height
        self._scale_x, self._scale_y = scale_x, scale_y
        self._row_zero_world_y, self.frame = row_zero_world_y, frame
        self._transform = {"scale_xyz_cm": [scale_x, scale_y, scale_z], "location_z_cm": location_z_cm}

    @property
    def transform(self) -> dict[str, object]:
        return dict(self._transform)

    @property
    def samples(self) -> list[list[int]]:
        return self._samples

    def set_samples(self, samples: list[list[int]]) -> None:
        if not samples or not samples[0] or any(len(row) != len(samples[0]) for row in samples):
            raise ValueError("samples must be a non-empty rectangular 2D list")
        if len(samples) != self._rows or len(samples[0]) != self._columns:
            raise ValueError("updated samples must keep the original dimensions")
        self._samples = samples

        def sample_height(row: int, column: int) -> float:
            return self._height(samples[max(0, min(self._rows - 1, row))][max(0, min(self._columns - 1, column))])

        self._sample_height = sample_height

    def query_at(self, x_cm: float, y_cm: float) -> list[Surface]:
        u, v = self.frame.world_to_local(x_cm, y_cm)
        if not (0 <= u <= self._columns - 1 and 0 <= v <= self._rows - 1):
            return []
        column = math.floor(u)
        fu = u - column
        if self._row_zero_world_y == "min":
            local_row = math.floor(v)
            fv = v - local_row
            row = local_row
        else:
            source_row = self._rows - 1 - v
            row = math.floor(source_row)
            fv = source_row - row
        def interp(row_offset, col_offset):
            return ((1-fu)*(1-fv)*self._sample_height(row_offset, column+col_offset) + fu*(1-fv)*self._sample_height(row_offset, column+col_offset+1) + (1-fu)*fv*self._sample_height(row_offset+1, column+col_offset) + fu*fv*self._sample_height(row_offset+1, column+col_offset+1))
        height = interp(row, 0)
        dx = (self._sample_height(row, min(self._columns-1, column+1)) - self._sample_height(row, max(0, column-1))) / (2 * self._scale_x)
        row_dz = (self._sample_height(min(self._rows-1,row+1), column) - self._sample_height(max(0,row-1), column)) / (2 * self._scale_y)
        dy = row_dz if self._row_zero_world_y == "min" else -row_dz
        length = math.sqrt(dx * dx + dy * dy + 1.0)
        return [Surface(SurfaceKind.GROUND, height,
                        (-dx / length, -dy / length, 1.0 / length), None, True)]

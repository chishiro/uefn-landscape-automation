"""Unified queries over the world's independently generated surface sources."""

from dataclasses import dataclass
import math
from typing import Iterable, Protocol

from surface_query import Surface, SurfaceNotFound
from world_model import ObjectRecord, SurfaceKind, footprint_world_geometry


@dataclass(frozen=True)
class RegisteredSurface:
    kind: SurfaceKind
    height_cm: float
    normal: tuple[float, float, float]
    object_id: str | None
    standable: bool
    source: str


class SurfaceSource(Protocol):
    name: str

    def surfaces_at(self, x_cm: float, y_cm: float) -> list[RegisteredSurface]: ...


def _registered(surface: Surface, source: str) -> RegisteredSurface:
    return RegisteredSurface(surface.kind, surface.height_cm, surface.normal,
                             surface.object_id, surface.standable, source)


class HeightmapGroundSource:
    name = "heightmap_ground"

    def __init__(self, ground): self.ground = ground

    def surfaces_at(self, x_cm, y_cm):
        return [_registered(item, self.name) for item in self.ground.query_at(x_cm, y_cm)]


class CaveSurfaceSource:
    name = "caves"

    def __init__(self, surfaces, frame):
        self.surfaces, self.frame = surfaces, frame

    def surfaces_at(self, x_cm, y_cm):
        u, v = self.frame.world_to_local(x_cm, y_cm)
        if round(u) != u or round(v) != v:
            return []
        return [_registered(item, self.name) for item in self.surfaces.get((round(u), round(v)), [])]


class WaterSurfaceSource(CaveSurfaceSource):
    name = "water"


class BridgeDeckSource(CaveSurfaceSource):
    name = "bridges"


class ObjectSurfaceSource:
    name = "objects"

    def __init__(self, objects: Iterable[ObjectRecord], tolerance_cm: float = 1e-9,
                 surface_kind: SurfaceKind | None = SurfaceKind.BUILDING_ROOF):
        self.objects, self.tolerance_cm, self.surface_kind = tuple(objects), tolerance_cm, surface_kind

    def surfaces_at(self, x_cm, y_cm, exclude_object_id=None):
        result = []
        for obj in self.objects:
            if obj.id == exclude_object_id or obj.height_cm <= 0:
                continue
            geometry = footprint_world_geometry(obj.position_cm, obj.rotation_deg, obj.scale,
                                                obj.pivot_offset_cm, obj.footprint_half_extent_cm)
            cx, cy = geometry["center_cm"][:2]
            dx, dy = x_cm - cx, y_cm - cy
            angle = -math.radians(obj.rotation_deg[2])
            local_x = dx * math.cos(angle) - dy * math.sin(angle)
            local_y = dx * math.sin(angle) + dy * math.cos(angle)
            scale_x, scale_y = obj.scale[0], obj.scale[1]
            local_hx = obj.footprint_half_extent_cm[0] * scale_x
            local_hy = obj.footprint_half_extent_cm[1] * scale_y
            if abs(local_x) > local_hx + self.tolerance_cm or abs(local_y) > local_hy + self.tolerance_cm:
                continue
            kind = self.surface_kind
            if kind is None:
                kind = SurfaceKind.BRIDGE_DECK if obj.kind == "bridge" else SurfaceKind.BUILDING_FLOOR
            if kind is None:
                continue
            result.append(RegisteredSurface(kind, obj.position_cm[2] + obj.pivot_offset_cm[2] +
                                            obj.height_cm * obj.scale[2],
                                            (0.0, 0.0, 1.0), obj.id, True, self.name))
        return result


class SurfaceRegistry:
    def __init__(self, sources: Iterable[SurfaceSource] = ()):
        self.sources = list(sources)

    def query(self, x_cm, y_cm, kinds=None, reference_height_cm=None, direction="down",
              standable_only=False, limit=None, exclude_object_id=None):
        if direction not in ("down", "up"):
            raise ValueError("direction must be 'down' or 'up'")
        allowed = set(kinds) if kinds is not None else None
        surfaces = []
        for source in self.sources:
            try:
                source_surfaces = source.surfaces_at(x_cm, y_cm, exclude_object_id)
            except TypeError:
                source_surfaces = source.surfaces_at(x_cm, y_cm)
            surfaces.extend(surface for surface in source_surfaces
                            if (exclude_object_id is None or surface.object_id != exclude_object_id)
                            and (allowed is None or surface.kind in allowed)
                            and (not standable_only or surface.standable))
        if reference_height_cm is not None:
            if direction == "down":
                surfaces = [s for s in surfaces if s.height_cm <= reference_height_cm]
            else:
                surfaces = [s for s in surfaces if s.height_cm >= reference_height_cm]
        surfaces.sort(key=lambda s: s.height_cm, reverse=direction == "down")
        return surfaces[:limit] if limit is not None else surfaces

    def nearest_standable(self, x_cm, y_cm, reference_height_cm, kinds=None,
                          terrain_min_z_cm=None, exclude_object_id=None):
        surfaces = self.query(x_cm, y_cm, kinds=kinds, standable_only=True,
                              exclude_object_id=exclude_object_id)
        if terrain_min_z_cm is not None:
            surfaces = [surface for surface in surfaces if surface.height_cm >= terrain_min_z_cm
                        or surface.kind not in (SurfaceKind.GROUND, SurfaceKind.CAVE_FLOOR,
                                                SurfaceKind.BUILDING_FLOOR, SurfaceKind.BRIDGE_DECK)]
        if not surfaces:
            raise SurfaceNotFound("No matching standable surface at the requested position")
        return min(surfaces, key=lambda s: abs(s.height_cm - reference_height_cm))


def build_surface_registry(ground, frame, cave_surfaces=None, water_surfaces=None,
                           bridge_surfaces=None, objects=()):
    """Assemble the canonical surface lookup used by world operations."""
    sources = [HeightmapGroundSource(ground)]
    if cave_surfaces:
        sources.append(CaveSurfaceSource(cave_surfaces, frame))
    if water_surfaces:
        sources.append(WaterSurfaceSource(water_surfaces, frame))
    if bridge_surfaces:
        sources.append(BridgeDeckSource(bridge_surfaces, frame))
    if objects:
        sources.append(ObjectSurfaceSource(objects, surface_kind=None))
    return SurfaceRegistry(sources)


def check_surface_consistency(registry: SurfaceRegistry, sample_points, tolerance_cm: float = 1.0):
    mismatches = []
    for point in sample_points:
        surfaces = [s for s in registry.query(*point) if s.standable]
        if len(surfaces) < 2:
            continue
        if max(s.height_cm for s in surfaces) - min(s.height_cm for s in surfaces) > tolerance_cm:
            mismatches.append(point)
    return mismatches

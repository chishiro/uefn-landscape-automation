import pytest

from surface_query import HeightmapGround, Surface, SurfaceNotFound, SurfaceSet
from surface_registry import (CaveSurfaceSource, HeightmapGroundSource, ObjectSurfaceSource,
                               SurfaceRegistry, WaterSurfaceSource, BridgeDeckSource,
                               RegisteredSurface, check_surface_consistency)
from world_model import Frame, ObjectRecord, SurfaceKind


def source(kind, height, standable=True, name="fixture"):
    return type("S", (), {"name": name, "surfaces_at": lambda self, x, y: [RegisteredSurface(kind, height, (0, 0, 1), None, standable, name)]})()


def test_ground_and_cave_and_directions():
    registry = SurfaceRegistry([source(SurfaceKind.GROUND, 100), source(SurfaceKind.CAVE_FLOOR, 20)])
    assert [s.height_cm for s in registry.query(0, 0, reference_height_cm=100)] == [100, 20]
    assert [s.height_cm for s in registry.query(0, 0, reference_height_cm=0, direction="up")] == [20, 100]


def test_roof_nearest_water_bridge_and_reference_filters():
    building = ObjectRecord("house", "building", (0, 0, 0), (0, 0, 0), (1, 1, 1), footprint_half_extent_cm=(10, 10), height_cm=200)
    registry = SurfaceRegistry([source(SurfaceKind.GROUND, 0), ObjectSurfaceSource([building]), source(SurfaceKind.WATER_SURFACE, 50, False), source(SurfaceKind.BRIDGE_DECK, 100, True)])
    assert [s.kind for s in registry.query(0, 0, reference_height_cm=250, direction="down")] == [SurfaceKind.BUILDING_ROOF, SurfaceKind.BRIDGE_DECK, SurfaceKind.WATER_SURFACE, SurfaceKind.GROUND]
    assert registry.nearest_standable(0, 0, 190).kind == SurfaceKind.BUILDING_ROOF
    assert registry.query(0, 0, reference_height_cm=50, direction="up")[0].height_cm == 50
    assert all(s.source for s in registry.query(0, 0))
    assert not SurfaceRegistry().query(999, 999)
    with pytest.raises(SurfaceNotFound): SurfaceRegistry([source(SurfaceKind.WATER_SURFACE, 2, False)]).nearest_standable(0, 0, 0)


def test_consistency_reports_mismatch_and_flat_world_is_clean():
    mismatch = SurfaceRegistry([source(SurfaceKind.GROUND, 0, name="ground"), source(SurfaceKind.BRIDGE_DECK, 10, name="bridge")])
    flat = SurfaceRegistry([source(SurfaceKind.GROUND, 0, name="ground"), source(SurfaceKind.BRIDGE_DECK, 0, name="bridge")])
    assert check_surface_consistency(mismatch, [(1, 2)]) == [(1, 2)]
    assert check_surface_consistency(flat, [(1, 2)]) == []

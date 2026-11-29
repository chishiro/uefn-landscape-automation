from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from constraints import Tolerance, validate_world
from correction import correct_world
from placement import place_objects
from revalidate import revalidate_loop
from surface_query import HeightmapGround, Surface
from surface_registry import (BridgeDeckSource, CaveSurfaceSource, HeightmapGroundSource,
                              ObjectSurfaceSource, RegisteredSurface, SurfaceRegistry,
                              WaterSurfaceSource)
from world_model import Frame, ObjectRecord, SurfaceKind


def _world():
    frame = Frame((0, 0), 100)
    ground = HeightmapGround([[32768] * 3 for _ in range(3)],
                             {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, frame)
    one = {(1, 1): [Surface(SurfaceKind.CAVE_FLOOR, 100, (0, 0, 1), "cave-1", True)]}
    water = {(0, 0): [Surface(SurfaceKind.WATER_SURFACE, 0, (0, 0, 1), "lake-1", False)]}
    bridge = {(2, 1): [Surface(SurfaceKind.BRIDGE_DECK, 200, (0, 0, 1), "bridge-1", True)]}
    building = ObjectRecord("building-1", "building", (100, 100, 300), (0, 0, 0), (1, 1, 1),
                             footprint_half_extent_cm=(10, 10), height_cm=100)
    registry = SurfaceRegistry([HeightmapGroundSource(ground), CaveSurfaceSource(one, frame),
                                WaterSurfaceSource(water, frame), BridgeDeckSource(bridge, frame),
                                ObjectSurfaceSource([building], surface_kind=SurfaceKind.BUILDING_FLOOR)])
    return frame, ground, registry, building


def test_registry_wiring_supports_all_surface_kinds_and_ids():
    _, _, registry, _ = _world()
    points = [(100, 100), (0, 0), (200, 100)]
    result = [item for point in points for item in registry.query(*point)]
    assert {item.kind for item in result} >= {SurfaceKind.GROUND, SurfaceKind.CAVE_FLOOR,
                                               SurfaceKind.WATER_SURFACE, SurfaceKind.BRIDGE_DECK,
                                               SurfaceKind.BUILDING_FLOOR}
    assert {item.object_id for item in result} >= {None, "cave-1", "lake-1", "bridge-1", "building-1"}


def test_placement_records_registry_surface_source():
    frame, ground, registry, _ = _world()
    records, report = place_objects(ground, [{"kind": "building", "count": 1}], 3,
                                    (0, 0, 200, 200), 0, (), frame=frame, registry=registry)
    assert records and report["entries"][0]["surface_source"] == "objects"


def test_correction_and_revalidation_use_registry_for_bridge_contact():
    frame, ground, registry, _ = _world()
    record = ObjectRecord("bridge-object", "bridge", (200, 100, 200), (0, 0, 0), (1, 1, 1),
                          footprint_half_extent_cm=(0, 0), height_cm=20)
    result = correct_world([record], [[32768] * 3 for _ in range(3)],
                           {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, frame, 0,
                           {record.id: Tolerance(allow_float=True)}, (), registry=registry)
    assert not result["before"]["violations"][record.id]
    checked = revalidate_loop([record], ground, {record.id: Tolerance(allow_float=True)}, 0, (), registry=registry)
    assert checked.passed


def test_heightmap_only_validation_is_unchanged():
    frame, ground, _, _ = _world()
    record = ObjectRecord("x", "building", (0, 0, 100), (0, 0, 0), (1, 1, 1), height_cm=10)
    assert validate_world([record], ground, 0, ()) == validate_world([record], ground, 0, (), registry=None)

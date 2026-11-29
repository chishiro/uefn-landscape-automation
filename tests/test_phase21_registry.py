from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from surface_registry import RegisteredSurface, SurfaceRegistry
from world_model import SurfaceKind


def test_registry_resolves_surface_kinds_and_ids():
    values = [
        RegisteredSurface(SurfaceKind.GROUND, 0, (0, 0, 1), None, True, "ground"),
        RegisteredSurface(SurfaceKind.CAVE_FLOOR, 1, (0, 0, 1), "cave-1", True, "cave"),
        RegisteredSurface(SurfaceKind.WATER_SURFACE, 2, (0, 0, 1), "water-1", False, "water"),
        RegisteredSurface(SurfaceKind.BRIDGE_DECK, 3, (0, 0, 1), "bridge-1", True, "bridge"),
        RegisteredSurface(SurfaceKind.BUILDING_FLOOR, 4, (0, 0, 1), "building-1", True, "building"),
    ]
    class Source:
        name = "test"
        def surfaces_at(self, x, y): return values
    result = SurfaceRegistry([Source()]).query(0, 0)
    assert {item.kind for item in result} == {item.kind for item in values}
    assert {item.object_id for item in result} == {None, "cave-1", "water-1", "bridge-1", "building-1"}

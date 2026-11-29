import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from world_model import footprint_world_geometry


def test_shared_footprint_transform_rotation_scale_pivot_and_aabb():
    result = footprint_world_geometry((10, 20, 30), (0, 0, 90), (2, 3, 4), (5, 6, 7), (10, 20))
    assert result["half_extents_cm"][0] == 60 and abs(result["half_extents_cm"][1] - 20) < 1e-9
    assert result["center_cm"] == (15, 26, 37)
    xs = [corner[0] for corner in result["corners_xy"]]
    assert result["aabb_xy"][0] <= min(xs) and result["aabb_xy"][2] >= max(xs)

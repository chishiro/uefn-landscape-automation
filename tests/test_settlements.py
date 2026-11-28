import sys
sys.path.insert(0, "src")
from surface_query import HeightmapGround
from world_model import Frame
from settlements import place_settlement

def test_settlement_is_disc_spaced_and_safe():
    samples = [[32768] * 15 for _ in range(15)]
    ground = HeightmapGround(samples, {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, Frame((0, 0), 100))
    records, report = place_settlement(ground, (700, 700), 600, 4, 5, -1000, (), 200)
    assert report["requested"] == 4
    assert all((r.position_cm[0]-700)**2 + (r.position_cm[1]-700)**2 <= 600**2 for r in records)
    assert all(r.id.startswith("settlement-building-") for r in records)
    assert all(((a.position_cm[0]-b.position_cm[0])**2 + (a.position_cm[1]-b.position_cm[1])**2) ** .5 >= 200 for i, a in enumerate(records) for b in records[i+1:])

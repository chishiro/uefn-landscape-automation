import sys
sys.path.insert(0, "src")
from waterfalls import find_waterfalls

def test_stepped_channel():
    heights = [[10, 10, 10], [10, 20, 10], [10, 12, 10]]
    dirs = [[-1] * 3 for _ in range(3)]; dirs[1][1] = 6
    assert find_waterfalls({(1, 1)}, heights, dirs, 1, 5, 3) == [{"position": [1, 1], "drop_m": 8}]


import sys

sys.path.insert(0, str(__file__).rsplit("\\tests\\", 1)[0] + "\\src")

from batch_terrain import apply_terrain_edit
from feature_regen import regenerate_full, regenerate_local
from features import Feature, FeatureSet, apply_features
from world_model import Frame


def _grid(size=257):
    return [[32768] * size for _ in range(size)]


def _mountain(fid="peak", center=(0, 0), radius=400, amount=100):
    return Feature(fid, "mountain", center, radius, amount, seed=3, extra={})


def test_apply_features_window_matches_full_inside_and_preserves_outside():
    base = _grid(17)
    frame = Frame((-800, -800), 100)
    features = FeatureSet([_mountain(center=(0, 0), radius=500)])
    full = apply_features(base, features, frame, 100)
    window = (5, 11, 5, 11)
    local = apply_features(base, features, frame, 100, window=window)
    for row in range(17):
        for column in range(17):
            assert local[row][column] == (full[row][column] if 5 <= row <= 11 and 5 <= column <= 11 else base[row][column])


def test_small_window_counts_at_most_81_cells_and_matches_full():
    base = _grid()
    frame = Frame((-12800, -12800), 100)
    features = FeatureSet([_mountain(radius=300)])
    stats = {}
    local = apply_features(base, features, frame, 100, window=(124, 132, 124, 132), stats=stats)
    full = apply_features(base, features, frame, 100)
    assert stats["visited_cells"] <= 81
    assert stats["evaluated_cells"] <= 81
    assert local[128][128] == full[128][128]


def test_local_regeneration_visits_far_fewer_cells_and_matches_full():
    base = _grid()
    frame = Frame((-12800, -12800), 100)
    before = FeatureSet([_mountain(center=(-5000, -5000))])
    after = before.move("peak", (0, 0))
    stats = {}
    local = regenerate_local(base, before, after, frame=frame, unit_cm=100, previous=regenerate_full(base, before, frame=frame, unit_cm=100), stats=stats)
    full = regenerate_full(base, after, frame=frame, unit_cm=100)
    assert stats["visited_cells"] < (257 * 257) / 10
    assert local == full


def test_overlapping_features_and_manual_edits_preserve_order_and_match_full():
    base = _grid(33)
    frame = Frame((-1600, -1600), 100)
    features = FeatureSet([_mountain("first", (0, 0), 700, 80), _mountain("second", (200, 0), 700, 60)])
    edit = {"shape": "raise", "centre_xy": [0, 0], "radius_cm": 100, "amount_cm": 100}
    stats = {}
    local = regenerate_local(base, FeatureSet(), features, [edit], frame=frame, unit_cm=100, stats=stats)
    assert local == regenerate_full(base, features, [edit], frame=frame, unit_cm=100)


def test_feature_outside_window_is_not_evaluated():
    base = _grid(17)
    frame = Frame((-800, -800), 100)
    stats = {}
    apply_features(base, FeatureSet([_mountain("outside", (700, 700), 100)]), frame, 100,
                   window=(0, 4, 0, 4), stats=stats)
    assert stats["evaluated_by_feature"]["outside"] == 0


def test_edge_window_reads_neighbours_like_full_application():
    base = _grid(17)
    frame = Frame((-800, -800), 100)
    features = FeatureSet([_mountain(center=(-700, -700), radius=300)])
    full = apply_features(base, features, frame, 100)
    local = apply_features(base, features, frame, 100, window=(0, 3, 0, 3))
    assert [row[:4] for row in local[:4]] == [row[:4] for row in full[:4]]


def test_apply_terrain_edit_window_and_stats():
    base = _grid(9)
    frame = Frame((-400, -400), 100)
    stats = {}
    local, patch = apply_terrain_edit(base, {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}, frame,
                                      {"shape": "raise", "centre_xy": [0, 0], "radius_cm": 0, "amount_cm": 100},
                                      window=(4, 4, 4, 4), stats=stats)
    assert stats["visited_cells"] == 1
    assert stats["written_cells"] == 1
    assert patch == [[4, 4, 32768, 32896]]

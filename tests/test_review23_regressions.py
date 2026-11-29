"""Regression coverage for independently reviewed Phase 23 edge cases."""
import json
from dataclasses import replace

from batch_edit import execute_batch
from feature_regen import regenerate_full, regenerate_local
from features import Feature, FeatureSet
from heightmap_png import read_heightmap
from test_feature_regeneration import _build, _request
from world_model import Frame


def test_linear_ridge_add_and_remove_matches_reference():
    base = [[32768] * 65 for _ in range(65)]
    frame = Frame((-3200, -3200), 100)
    ridge = Feature('ridge', 'ridge', (0, 0), 200, 100, extra={
        'ridge_start_cm': [-2000, 0], 'ridge_end_cm': [2000, 0]})
    features = FeatureSet([ridge])
    full = regenerate_full(base, features, frame=frame)
    assert regenerate_local(base, FeatureSet(), features, frame=frame, previous=base) == full
    assert regenerate_local(base, features, FeatureSet(), frame=frame, previous=full) == base


def test_lake_reference_height_dependency_expands_regeneration():
    base = [[32768] * 65 for _ in range(65)]
    frame = Frame((-3200, -3200), 100)
    peak = Feature('peak', 'mountain', (0, 0), 300, 80)
    lake = Feature('lake', 'lake', (0, 0), 1500, 200)
    before = FeatureSet([peak, lake])
    after = FeatureSet([replace(peak, amount_samples=150), lake])
    old = regenerate_full(base, before, frame=frame)
    assert regenerate_local(base, before, after, frame=frame, previous=old) == regenerate_full(base, after, frame=frame)


def test_local_without_previous_retains_unchanged_distant_features():
    base = [[32768] * 65 for _ in range(65)]
    frame = Frame((-3200, -3200), 100)
    before = FeatureSet([Feature('a', 'mountain', (-2000, 0), 300, 100), Feature('b', 'mountain', (2000, 0), 300, 100)])
    after = before.resize('a', 500)
    assert regenerate_local(base, before, after, frame=frame) == regenerate_full(base, after, frame=frame)


def test_feature_move_translates_ridge_endpoints():
    ridge = Feature('ridge', 'ridge', (0, 0), 100, 100, extra={'ridge_start_cm': [-500, 0], 'ridge_end_cm': [500, 0]})
    moved = FeatureSet([ridge]).move('ridge', (100, 200)).features[0]
    assert moved.extra['ridge_start_cm'] == [-400, 200]
    assert moved.extra['ridge_end_cm'] == [600, 200]


def test_batch_repair_cannot_change_unrelated_object_even_if_marked_repaired(tmp_path, monkeypatch):
    _build(tmp_path)
    objects = tmp_path / 'objects.json'
    data = json.loads(objects.read_text())
    data['objects'] = [{'id':'far','kind':'building','position_cm':[2000,2000,0], 'rotation_deg':[0,0,0], 'scale':[1,1,1], 'footprint_half_extent_cm':[0,0], 'height_cm':50}]
    objects.write_text(json.dumps(data))
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    def repair(records, *args, **kwargs):
        return [replace(records[0], position_cm=(2100, 2000, 0))], ['far'], []
    monkeypatch.setattr('batch_edit.repair_after_terrain', repair)
    result = execute_batch(tmp_path, _request({'op':'terrain_edit','shape':'raise','centre_xy':[0,0], 'radius_cm':100,'amount_cm':1}))
    assert result['error']['code'] == 'neighbour_changed'
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()} == before


def test_linear_ridge_batch_matches_full(tmp_path):
    _build(tmp_path)
    ridge = Feature('ridge', 'ridge', (0, 0), 200, 100, extra={'ridge_start_cm': [-2000, 0], 'ridge_end_cm': [2000, 0]})
    fs = FeatureSet([ridge])
    result = execute_batch(tmp_path, _request({'op':'feature_add', 'feature':fs.to_dict()['features'][0]}))
    assert result['status'] == 'committed'
    base = read_heightmap(tmp_path / 'base_terrain.png')[0]
    assert read_heightmap(tmp_path / 'heightmap.png')[0] == regenerate_full(base, fs, frame=Frame((-3200,-3200),100))

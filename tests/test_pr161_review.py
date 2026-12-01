"""Independent regression reproductions for main(8), PR #161 review.
Copy into tests/; these checks express fail-closed offline contracts.
"""
import copy
import json
import pytest
from infra_plan import apply_diff, diff_plans
from mcp_sim import apply_sync
from world_audit import audit_diff
from incremental_pcg import plan_incremental_regeneration
from pcg_bridge import BridgeRegion, snapshot_from_grids
from pcg_plan import PlanRequest, Placement, plan, validate_plan_safety
from asset_catalog import AssetCatalog, AssetEntry, CollisionShape, PlacementRule
from pcg_presets import PresetLibrary, Preset, SeedPolicy
from asset_replacement import plan_replacement
from landscape_tool import main
from agent_ops import run_operation
from world_pipeline import run_pipeline
from seam_check import check_seams
from terrain_suitability import rank_regions


def test_infra_unmarked_saved_record_is_protected():
    state = {'a': {'value': 1}}
    original = copy.deepcopy(state)
    with pytest.raises(ValueError):
        apply_diff(state, {'remove': {'a': {'owner': 'TOOL_MANAGED'}}}, False)
    assert state == original


def test_infra_diff_reports_existing_manual_update_as_conflict():
    result = diff_plans([{'segment_id': 'a', 'owner': 'USER_MANUAL'}],
                        [{'segment_id': 'a', 'owner': 'TOOL_MANAGED'}])
    assert 'a' in result['conflicts'] and not result['update']


def test_infra_malformed_keys_do_not_leave_partial_changes():
    state = {'a': {'owner': 'TOOL_MANAGED'}}
    original = copy.deepcopy(state)
    with pytest.raises((ValueError, TypeError)):
        apply_diff(state, {'remove': {'a': state['a']}, 'add': {1: {'owner': 'TOOL_MANAGED'}, 'b': {'owner': 'TOOL_MANAGED'}}}, False)
    assert state == original


def test_mcp_apply_rejects_manual_before_update():
    result = {'update': [{'stable_id': 'a', 'before': {'stable_id': 'a', 'owner': 'USER_MANUAL'}, 'after': {'stable_id': 'a', 'owner': 'TOOL_MANAGED'}}]}
    with pytest.raises(ValueError):
        apply_sync(result, False)


def test_audit_rejects_contradictory_owner():
    result = audit_diff({'update': {'a': {'owner': 'TOOL_MANAGED', 'managed_by': 'user'}}})
    assert result['verdict'] == 'fail'


def test_audit_cannot_understate_object_count():
    result = audit_diff({'add': {'a': {'owner': 'TOOL_MANAGED'}, 'b': {'owner': 'TOOL_MANAGED'}}, 'changed_objects': 0}, {'max_changed_objects': 1})
    assert result['verdict'] == 'fail'


def test_agent_audit_keeps_revision_check():
    result = run_operation('phase35_audit', {'request': {'diff': {}, 'revision': 2, 'expected_revision': 1}})
    assert result['verdict'] == 'fail'


def test_incremental_pcg_conflicting_owner_is_protected():
    result = plan_incremental_regeneration(BridgeRegion(0,0,100,100), [{'stable_id': 'a', 'x_cm': 1, 'y_cm': 1, 'owner': 'PCG_GENERATED', 'managed_by': 'user'}], [], 1, 1)
    assert result['conflict_count'] == 1 and not result['regenerated_count']


def pcg_setup():
    snap = snapshot_from_grids(1,1,BridgeRegion(0,0,100,100), [[0]*2 for _ in range(2)], [[0]*2 for _ in range(2)], [['forest']*2 for _ in range(2)], [[100]*2 for _ in range(2)], 100)
    lib = PresetLibrary(); lib.add(Preset('p','P','',frozenset({'forest'}),(0,90),0,4000000,('prop',),1,SeedPolicy.FIXED,1))
    cat = AssetCatalog(); cat.add(AssetEntry('a','prop','/a',(1,1,1),(0,0,0),CollisionShape.NONE,PlacementRule(0,90,frozenset({'forest'}),0)))
    return snap,lib,cat


def test_pcg_plan_stays_inside_region():
    snap,lib,cat = pcg_setup()
    result = plan(PlanRequest(snap,lib,cat,1,1,4000000))
    assert all(0 <= p.x_cm <= 100 and 0 <= p.y_cm <= 100 for p in result)


def test_pcg_validation_blocks_manual_overlap_at_zero_spacing():
    assert not validate_plan_safety([Placement('a',50,50,'a','p',0)], [{'stable_id':'manual','owner':'USER_MANUAL','x_cm':50,'y_cm':50}])


def test_pcg_validation_rejects_duplicate_positions():
    assert not validate_plan_safety([Placement('a',0,0,'a','p',0),Placement('b',0,0,'a','p',0)], [])


def replacement_request(count=1):
    return {'placements':[{'stable_id':str(i),'asset_id':'old','x_cm':i,'y_cm':0,'managed_by':'pcg'} for i in range(count)], 'old_asset_id':'old','new_asset_id':'new','catalog':{'new':{'pivot_cm':[0,0,0],'dimensions_cm':[1,1,1],'collision':'none'}},'ground_height_cm':0,'revision':1,'expected_revision':1}


def test_replacement_conflicting_owner_is_protected():
    req=replacement_request(); req['placements'][0]['owner']='BOGUS'
    result=plan_replacement(req['placements'],'old','new',req['catalog'],lambda x,y:0,1,1)
    assert not result['changes'] and result['conflicts']


def test_replacement_apply_requires_revision(tmp_path):
    req=replacement_request(); del req['revision']; del req['expected_revision']
    source=tmp_path/'request.json'; source.write_text(json.dumps(req)); out=tmp_path/'out.json'
    assert main(['replace-asset','--request',str(source),'--apply','--output',str(out)]) != 0
    assert not out.exists()


def test_replacement_apply_writes_full_plan_not_summary(tmp_path):
    req=replacement_request(25)
    source=tmp_path/'request.json'; source.write_text(json.dumps(req)); out=tmp_path/'out.json'
    assert main(['replace-asset','--request',str(source),'--apply','--output',str(out)]) == 0
    assert len(json.loads(out.read_text())) == 25


def test_pipeline_propagates_world_build_failure(tmp_path):
    config={'width':9,'height':9,'seed':7,'terrain':{'type':'plains'},'transform':{'origin_xy_cm':[0,0],'scale_xyz_cm':[100,100,100],'location_z_cm':0},'sea_level_sample':65535,'placements':[{'kind':'tree','count':1,'footprint_half_extent_cm':[10,10],'min_water_margin_cm':10,'min_spacing_cm':0}]}
    result=run_pipeline(config, str(tmp_path/'world'))
    assert result['steps']['build']['passed'] is False
    assert result['status']=='fail'


def test_seam_nonfinite_is_not_pass():
    try:
        result=check_seams([float('nan')],[0],[0,0],0)
    except ValueError:
        return
    assert result['verdict']!='pass'


@pytest.mark.parametrize('flag,operation', [('fixed','object_remove'),('protected','object_remove'),('protected','object_move')])
def test_batch_preserves_fixed_and_protected_records(tmp_path, flag, operation):
    from heightmap_png import write_heightmap
    from batch_edit import execute_batch
    write_heightmap(tmp_path/'heightmap.png', [[32768]*3 for _ in range(3)])
    obj={'id':'a','kind':'building','position_cm':[100,100,0],'rotation_deg':[0,0,0],'scale':[1,1,1],flag:True,'height_cm':0}
    objects=tmp_path/'objects.json'
    objects.write_text(json.dumps({'version':1,'frame':{'origin_xy_cm':[0,0],'unit_cm':100},'objects':[obj]}))
    (tmp_path/'sidecar.json').write_text(json.dumps({'config':{'transform':{'scale_xyz_cm':[100,100,100],'location_z_cm':0},'sea_level_sample':0,'protected_regions':[]}}))
    before={p.name:p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    result=execute_batch(tmp_path,{'schema_version':1,'expected_revision':0,'operations':[{'op':operation,'id':'a','position_cm':[200,100,0]}]})
    assert result['status']=='rejected'
    assert before=={p.name:p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}


def test_pipeline_accepts_existing_protected_region_format(tmp_path):
    config={'width':9,'height':9,'seed':7,'terrain':{'type':'plains'},'transform':{'origin_xy_cm':[0,0],'scale_xyz_cm':[100,100,100],'location_z_cm':0},'sea_level_sample':30000,'placements':[],'protected_regions':[[0,0,100,100]]}
    assert run_pipeline(config,str(tmp_path/'world'))['status']=='ok'


def test_suitability_road_distance_changes_ranking():
    height=[[0]*3 for _ in range(3)]; slopes=[[0]*3 for _ in range(3)]; water=[[False]*3 for _ in range(3)]
    left=rank_regions(height,slopes,water,[[True,False,False]]*3,100,100,1,90,100,1)
    right=rank_regions(height,slopes,water,[[False,False,True]]*3,100,100,1,90,100,1)
    assert left[0]['centre'][0] < right[0]['centre'][0]

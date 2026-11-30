import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).parents[1]
def test_phase35_e2e_e(tmp_path):
    base={'assets':{'tree':{}},'terrain_state':{},'placements':[{'asset_id':'tree','stable_id':'p','x_cm':0,'y_cm':0}],'budget':{}}
    def run(r):
        f=tmp_path/'e.json'; f.write_text(json.dumps(r)); return subprocess.run([sys.executable,'src/landscape_tool.py','health','--config',str(f)],cwd=ROOT,capture_output=True,text=True)
    assert json.loads(run(base).stdout)['status']=='pass'
    for bad in ({'assets':{}}, {'assets':{'tree':{}},'terrain_state':{'derived_stale':['x']}}, {'assets':{'tree':{}},'budget':{'objects':[{'x_cm':0,'y_cm':0,'bytes_per_instance':20}],'max_memory_bytes_estimate':1}}):
        r=json.loads(run({**base,**bad}).stdout); assert r['status']=='fail'
    r=json.loads(run({'terrain_state':{},'placements':[],'budget':{}}).stdout); assert r['unavailable_count']==1 and r['status']=='pass'

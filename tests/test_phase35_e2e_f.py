import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).parents[1]
def test_phase35_e2e_f(tmp_path):
    req={'placements':[{'stable_id':'p','asset_id':'old','x_cm':3,'y_cm':4,'managed_by':'pcg'}],'old_asset_id':'old','new_asset_id':'new','catalog':{'new':{'pivot_cm':[1,2,3],'dimensions_cm':[4,5,6],'collision':'query'}},'ground_height_cm':7,'revision':1,'expected_revision':1}
    f=tmp_path/'f.json'; f.write_text(json.dumps(req)); before=f.read_bytes()
    def run(*extra): return subprocess.run([sys.executable,'src/landscape_tool.py','replace-asset','--request',str(f),*extra],cwd=ROOT,capture_output=True,text=True)
    out=json.loads(run().stdout); c=out['changes'][0]; assert c['z_cm']==7 and c['pivot_cm']==[1,2,3] and c['dimensions_cm']==[4,5,6] and c['collision']=='query'
    assert run().returncode==0 and f.read_bytes()==before
    bad=dict(req,expected_revision=0); f.write_text(json.dumps(bad)); assert run().returncode==1 and json.loads(run().stdout)['error']

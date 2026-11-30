import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).parents[1]
def test_phase35_e2e_g(tmp_path):
    req={'changed_region':{'min_x_cm':0,'min_y_cm':0,'max_x_cm':10,'max_y_cm':10},'dependency_regions':[{'min_x_cm':50,'min_y_cm':50,'max_x_cm':60,'max_y_cm':60}],'placements':[{'stable_id':'z','x_cm':5,'y_cm':5,'managed_by':'pcg'},{'stable_id':'d','x_cm':55,'y_cm':55,'managed_by':'pcg'},{'stable_id':'m','x_cm':6,'y_cm':6,'managed_by':'user'}],'revision':1,'expected_revision':1}
    f=tmp_path/'g.json'; f.write_text(json.dumps(req)); cmd=[sys.executable,'src/landscape_tool.py','incremental-pcg','--request',str(f)]
    dry=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True); out=json.loads(dry.stdout); assert dry.returncode==0 and {x['stable_id'] for x in out['regenerate']}=={'z','d'} and out['conflicts'][0]['stable_id']=='m' and all(len(v)<=20 for v in out.values() if isinstance(v,list))
    apply=subprocess.run(cmd+['--apply','--output',str(tmp_path/'out.json')],cwd=ROOT,capture_output=True,text=True); assert apply.returncode==0 and json.loads(apply.stdout)['regenerate']==out['regenerate']

import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).parents[1]
def test_phase35_e2e_d(tmp_path):
    req={'seeds':[3,1,2],'max_evaluations':3,'max_seconds':10,'top_n':2,'generator':{'width':2,'height':2,'terrain':'plains'}}; f=tmp_path/'d.json'; f.write_text(json.dumps(req))
    def run(r=req): f.write_text(json.dumps(r)); return subprocess.run([sys.executable,'src/landscape_tool.py','authoring','--action','seed-search','--request',str(f)],cwd=ROOT,capture_output=True,text=True)
    a=json.loads(run().stdout); b=json.loads(run().stdout); assert a['seeds']==b['seeds'] and len(a['seeds'])==2 and all('metrics' in x for x in a['seeds'])
    r=dict(req,max_evaluations=1); assert json.loads(run(r).stdout)['stop_reason']=='max_evaluations'
    r=dict(req,max_seconds=0); assert json.loads(run(r).stdout)['stop_reason']=='max_seconds'

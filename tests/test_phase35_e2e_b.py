import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).parents[1]
def test_phase35_e2e_b(tmp_path):
    req={"height_cm":[[0,0,0],[0,0,0],[0,0,0]],"slope_deg":[[0,0,0],[0,0,0],[0,0,0]],"water_mask":[[False]*3 for _ in range(3)],"road_mask_or_none":None,"cell_x_cm":100,"cell_y_cm":100,"window_cells":2,"max_slope_deg":1,"max_relief_cm":1,"top_n":2}
    f=tmp_path/'b.json'; f.write_text(json.dumps(req))
    def run(extra=None): return subprocess.run([sys.executable,'src/landscape_tool.py','authoring','--action','suitability','--request',str(f)],cwd=ROOT,capture_output=True,text=True)
    a=run(); b=run(); assert a.returncode==b.returncode==0 and a.stdout==b.stdout
    out=json.loads(a.stdout); assert len(out)<=2 and all(set(x)=={'region_id','score','centre','metrics'} for x in out); assert len(a.stdout)<20000
    for key,val in [('slope_deg',[[9]*3 for _ in range(3)]),('height_cm',[[0,0,0],[0,9,0],[0,0,0]])]:
        bad=dict(req); bad[key]=val; bad['max_slope_deg' if key=='slope_deg' else 'max_relief_cm']=1
        f.write_text(json.dumps(bad)); assert json.loads(run().stdout)==[]

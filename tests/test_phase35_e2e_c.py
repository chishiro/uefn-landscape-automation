import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).parents[1]
def test_phase35_e2e_c(tmp_path):
    def run(a,b,offset=[0,0],tol=0):
        f=tmp_path/'c.json'; f.write_text(json.dumps({'tile_a_edge':a,'tile_b_edge':b,'offset_xy_cm':offset,'tolerance_cm':tol}))
        return subprocess.run([sys.executable,'src/landscape_tool.py','authoring','--action','seam','--request',str(f)],cwd=ROOT,capture_output=True,text=True)
    assert json.loads(run([1,2],[1,2]).stdout)['verdict']=='pass'
    fail=json.loads(run([1,2],[1,4]).stdout); assert fail['verdict']=='fail' and fail['max_height_difference_cm']==2.0 and fail['tolerance_cm']==0
    assert json.loads(run([1],[1],[3,4]).stdout)['offset_xy_cm']==[3,4]
    assert json.loads(run([1,2],[1,3],tol=1).stdout)['verdict']=='pass'
    assert len(json.dumps(fail,separators=(',',':')))<20000

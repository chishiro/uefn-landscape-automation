"""Dependency-free local HTML preview for an offline world build."""
from __future__ import annotations

import json
import math
from pathlib import Path

from heightmap_png import read_heightmap


def _indices(size: int, limit: int) -> list[int]:
    count = min(size, limit)
    if count == 1:
        return [0]
    return [round(index * (size - 1) / (count - 1)) for index in range(count)]


def _height_cm(sample: int, sidecar: dict) -> float:
    transform = sidecar.get("config", {}).get("transform", {})
    scale = transform.get("scale_xyz_cm", [100.0, 100.0, 100.0])
    location = transform.get("location_z_cm", 0.0)
    return location + (sample - 32768) * scale[2] / 128.0


def build_preview_html(build_dir, output_path, max_grid=256, overwrite=False):
    root = Path(build_dir)
    output = Path(output_path)
    missing = [name for name in ("heightmap.png", "objects.json") if not (root / name).is_file()]
    if missing:
        raise ValueError("build directory missing " + ", ".join(missing))
    if not isinstance(max_grid, int) or isinstance(max_grid, bool) or max_grid < 1:
        raise ValueError("max_grid must be a positive integer")
    if output.exists() and not overwrite:
        raise FileExistsError(output)
    samples, _ = read_heightmap(root / "heightmap.png")
    objects_data = json.loads((root / "objects.json").read_text(encoding="utf-8"))
    sidecar_path = root / "sidecar.json"
    sidecar = json.loads(sidecar_path.read_text(encoding="utf-8")) if sidecar_path.exists() else {}
    rows = _indices(len(samples), max_grid)
    columns = _indices(len(samples[0]), max_grid)
    heights = [[_height_cm(samples[row][column], sidecar) for column in columns] for row in rows]
    transform = sidecar.get("config", {}).get("transform", {})
    spacing = [float(transform.get("unit_cm", 100.0)), float(transform.get("unit_cm", 100.0))]
    object_keys = ("id", "kind", "position_cm", "rotation_deg", "scale", "pivot_offset_cm",
                   "footprint_half_extent_cm", "fixed", "depends_on", "protected", "height_cm")
    objects = [{key: item.get(key) for key in object_keys} for item in objects_data.get("objects", [])]
    payload = {"heights_cm": heights, "grid_spacing_cm": spacing, "objects": objects,
               "frame": objects_data.get("frame", {"origin_xy_cm": [0, 0], "unit_cm": 100}),
               "grid_size": [len(columns), len(rows)]}
    data = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
    html = """<!doctype html>
<meta charset="utf-8"><title>Offline 3D world preview</title>
<style>html,body{margin:0;height:100%;background:#10151b;color:#ddd;font:14px sans-serif}canvas{display:block;width:100%;height:100%;cursor:grab}canvas:active{cursor:grabbing}#panel{position:fixed;right:12px;top:12px;background:#202832e8;padding:12px;min-width:210px;border:1px solid #657080}button{margin-top:8px}</style>
<canvas id="view"></canvas><script>
const P=__PAYLOAD__; const canvas=document.getElementById('view'),ctx=canvas.getContext('2d');
const UNDO_STACK_LIMIT=100; let yaw=.65,tilt=.72,zoom=1,drag=null,selected=null,undoStack=[],redoStack=[];
const panel=document.createElement('aside');panel.id='panel';panel.innerHTML='<div id="selection">No object selected</div><button id="export">Export edited world</button>';document.body.appendChild(panel);
function showSelection(){const e=document.getElementById('selection');if(selected===null){e.textContent='No object selected';return}const o=P.objects[selected];e.textContent=o.id+' ('+o.kind+')\nposition: '+o.position_cm.map(v=>v.toFixed(1)).join(', ');e.style.whiteSpace='pre'}
function edit(index,before,after){undoStack.push({index:index,before:JSON.parse(JSON.stringify(before)),after:JSON.parse(JSON.stringify(after))});if(undoStack.length>UNDO_STACK_LIMIT)undoStack.shift();redoStack=[];showSelection();draw()}
function applyHistory(entry,state){P.objects[entry.index]=JSON.parse(JSON.stringify(state));showSelection();draw()}
function undoEdit(){const e=undoStack.pop();if(!e)return;applyHistory(e,e.before);redoStack.push(e)}
function redoEdit(){const e=redoStack.pop();if(!e)return;applyHistory(e,e.after);undoStack.push(e)}
document.getElementById('export').onclick=()=>{const doc={version:1,frame:P.frame,objects:P.objects};const blob=new Blob([JSON.stringify(doc,null,2)+'\n'],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='world_edited.json';a.click();URL.revokeObjectURL(a.href)};
function resize(){canvas.width=innerWidth*devicePixelRatio;canvas.height=innerHeight*devicePixelRatio;draw()} addEventListener('resize',resize);
function project(x,y,z){let cy=Math.cos(yaw),sy=Math.sin(yaw),ct=Math.cos(tilt),st=Math.sin(tilt);let a=x*cy-y*sy,b=x*sy+y*cy;return [canvas.width/2+(a*zoom),canvas.height/2+(b*ct-z*st)*zoom]} 
function colour(z,min,max){let t=Math.max(0,Math.min(1,(z-min)/(max-min||1)));return `rgb(${35+Math.floor(90*t)},${75+Math.floor(125*t)},${105+Math.floor(100*t)})`}
function draw(){let h=P.heights_cm,H=h.length,W=h[0].length,flat=h.flat(),min=Math.min(...flat),max=Math.max(...flat),sx=P.grid_spacing_cm[0],sy=P.grid_spacing_cm[1];ctx.clearRect(0,0,canvas.width,canvas.height);let scale=Math.min(canvas.width/(W*sx+1),canvas.height/(H*sy+1))*2.2;zoom*=scale;let pts=[];for(let r=0;r<H;r++){pts[r]=[];for(let c=0;c<W;c++)pts[r][c]=project((c-(W-1)/2)*sx,(r-(H-1)/2)*sy,h[r][c])}for(let r=H-2;r>=0;r--)for(let c=0;c<W-1;c++){let q=[pts[r][c],pts[r][c+1],pts[r+1][c+1],pts[r+1][c]],n=[h[r][c+1]-h[r][c],h[r+1][c]-h[r][c],sx];let light=Math.max(.25,Math.min(1,(n[2]+n[0]*.35+n[1]*.35)/Math.hypot(...n)));ctx.fillStyle=colour((h[r][c]+h[r+1][c+1])/2,min,max);ctx.globalAlpha=.55+.4*light;ctx.beginPath();ctx.moveTo(...q[0]);q.slice(1).forEach(p=>ctx.lineTo(...p));ctx.closePath();ctx.fill()}ctx.globalAlpha=1;for(let i=0;i<P.objects.length;i++){const o=P.objects[i],p=project(o.position_cm[0],o.position_cm[1],o.position_cm[2]+(o.height_cm||100));ctx.fillStyle=i===selected?'#fff08a':'#d9b35f';ctx.fillRect(p[0]-5,p[1]-10,10,10);ctx.strokeStyle='#332';ctx.strokeRect(p[0]-5,p[1]-10,10,10)}zoom/=scale}
canvas.onmousedown=e=>{let best=-1,d=18;for(let i=0;i<P.objects.length;i++){const o=P.objects[i],p=project(o.position_cm[0],o.position_cm[1],o.position_cm[2]+(o.height_cm||100));const q=Math.hypot(e.clientX*devicePixelRatio-p[0],e.clientY*devicePixelRatio-p[1]);if(q<d*devicePixelRatio){d=q/devicePixelRatio;best=i}}if(best>=0){selected=best;showSelection();draw()}else drag=[e.clientX,e.clientY]};canvas.onmouseup=()=>drag=null;canvas.onmousemove=e=>{if(!drag)return;yaw+=(e.clientX-drag[0])*.01;tilt=Math.max(-1.4,Math.min(1.4,tilt+(e.clientY-drag[1])*.01));drag=[e.clientX,e.clientY];draw()};canvas.onwheel=e=>{zoom*=e.deltaY<0?1.1:.9;draw()};addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();e.shiftKey?redoEdit():undoEdit();return}if(selected===null)return;const o=P.objects[selected],before=JSON.parse(JSON.stringify(o)),step=e.shiftKey?1000:100;let changed=false;if(e.key==='ArrowLeft'){o.position_cm[0]-=step;changed=true}if(e.key==='ArrowRight'){o.position_cm[0]+=step;changed=true}if(e.key==='ArrowUp'){o.position_cm[1]+=step;changed=true}if(e.key==='ArrowDown'){o.position_cm[1]-=step;changed=true}if(e.key==='PageUp'){o.position_cm[2]+=step;changed=true}if(e.key==='PageDown'){o.position_cm[2]-=step;changed=true}if(changed){e.preventDefault();edit(selected,before,o)}});resize();
</script>""".replace("__PAYLOAD__", data)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8", newline="\n")
    return {"output": str(output), "grid_size": [len(columns), len(rows)]}

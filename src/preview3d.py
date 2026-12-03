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


def build_preview_html(build_dir, output_path, max_grid=256, overwrite=False, diff_overlay=None):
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
    features_data = json.loads((root / "features.json").read_text(encoding="utf-8")) if (root / "features.json").is_file() else {"schema_version": 1, "features": []}
    rows = _indices(len(samples), max_grid)
    columns = _indices(len(samples[0]), max_grid)
    heights = [[_height_cm(samples[row][column], sidecar) for column in columns] for row in rows]
    transform = sidecar.get("config", {}).get("transform", {})
    spacing = [float(transform.get("unit_cm", 100.0)), float(transform.get("unit_cm", 100.0))]
    object_keys = ("id", "kind", "position_cm", "rotation_deg", "scale", "pivot_offset_cm",
                   "footprint_half_extent_cm", "fixed", "depends_on", "protected", "height_cm",
                   "contact_bottom_offset_cm", "role")
    objects = [{key: item[key] for key in object_keys if key in item}
               for item in objects_data.get("objects", [])]
    payload = {"heights_cm": heights, "original_dimensions": [len(samples[0]), len(samples)],
               "decimation_mapping": {"rows": rows, "columns": columns},
               "grid_spacing_cm": spacing, "objects": objects,
               "features": [item for item in features_data.get("features", []) if item.get("kind") in ("mountain", "lake")],
               "frame": objects_data.get("frame", {"origin_xy_cm": [0, 0], "unit_cm": 100}),
               "grid_size": [len(columns), len(rows)]}
    if diff_overlay is not None:
        payload["diff_overlay"] = diff_overlay
    data = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
    html = """<!doctype html>
<meta charset="utf-8"><title>Offline 3D world preview</title>
<style>html,body{margin:0;height:100%;background:#10151b;color:#ddd;font:14px sans-serif}canvas{display:block;width:100%;height:100%;cursor:grab}canvas:active{cursor:grabbing}#panel{position:fixed;right:12px;top:12px;background:#202832e8;padding:12px;min-width:210px;border:1px solid #657080}button{margin-top:8px}</style>
<canvas id="view"></canvas><script>
const P=__PAYLOAD__; const canvas=document.getElementById('view'),ctx=canvas.getContext('2d');
const UNDO_STACK_LIMIT=100; const HEIGHT_BRUSH_DEFAULT_RADIUS=3,HEIGHT_STEP_DEFAULT_CM=50; let brushRadius=3,heightStepCm=50,selectedFeature=null;
let yaw=.65,tilt=.72,zoom=1,drag=null,selected=null,undoStack=[],redoStack=[],heightUndo=[],heightRedo=[],lastEditType='object';
const panel=document.createElement('aside');panel.id='panel';panel.innerHTML='<div id="selection">No object selected</div><button id="export">Export edited world</button>';document.body.appendChild(panel);
panel.insertAdjacentHTML('beforeend','<button id="exportHeightEdits">Export height edits</button><div id="featurePanel"><b>Feature panel</b><div id="featureList"></div><div id="featureEditor"></div><button id="exportFeatures">Export feature edits</button></div><div id="brushHelp">Shift-drag: brush | +/-: raise/lower | [ ]: radius | , .: step</div>');
function showFeatures(){const list=document.getElementById('featureList');list.innerHTML='';P.features.forEach((f,i)=>{const b=document.createElement('button');b.textContent=f.id+' '+f.kind+' centre '+f.center_cm.join(',')+' radius '+f.radius_cm+' amount '+f.amount_samples;b.onclick=()=>{selectedFeature=i;showFeatures();draw()};list.appendChild(b)});if(selectedFeature===null)return;const f=P.features[selectedFeature],e=document.getElementById('featureEditor');e.innerHTML='centre <input id="fx" type="number" value="'+f.center_cm[0]+'"><input id="fy" type="number" value="'+f.center_cm[1]+'"> radius <input id="fr" type="number" value="'+f.radius_cm+'"> amount <input id="fa" type="number" value="'+f.amount_samples+'">';['fx','fy','fr','fa'].forEach(id=>document.getElementById(id).onchange=()=>{const before=JSON.parse(JSON.stringify(f));f.center_cm=[Number(fx.value),Number(fy.value)];f.radius_cm=Number(fr.value);f.amount_samples=Number(fa.value);undoStack.push({feature:true,index:selectedFeature,before:before,after:JSON.parse(JSON.stringify(f))});if(undoStack.length>UNDO_STACK_LIMIT)undoStack.shift();redoStack=[];showFeatures();draw()})}
function exportFeatures(){const blob=new Blob([JSON.stringify({schema_version:1,features:P.features},null,2)+'\n'],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='feature_edits.json';a.click();URL.revokeObjectURL(a.href)}showFeatures();
function showSelection(){const e=document.getElementById('selection');if(selected===null){e.textContent='No object selected';return}const o=P.objects[selected];e.textContent=o.id+' ('+o.kind+')\nposition: '+o.position_cm.map(v=>v.toFixed(1)).join(', ');e.style.whiteSpace='pre'}
function edit(index,before,after){undoStack.push({index:index,before:JSON.parse(JSON.stringify(before)),after:JSON.parse(JSON.stringify(after))});if(undoStack.length>UNDO_STACK_LIMIT)undoStack.shift();redoStack=[];lastEditType='object';showSelection();draw()}
function applyHistory(entry,state){if(entry.feature){P.features[entry.index]=JSON.parse(JSON.stringify(state));showFeatures()}else{P.objects[entry.index]=JSON.parse(JSON.stringify(state));showSelection()}draw()}
function undoEdit(){const e=undoStack.pop();if(!e)return;applyHistory(e,e.before);redoStack.push(e)}
function redoEdit(){const e=redoStack.pop();if(!e)return;applyHistory(e,e.after);undoStack.push(e)}
function heightEdit(){const before=JSON.parse(JSON.stringify(P.heights_cm));heightUndo.push(before);if(heightUndo.length>UNDO_STACK_LIMIT)heightUndo.shift();heightRedo=[];lastEditType='height'}
function undoHeight(){if(!heightUndo.length)return;heightRedo.push(JSON.parse(JSON.stringify(P.heights_cm)));P.heights_cm=heightUndo.pop();draw()}
function redoHeight(){if(!heightRedo.length)return;heightUndo.push(JSON.parse(JSON.stringify(P.heights_cm)));P.heights_cm=heightRedo.pop();draw()}
function brushAt(x,y,direction,record=true){let best=[0,0],distance=Infinity;for(let r=0;r<P.heights_cm.length;r++)for(let c=0;c<P.heights_cm[0].length;c++){let p=project((c-(P.heights_cm[0].length-1)/2)*P.grid_spacing_cm[0],(r-(P.heights_cm.length-1)/2)*P.grid_spacing_cm[1],P.heights_cm[r][c]);let d=Math.hypot(x*devicePixelRatio-p[0],y*devicePixelRatio-p[1]);if(d<distance){distance=d;best=[r,c]}}if(record)heightEdit();for(let r=Math.max(0,best[0]-brushRadius);r<=Math.min(P.heights_cm.length-1,best[0]+brushRadius);r++)for(let c=Math.max(0,best[1]-brushRadius);c<=Math.min(P.heights_cm[0].length-1,best[1]+brushRadius);c++)if(Math.hypot(r-best[0],c-best[1])<=brushRadius)P.heights_cm[r][c]+=direction*heightStepCm;draw()}
function exportHeightEdits(){const edits=[];const base=__BASE_HEIGHTS__;for(let r=0;r<P.heights_cm.length;r++)for(let c=0;c<P.heights_cm[0].length;c++){let delta=P.heights_cm[r][c]-base[r][c];if(delta)edits.push({row:r,column:c,delta_cm:delta})}const doc={schema_version:1,decimated_dimensions:[P.heights_cm[0].length,P.heights_cm.length],full_resolution_dimensions:P.original_dimensions,decimation_mapping:P.decimation_mapping,edits:edits};const blob=new Blob([JSON.stringify(doc,null,2)+'\n'],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='height_edits.json';a.click();URL.revokeObjectURL(a.href)}
document.getElementById('exportHeightEdits').onclick=exportHeightEdits;
document.getElementById('exportFeatures').onclick=exportFeatures;
document.getElementById('export').onclick=()=>{const doc={version:1,frame:P.frame,objects:P.objects};const blob=new Blob([JSON.stringify(doc,null,2)+'\n'],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='world_edited.json';a.click();URL.revokeObjectURL(a.href)};
function resize(){canvas.width=innerWidth*devicePixelRatio;canvas.height=innerHeight*devicePixelRatio;draw()} addEventListener('resize',resize);
function project(x,y,z){let cy=Math.cos(yaw),sy=Math.sin(yaw),ct=Math.cos(tilt),st=Math.sin(tilt);let a=x*cy-y*sy,b=x*sy+y*cy;return [canvas.width/2+(a*zoom),canvas.height/2+(b*ct-z*st)*zoom]} 
function colour(z,min,max){let t=Math.max(0,Math.min(1,(z-min)/(max-min||1)));return `rgb(${35+Math.floor(90*t)},${75+Math.floor(125*t)},${105+Math.floor(100*t)})`}
function draw(){let h=P.heights_cm,H=h.length,W=h[0].length,flat=h.flat(),min=Math.min(...flat),max=Math.max(...flat),sx=P.grid_spacing_cm[0],sy=P.grid_spacing_cm[1];ctx.clearRect(0,0,canvas.width,canvas.height);let scale=Math.min(canvas.width/(W*sx+1),canvas.height/(H*sy+1))*2.2;zoom*=scale;let pts=[];for(let r=0;r<H;r++){pts[r]=[];for(let c=0;c<W;c++)pts[r][c]=project((c-(W-1)/2)*sx,(r-(H-1)/2)*sy,h[r][c])}for(let r=H-2;r>=0;r--)for(let c=0;c<W-1;c++){let q=[pts[r][c],pts[r][c+1],pts[r+1][c+1],pts[r+1][c]],n=[h[r][c+1]-h[r][c],h[r+1][c]-h[r][c],sx];let light=Math.max(.25,Math.min(1,(n[2]+n[0]*.35+n[1]*.35)/Math.hypot(...n)));ctx.fillStyle=colour((h[r][c]+h[r+1][c+1])/2,min,max);ctx.globalAlpha=.55+.4*light;ctx.beginPath();ctx.moveTo(...q[0]);q.slice(1).forEach(p=>ctx.lineTo(...p));ctx.closePath();ctx.fill()}ctx.globalAlpha=1;for(let i=0;i<P.objects.length;i++){const o=P.objects[i],p=project(o.position_cm[0],o.position_cm[1],o.position_cm[2]+(o.height_cm||100));ctx.fillStyle=i===selected?'#fff08a':'#d9b35f';ctx.fillRect(p[0]-5,p[1]-10,10,10);ctx.strokeStyle='#332';ctx.strokeRect(p[0]-5,p[1]-10,10,10)}zoom/=scale}
canvas.onmousedown=e=>{if(e.shiftKey){heightEdit();brushAt(e.clientX,e.clientY,1,false);drag={brush:true};return}let best=-1,d=18;for(let i=0;i<P.objects.length;i++){const o=P.objects[i],p=project(o.position_cm[0],o.position_cm[1],o.position_cm[2]+(o.height_cm||100));const q=Math.hypot(e.clientX*devicePixelRatio-p[0],e.clientY*devicePixelRatio-p[1]);if(q<d*devicePixelRatio){d=q/devicePixelRatio;best=i}}if(best>=0){selected=best;showSelection();draw()}else drag=[e.clientX,e.clientY]};canvas.onmouseup=()=>drag=null;canvas.onmousemove=e=>{if(drag&&drag.brush){if(e.shiftKey)brushAt(e.clientX,e.clientY,1,false);return}if(!drag)return;yaw+=(e.clientX-drag[0])*.01;tilt=Math.max(-1.4,Math.min(1.4,tilt+(e.clientY-drag[1])*.01));drag=[e.clientX,e.clientY];draw()};canvas.onwheel=e=>{zoom*=e.deltaY<0?1.1:.9;draw()};addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();if(lastEditType==='height'){e.shiftKey?redoHeight():undoHeight()}else{e.shiftKey?redoEdit():undoEdit()}return}if((e.key==='+'||e.key==='=')&&canvas.matches(':hover')){brushAt(lastX,lastY,1);return}if((e.key==='-'||e.key==='_')&&canvas.matches(':hover')){brushAt(lastX,lastY,-1);return}if(e.key==='['){brushRadius=Math.max(1,brushRadius-1);return}if(e.key===']'){brushRadius++;return}if(e.key===','){heightStepCm=Math.max(1,heightStepCm-10);return}if(e.key==='.') {heightStepCm+=10;return}if(selected===null)return;const o=P.objects[selected],before=JSON.parse(JSON.stringify(o)),step=e.shiftKey?1000:100;let changed=false;if(e.key==='ArrowLeft'){o.position_cm[0]-=step;changed=true}if(e.key==='ArrowRight'){o.position_cm[0]+=step;changed=true}if(e.key==='ArrowUp'){o.position_cm[1]+=step;changed=true}if(e.key==='ArrowDown'){o.position_cm[1]-=step;changed=true}if(e.key==='PageUp'){o.position_cm[2]+=step;changed=true}if(e.key==='PageDown'){o.position_cm[2]-=step;changed=true}if(changed){e.preventDefault();edit(selected,before,o)}});let lastX=0,lastY=0;canvas.onmousemove=((old)=>e=>{lastX=e.clientX;lastY=e.clientY;old(e)})(canvas.onmousemove);resize();
</script>""".replace("__PAYLOAD__", data).replace("__BASE_HEIGHTS__", json.dumps(heights, separators=(",", ":")))
    if diff_overlay is not None:
        overlay_js = "if(P.diff_overlay)P.diff_overlay.markers.forEach(m=>{let x=m.x/P.diff_overlay.width*canvas.width,y=m.y/P.diff_overlay.height*canvas.height;ctx.fillStyle=m.colour;ctx.strokeStyle='#111';ctx.beginPath();if(m.shape==='diamond'){ctx.moveTo(x,y-7);ctx.lineTo(x+7,y);ctx.lineTo(x,y+7);ctx.lineTo(x-7,y)}else if(m.shape==='cross'){ctx.moveTo(x-7,y-7);ctx.lineTo(x+7,y+7);ctx.moveTo(x+7,y-7);ctx.lineTo(x-7,y+7)}else if(m.shape==='square'){ctx.rect(x-6,y-6,12,12)}else{ctx.arc(x,y,6,0,Math.PI*2)}ctx.fill();ctx.stroke()});"
        html = html.replace("zoom/=scale}\ncanvas.onmousedown", "" + overlay_js + "zoom/=scale}\ncanvas.onmousedown")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8", newline="\n")
    return {"output": str(output), "grid_size": [len(columns), len(rows)]}

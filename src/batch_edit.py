"""Transactional batch edits with persisted history."""
from __future__ import annotations
import base64
import json
import os
import time
import uuid
import zlib
from dataclasses import replace
from pathlib import Path
from agent_api import load_world
from heightmap_png import read_heightmap, write_heightmap
from batch_terrain import apply_terrain_edit, repair_after_terrain
from constraints import TOLERANCES_BY_KIND
from constraints import validate_world
from features import Feature,FeatureSet
from world_model import Bounds,ObjectRecord,WorldRecord
from feature_regen import regenerate_full, regenerate_local, _edit_bounds

_PENDING_RECOVERY = set()
_DERIVED_CANDIDATES = ("water_mask.png", "biomes.png", "caves.json", "caves.obj",
                       "roads.json", "bridges.json", "report.json", "report.md",
                       "preview.png", "difference.png", "sidecar.json")

def _failure(code,rev,index=None,target=None,message=None,rejected=True): return {"status":"rejected" if rejected else "rolled_back","error":{"code":code,"operation_index":index,"target_id":target,"message":message or code},"revision":rev,"rollback":"not_needed" if rejected else "complete"}
def _read_request(r):
    if isinstance(r,str):
        try:r=json.loads(r)
        except (TypeError,json.JSONDecodeError) as e:raise ValueError("invalid_json") from e
    if not isinstance(r,dict) or r.get("schema_version")!=1 or not isinstance(r.get("operations"),list):raise ValueError("invalid_argument")
    return r
def _bounds(c):return tuple(Bounds(tuple(x[:3]),tuple(x[3:6])) if len(x)==6 else Bounds((x[0],x[1],-float("inf")),(x[2],x[3],float("inf"))) for x in c.get("protected_regions",()))
def _record(o):
    req=("kind","id","position_cm","rotation_deg","scale","footprint_half_extent_cm","height_cm")
    if any(k not in o for k in req):raise ValueError("missing argument")
    return ObjectRecord(o["id"],o["kind"],tuple(o["position_cm"]),tuple(o["rotation_deg"]),tuple(o["scale"]),footprint_half_extent_cm=tuple(o["footprint_half_extent_cm"]),height_cm=o["height_cm"],pivot_offset_cm=tuple(o.get("pivot_offset_cm",(0,0,0))),fixed=bool(o.get("fixed",False)),depends_on=tuple(o.get("depends_on",())),protected=bool(o.get("protected",False)))
def _hist(root):
    p=root/"history.json";return json.loads(p.read_text()) if p.exists() else {"schema_version":1,"entries":[],"cursor":0}
def _history_value(data):
    if data is None:
        return {"exists": False}
    return {"exists": True, "encoding": "zlib+base64", "data": base64.b64encode(zlib.compress(data)).decode()}
def _history_bytes(item):
    if isinstance(item, str):
        return base64.b64decode(item)
    if "encoding" not in item:
        return base64.b64decode(item.get("data", "")) if item.get("exists", True) else None
    if not item.get("exists", True):
        return None
    return zlib.decompress(base64.b64decode(item.get("data", "")))
def _manual_edits(root):
    p = root / "manual_edits.json"
    if not p.exists():
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    return data.get("edits", [])
def _recover(root):
    journal = root / ".batch-edit-journal"
    if str(root) in _PENDING_RECOVERY:
        _PENDING_RECOVERY.remove(str(root))
        return True
    if not journal.exists():
        return False
    data = json.loads(journal.read_text(encoding="utf-8"))
    for name, item in data.get("files", {}).items():
        target = root / name
        before = item.get("before")
        if before is None:
            target.unlink(missing_ok=True)
        else:
            target.write_bytes(base64.b64decode(before))
    for temp in root.glob(".batch-edit-*.tmp"):
        temp.unlink(missing_ok=True)
    journal.unlink(missing_ok=True)
    return True


def _atomic(root, files):
    entries = {}
    temps = []
    for name, data in files.items():
        target = root / name
        before = target.read_bytes() if target.exists() else None
        if data is None:
            entries[name] = {"before": base64.b64encode(before).decode() if before is not None else None, "after_tmp": None}
            continue
        temporary = root / f".batch-edit-{uuid.uuid4().hex}.tmp"
        temporary.write_bytes(data)
        temps.append((temporary, target))
        entries[name] = {
            "before": base64.b64encode(before).decode() if before is not None else None,
            "after_tmp": temporary.name,
        }
    journal = root / ".batch-edit-journal"
    journal.write_text(json.dumps({"files": entries}), encoding="utf-8")
    for temporary, target in temps:
        try:
            os.replace(temporary, target)
        except OSError:
            for name, item in entries.items():
                target_file = root / name
                before = item["before"]
                if before is None:
                    target_file.unlink(missing_ok=True)
                else:
                    target_file.write_bytes(base64.b64decode(before))
            for temporary_file, target_file in temps:
                temporary_file.unlink(missing_ok=True)
            journal.unlink(missing_ok=True)
            _PENDING_RECOVERY.add(str(root))
            raise
    for name, item in entries.items():
        if item["after_tmp"] is None:
            (root / name).unlink(missing_ok=True)
    journal.unlink(missing_ok=True)
def _result(rev,req,ao,af,status="committed",considered_objects=None):
    if considered_objects is None:
        considered_objects = 0
    return {"status":status,"revision":rev,"operations_applied":len(req.get("operations",[])),"affected_objects":sorted(set(ao)),"affected_features":sorted(set(af)),"repaired_objects":[],"repositioned_objects":[],"unresolved_constraints":[],"considered_objects":considered_objects,"changed_cells":0,"written_cells":0,"visited_cells":0,"terrain_effect":"none","regenerated_cells":0,"regeneration":"none","terrain_revision":0}
def _feature_bounds(fs):
    from feature_regen import _feature_bounds as feature_bounds
    return [feature_bounds(f) for f in fs]
def _union_bounds(before, after, manual_edits=(), objects=()):
    before_by_id = {feature.id: feature for feature in before}
    after_by_id = {feature.id: feature for feature in after}
    changed = [before_by_id[id_] for id_ in before_by_id.keys() | after_by_id.keys()
               if before_by_id.get(id_) != after_by_id.get(id_) and id_ in before_by_id]
    changed += [after_by_id[id_] for id_ in before_by_id.keys() | after_by_id.keys()
                if before_by_id.get(id_) != after_by_id.get(id_) and id_ in after_by_id]
    boxes = _feature_bounds(changed) + [_edit_bounds(edit) for edit in manual_edits]
    boxes += [(o.bounds_xy()[0], o.bounds_xy()[1], o.bounds_xy()[2], o.bounds_xy()[3]) for o in objects]
    if not boxes: return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
def execute_batch(build_dir,request,dry_run=False):
    start=time.perf_counter();root=Path(build_dir);rp=root/"revision.json"
    recovered = _recover(root)
    try:request=_read_request(request)
    except ValueError as e:return _failure("invalid_json" if str(e)=="invalid_json" else "invalid_argument",0,message=str(e))
    try:
        rev=json.loads(rp.read_text()).get("revision",0) if rp.exists() else 0;world=load_world(root);side=json.loads((root/"sidecar.json").read_text()) if (root/"sidecar.json").exists() else {};cfg=side.get("config",{});fp=root/"features.json";fs=FeatureSet.from_dict(json.loads(fp.read_text())) if fp.exists() and fp.stat().st_size else FeatureSet();manual_edits=_manual_edits(root);h=_hist(root)
        if request.get("expected_revision") is not None and request["expected_revision"]!=rev:return _failure("revision_conflict",rev,message="expected revision does not match current revision")
        rid=request.get("request_id")
        for e in h["entries"][:h["cursor"]]:
            if rid is not None and e.get("request_id")==rid:return _result(rev,e,e.get("affected_objects",[]),e.get("affected_features",[]),"duplicate_ignored")
    except Exception as e:return _failure("io_error",0,message=f"{type(e).__name__}: {e}")
    objs=list(world.objects);ao=[];af=[]; terrain_seen=False; feature_changed=False; edited_samples=world._samples; heightmap_patch=[]; repaired=[]; terrain_bounds=None
    appended_manual_edits = []
    before_features = fs
    max_rounds=request.get("max_repair_rounds",5)
    if not isinstance(max_rounds,int) or not 0 <= max_rounds <= 20:return _failure("invalid_argument",rev,message="max_repair_rounds must be between 0 and 20")
    try:
        for i,o in enumerate(request["operations"]):
            name=o.get("op") if isinstance(o,dict) else None;target=o.get("id") if isinstance(o,dict) else None
            if name not in {"object_add","object_remove","object_move","object_rotate","object_scale","feature_remove","feature_set_params","feature_add","feature_move","feature_resize","terrain_edit"}:return _failure("unknown_operation",rev,i,message="unknown operation")
            if name=="terrain_edit":
                centre=o.get("centre_xy"); radius=float(o.get("radius_cm"))
                edit_bounds=(centre[0]-radius, centre[1]-radius, centre[0]+radius, centre[1]+radius)
                if terrain_bounds is None: terrain_bounds=edit_bounds
                else: terrain_bounds=(min(terrain_bounds[0],edit_bounds[0]),min(terrain_bounds[1],edit_bounds[1]),max(terrain_bounds[2],edit_bounds[2]),max(terrain_bounds[3],edit_bounds[3]))
                edited_samples, patch=apply_terrain_edit(edited_samples,cfg.get("transform",{"scale_xyz_cm":[100,100,100],"location_z_cm":0}),world.frame,o);heightmap_patch.extend(patch);terrain_seen=True;manual_edits.append(o);appended_manual_edits.append(o);continue
            if name=="object_add":
                r=_record(o)
                if any(x.id==r.id for x in objs):return _failure("duplicate_id",rev,i,r.id,"object ID already exists")
                objs.append(r);ao.append(r.id)
            elif name.startswith("object_"):
                if "id" not in o:return _failure("invalid_argument",rev,i,message="missing id")
                p=next((j for j,x in enumerate(objs) if x.id==target),None)
                if p is None:return _failure("unknown_id",rev,i,target,"unknown object ID")
                r=objs[p]
                if r.fixed:return _failure("fixed_object",rev,i,target,"fixed object cannot be changed")
                if r.protected:return _failure("protected_object",rev,i,target,"protected object cannot be changed")
                if name=="object_remove":objs.pop(p)
                elif name=="object_move":objs[p]=replace(r,position_cm=tuple(o["position_cm"]))
                elif name=="object_rotate":objs[p]=replace(r,rotation_deg=tuple(o["rotation_deg"]))
                else:objs[p]=replace(r,scale=tuple(o["scale"]))
                ao.append(target)
            elif name=="feature_add":
                if o.get("feature",{}).get("kind") not in {"mountain", "lake", "ridge"}: return _failure("unsupported_feature",rev,i,o.get("feature",{}).get("id"),"feature kind is not supported by the generator")
                x=Feature(**o["feature"])
                if any(y.id==x.id for y in fs):return _failure("duplicate_id",rev,i,x.id,"feature ID already exists")
                fs=fs.add(x);af.append(x.id)
            else:
                if "id" not in o:return _failure("invalid_argument",rev,i,message="missing id")
                if not any(x.id==target for x in fs):return _failure("unknown_id",rev,i,target,"unknown feature ID")
                if name=="feature_remove":fs=fs.remove(target);feature_changed=True
                elif name=="feature_move": fs=fs.move(target,tuple(o["centre_xy"]));feature_changed=True
                elif name=="feature_resize": fs=fs.resize(target,float(o["radius_cm"]));feature_changed=True
                else:
                    p=o.get("params",{});ch={"amount_samples":p["amount"]} if "amount" in p else {};ch.update({"radius_cm":p["radius_cm"]} if "radius_cm" in p else {});ch.update({"center_cm":tuple(p["centre_xy"])} if "centre_xy" in p else {});fs=FeatureSet(replace(x,**ch) if x.id==target else x for x in fs)
                af.append(target)
    except (KeyError,TypeError,ValueError) as e:return _failure("invalid_argument",rev,i,target,str(e))
    try:
        regeneration = "none"
        regenerated_cells = 0
        visited_cells = 0
        regeneration_stats = {}
        if feature_changed or af:
            if not (root / "base_terrain.png").exists():
                return _failure("base_missing", rev, message="rebuild required to create base_terrain.png")
            base_samples, _ = read_heightmap(root / "base_terrain.png")
            frame = world.frame
            unit = cfg.get("transform", {}).get("unit_cm", frame.unit_cm)
            edited_samples = regenerate_local(base_samples, before_features, fs, manual_edits, None, frame, unit,
                                              cfg.get("transform"), previous=edited_samples, stats=regeneration_stats)
            for row, (old_row, new_row) in enumerate(zip(world._samples, edited_samples)):
                for column, (old, new) in enumerate(zip(old_row, new_row)):
                    if old != new: heightmap_patch.append([row, column, old, new])
            regenerated_cells = regeneration_stats.get("evaluated_cells", 0)
            visited_cells = regeneration_stats.get("visited_cells", 0)
            regeneration = "local"
        if feature_changed or af: terrain_bounds = _union_bounds(before_features, fs, manual_edits, objs)
        if terrain_seen or feature_changed or af:
            from surface_query import HeightmapGround
            ground=HeightmapGround(edited_samples,cfg.get("transform",{"scale_xyz_cm":[100,100,100],"location_z_cm":0}),world.frame)
            original_objects = list(objs)
            repair_stats = {}
            objs,repaired,unresolved=repair_after_terrain(objs,ground,{x.id:TOLERANCES_BY_KIND.get(x.kind) for x in objs},getattr(world,"_sea_level",0),_bounds(cfg),{},max_rounds,terrain_bounds,repair_stats)
            considered_objects = repair_stats.get("considered_objects", 0)
            changed_neighbours=[after.id for before, after in zip(original_objects, objs) if before != after and after.id not in repaired]
            if terrain_bounds is not None:
                changed_neighbours.extend(after.id for before, after in zip(original_objects, objs)
                                          if before != after and after.id in repaired and not (
                                              terrain_bounds[0] <= after.position_cm[0] <= terrain_bounds[2]
                                              and terrain_bounds[1] <= after.position_cm[1] <= terrain_bounds[3]))
                changed_neighbours = sorted(set(changed_neighbours))
            if changed_neighbours:
                return {**_failure("neighbour_changed",rev,message="terrain repair changed an object outside the edited area"),"unresolved_constraints":sorted(changed_neighbours)}
            if unresolved:
                fixed_ids={x.id for x in objs if x.fixed}; protected_ids={x.id for x in objs if x.protected}
                code = "protected_region" if any(x.get("id") in protected_ids or x.get("reason") == "protected" for x in unresolved) else ("constraint_violation" if any(x.get("id") in fixed_ids or x.get("reason") == "fixed" for x in unresolved) else "unresolved_constraint")
                return {**_failure(code,rev,message="terrain repair unresolved"),"unresolved_constraints":unresolved}
        else: ground=world._ground; unresolved=[]
        before=validate_world(world.objects,world._ground,getattr(world,"_sea_level",0),_bounds(cfg));after=validate_world(objs,ground,getattr(world,"_sea_level",0),_bounds(cfg))
        for oid,vs in after["violations"].items():
            old={json.dumps(v,sort_keys=True) for v in before["violations"].get(oid,[])};new=[v for v in vs if json.dumps(v,sort_keys=True) not in old]
            if new:return _failure("protected_region" if any(v["kind"]=="protected_intrusion" for v in new) else "constraint_violation",rev,target=oid,message=new[0]["detail"])
        protected_regions = _bounds(cfg)
        changed_cells = {(row, column) for row, column, old, new in heightmap_patch if old != new}
        for row, column in changed_cells:
            world_x, world_y = world.frame.local_to_world(column, row)
            if any(region.min_xyz[0] <= world_x <= region.max_xyz[0]
                   and region.min_xyz[1] <= world_y <= region.max_xyz[1]
                   for region in protected_regions):
                return _failure("protected_terrain", rev,
                                message="terrain change intersects a protected region")
        if dry_run:
            r=_result(rev,request,ao,af,"dry_run");r["repaired_objects"]=sorted(set(repaired));r["repositioned_objects"]=sorted(set(repaired));r["changed_cells"]=len(changed_cells);r["written_cells"]=len(changed_cells);r["visited_cells"]=visited_cells;r["terrain_effect"]="applied" if (feature_changed or af or terrain_seen) else "none";r["regenerated_cells"]=regenerated_cells;r["regeneration"]=regeneration;r["terrain_revision"]=rev + (1 if feature_changed or af or terrain_seen else 0);r["elapsed_ms"]=round((time.perf_counter()-start)*1000,3);r["recovered"]=recovered;return r
        if terrain_seen:
            original_by_id={record.id:record for record in world.objects}
            repaired_ids=set(repaired)
            neighbour_ids=[record.id for record in objs if record.id in original_by_id and record.id not in repaired_ids and record != original_by_id[record.id]]
            if neighbour_ids:
                return {**_failure("neighbour_changed",rev,message="terrain repair changed an object outside the edited area"),"unresolved_constraints":sorted(neighbour_ids)}
        nw=WorldRecord(world.frame,objs);changed={}
        if nw.to_dict()!=world.to_dict():changed["objects.json"]=(json.dumps(nw.to_dict(),indent=2)+"\n").encode()
        if terrain_seen:
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False) as temp: temp_name=temp.name
            write_heightmap(temp_name,edited_samples);changed["heightmap.png"]=Path(temp_name).read_bytes();os.unlink(temp_name)
        if feature_changed or af:
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False) as temp: temp_name=temp.name
            write_heightmap(temp_name, edited_samples); changed["heightmap.png"] = Path(temp_name).read_bytes(); os.unlink(temp_name)
        if fp.exists() and fp.stat().st_size and fs.to_dict()!=json.loads(fp.read_text()):changed["features.json"]=(json.dumps(fs.to_dict(),indent=2)+"\n").encode()
        elif (not fp.exists() or not fp.stat().st_size) and len(fs):changed["features.json"]=(json.dumps(fs.to_dict(),indent=2)+"\n").encode()
        if terrain_seen:
            changed["manual_edits.json"]=(json.dumps({"schema_version":1,"edits":manual_edits},indent=2)+"\n").encode()
        nrev=rev+1
        state_path=root / "terrain_state.json"
        state=json.loads(state_path.read_text()) if state_path.exists() else {"schema_version":1,"features_revision":0,"manual_revision":0,"generated_from":"base+features+manual"}
        if feature_changed or af: state["features_revision"] += 1; state["generated_features_revision"] = state["features_revision"]
        if terrain_seen: state["manual_revision"] += len(appended_manual_edits)
        if changed_cells:
            stale = set(state.get("derived_stale", []))
            stale.update(name for name in _DERIVED_CANDIDATES if (root / name).is_file())
            state["derived_stale"] = [name for name in _DERIVED_CANDIDATES if name in stale]
        if feature_changed or af or terrain_seen: changed["terrain_state.json"]=(json.dumps(state,indent=2)+"\n").encode()
        changed["revision.json"]=(json.dumps({"revision":nrev},indent=2)+"\n").encode()
        old = {}
        for n in changed:
            old[n] = (root / n).read_bytes() if (root / n).exists() else (json.dumps({"revision": 0}, indent=2) + "\n").encode() if n == "revision.json" else None
        entry={"batch_id":uuid.uuid4().hex,"request_id":request.get("request_id"),"revision_before":rev,"revision_after":nrev,"operations_applied":len(request["operations"]),"affected_objects":sorted(set(ao)),"affected_features":sorted(set(af)),"heightmap_patch":heightmap_patch,"files":{n:{"before":_history_value(b),"after":_history_value(changed[n])} for n,b in old.items()}}
        h["entries"]=h["entries"][:h["cursor"]]+[entry];h["cursor"]=len(h["entries"]);changed["history.json"]=(json.dumps(h,indent=2)+"\n").encode();_atomic(root,changed);r=_result(nrev,request,ao,af);r["repaired_objects"]=sorted(set(repaired));r["repositioned_objects"]=sorted(set(repaired));r["changed_cells"]=len(changed_cells);r["written_cells"]=len(changed_cells);r["visited_cells"]=visited_cells;r["terrain_effect"]="applied" if (feature_changed or af or terrain_seen) else "none";r["regenerated_cells"]=regenerated_cells;r["regeneration"]=regeneration;r["terrain_revision"]=nrev;r["elapsed_ms"]=round((time.perf_counter()-start)*1000,3);r["recovered"]=recovered;return r
    except OSError as e:return _failure("io_error",rev,message=str(e),rejected=False)
    except Exception as e:return _failure("constraint_violation",rev,message=str(e))
def _action(build_dir,redo=False,expected_revision=None):
    root=Path(build_dir);recovered=_recover(root);h=_hist(root);c=h["cursor"]
    current_revision = json.loads((root/"revision.json").read_text()).get("revision",0) if (root/"revision.json").exists() else 0
    if expected_revision is not None and expected_revision != current_revision:
        return _failure("revision_conflict", current_revision, message="expected revision does not match current revision")
    if (not redo and c==0) or (redo and c==len(h["entries"])):return {"status":"nothing_to_redo" if redo else "nothing_to_undo","revision":json.loads((root/"revision.json").read_text()).get("revision",0) if (root/"revision.json").exists() else 0,"recovered":recovered}
    e=h["entries"][c if redo else c-1];files={n:_history_bytes(v["after" if redo else "before"]) for n,v in e["files"].items()};h["cursor"]=c+1 if redo else c-1;files["history.json"]=(json.dumps(h,indent=2)+"\n").encode();_atomic(root,files);return {"status":"redone" if redo else "undone","revision":e["revision_after" if redo else "revision_before"],"recovered":recovered}
def undo_batch(build_dir, expected_revision=None):return _action(build_dir, expected_revision=expected_revision)
def redo_batch(build_dir, expected_revision=None):return _action(build_dir,True,expected_revision)

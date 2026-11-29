"""Transactional batch edits with persisted history."""
from __future__ import annotations
import base64,json,os,time,uuid
from dataclasses import replace
from pathlib import Path
from agent_api import load_world
from constraints import validate_world
from features import Feature,FeatureSet
from world_model import Bounds,ObjectRecord,WorldRecord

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
def _atomic(root,files):
    old={n:(root/n).read_bytes() if (root/n).exists() else None for n in files}; ts=[]
    try:
        for n,d in files.items():t=root/f".batch-edit-{uuid.uuid4().hex}.tmp";t.write_bytes(d);ts.append((t,root/n))
        j=root/".batch-edit-journal";j.write_text(json.dumps([str(d) for _,d in ts]))
        for t,d in ts:os.replace(t,d)
        j.unlink(missing_ok=True)
    except OSError:
        for n,d in old.items(): (root/n).unlink(missing_ok=True) if d is None else (root/n).write_bytes(d)
        for t,_ in ts:t.unlink(missing_ok=True)
        (root/".batch-edit-journal").unlink(missing_ok=True);raise
def _result(rev,req,ao,af,status="committed"):return {"status":status,"revision":rev,"operations_applied":len(req.get("operations",[])),"affected_objects":sorted(set(ao)),"affected_features":sorted(set(af)),"repaired_objects":[],"unresolved_constraints":[]}
def execute_batch(build_dir,request,dry_run=False):
    start=time.perf_counter();root=Path(build_dir);rp=root/"revision.json"
    try:request=_read_request(request)
    except ValueError as e:return _failure("invalid_json" if str(e)=="invalid_json" else "invalid_argument",0,message=str(e))
    try:
        rev=json.loads(rp.read_text()).get("revision",0) if rp.exists() else 0;world=load_world(root);side=json.loads((root/"sidecar.json").read_text()) if (root/"sidecar.json").exists() else {};cfg=side.get("config",{});fp=root/"features.json";fs=FeatureSet.from_dict(json.loads(fp.read_text())) if fp.exists() else FeatureSet();h=_hist(root)
        if request.get("expected_revision") is not None and request["expected_revision"]!=rev:return _failure("revision_conflict",rev,message="expected revision does not match current revision")
        rid=request.get("request_id")
        for e in h["entries"][:h["cursor"]]:
            if rid is not None and e.get("request_id")==rid:return _result(rev,e,e.get("affected_objects",[]),e.get("affected_features",[]),"duplicate_ignored")
    except Exception as e:return _failure("io_error",0,message=str(e))
    objs=list(world.objects);ao=[];af=[]
    try:
        for i,o in enumerate(request["operations"]):
            name=o.get("op") if isinstance(o,dict) else None;target=o.get("id") if isinstance(o,dict) else None
            if name not in {"object_add","object_remove","object_move","object_rotate","object_scale","feature_remove","feature_set_params","feature_add"}:return _failure("unknown_operation",rev,i,message="unknown operation")
            if name=="object_add":
                r=_record(o)
                if any(x.id==r.id for x in objs):return _failure("duplicate_id",rev,i,r.id,"object ID already exists")
                objs.append(r);ao.append(r.id)
            elif name.startswith("object_"):
                if "id" not in o:return _failure("invalid_argument",rev,i,message="missing id")
                p=next((j for j,x in enumerate(objs) if x.id==target),None)
                if p is None:return _failure("unknown_id",rev,i,target,"unknown object ID")
                r=objs[p]
                if r.fixed and name!="object_remove":return _failure("fixed_object",rev,i,target,"fixed object cannot be changed")
                if name=="object_remove":objs.pop(p)
                elif name=="object_move":objs[p]=replace(r,position_cm=tuple(o["position_cm"]))
                elif name=="object_rotate":objs[p]=replace(r,rotation_deg=tuple(o["rotation_deg"]))
                else:objs[p]=replace(r,scale=tuple(o["scale"]))
                ao.append(target)
            elif name=="feature_add":
                x=Feature(**o["feature"])
                if any(y.id==x.id for y in fs):return _failure("duplicate_id",rev,i,x.id,"feature ID already exists")
                fs=fs.add(x);af.append(x.id)
            else:
                if "id" not in o:return _failure("invalid_argument",rev,i,message="missing id")
                if not any(x.id==target for x in fs):return _failure("unknown_id",rev,i,target,"unknown feature ID")
                if name=="feature_remove":fs=fs.remove(target)
                else:
                    p=o.get("params",{});ch={"amount_samples":p["amount"]} if "amount" in p else {};ch.update({"radius_cm":p["radius_cm"]} if "radius_cm" in p else {});ch.update({"center_cm":tuple(p["centre_xy"])} if "centre_xy" in p else {});fs=FeatureSet(replace(x,**ch) if x.id==target else x for x in fs)
                af.append(target)
    except (KeyError,TypeError,ValueError) as e:return _failure("invalid_argument",rev,i,target,str(e))
    try:
        before=validate_world(world.objects,world._ground,getattr(world,"_sea_level",0),_bounds(cfg));after=validate_world(objs,world._ground,getattr(world,"_sea_level",0),_bounds(cfg))
        for oid,vs in after["violations"].items():
            old={json.dumps(v,sort_keys=True) for v in before["violations"].get(oid,[])};new=[v for v in vs if json.dumps(v,sort_keys=True) not in old]
            if new:return _failure("protected_region" if any(v["kind"]=="protected_intrusion" for v in new) else "constraint_violation",rev,target=oid,message=new[0]["detail"])
        if dry_run:r=_result(rev,request,ao,af,"dry_run");r["elapsed_ms"]=round((time.perf_counter()-start)*1000,3);return r
        nw=WorldRecord(world.frame,objs);changed={}
        if nw.to_dict()!=world.to_dict():changed["objects.json"]=(json.dumps(nw.to_dict(),indent=2)+"\n").encode()
        if fp.exists() and fs.to_dict()!=json.loads(fp.read_text()):changed["features.json"]=(json.dumps(fs.to_dict(),indent=2)+"\n").encode()
        elif not fp.exists() and len(fs):changed["features.json"]=(json.dumps(fs.to_dict(),indent=2)+"\n").encode()
        nrev=rev+1;changed["revision.json"]=(json.dumps({"revision":nrev},indent=2)+"\n").encode();old={n:(root/n).read_bytes() if (root/n).exists() else ((json.dumps({"revision":0},indent=2)+"\n").encode() if n=="revision.json" else b"") for n in changed};entry={"batch_id":uuid.uuid4().hex,"request_id":request.get("request_id"),"revision_before":rev,"revision_after":nrev,"operations_applied":len(request["operations"]),"affected_objects":sorted(set(ao)),"affected_features":sorted(set(af)),"files":{n:{"before":base64.b64encode(b).decode(),"after":base64.b64encode(changed[n]).decode()} for n,b in old.items()}}
        h["entries"]=h["entries"][:h["cursor"]]+[entry];h["cursor"]=len(h["entries"]);changed["history.json"]=(json.dumps(h,indent=2)+"\n").encode();_atomic(root,changed);r=_result(nrev,request,ao,af);r["elapsed_ms"]=round((time.perf_counter()-start)*1000,3);return r
    except OSError as e:return _failure("io_error",rev,message=str(e),rejected=False)
    except Exception as e:return _failure("constraint_violation",rev,message=str(e))
def _action(build_dir,redo=False):
    root=Path(build_dir);h=_hist(root);c=h["cursor"]
    if (not redo and c==0) or (redo and c==len(h["entries"])):return {"status":"nothing_to_redo" if redo else "nothing_to_undo","revision":json.loads((root/"revision.json").read_text()).get("revision",0) if (root/"revision.json").exists() else 0}
    e=h["entries"][c if redo else c-1];files={n:base64.b64decode(v["after" if redo else "before"]) for n,v in e["files"].items()};h["cursor"]=c+1 if redo else c-1;files["history.json"]=(json.dumps(h,indent=2)+"\n").encode();_atomic(root,files);return {"status":"redone" if redo else "undone","revision":e["revision_after" if redo else "revision_before"]}
def undo_batch(build_dir):return _action(build_dir)
def redo_batch(build_dir):return _action(build_dir,True)

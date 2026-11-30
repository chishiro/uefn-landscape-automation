"""Summary-only structured queries over an offline world build."""
from __future__ import annotations
import math
from collections import OrderedDict
from pathlib import Path
from heightmap_png import read_heightmap
from world_model import Bounds, Frame, WorldRecord
from surface_query import HeightmapGround
from constraints import check_collisions, check_object_on_ground, TOLERANCES_BY_KIND, validate_world
from coords import sample_to_cm
from spatial_grid import ObjectGrid

_WORLD_CACHE_CAPACITY = 4
_WORLD_CACHE = OrderedDict()

def _result(**value): value["schema_version"] = 1; return value
def load_world(build_dir):
    root = Path(build_dir)
    if not (root/"objects.json").exists(): raise ValueError("missing objects.json")
    if not (root/"heightmap.png").exists(): raise ValueError("missing heightmap.png")
    world = WorldRecord.from_dict(__import__('json').loads((root/"objects.json").read_text(encoding="utf-8")))
    samples, _ = read_heightmap(root/"heightmap.png")
    world._samples = samples
    world._ground = HeightmapGround(samples, {"scale_xyz_cm": [100,100,100], "location_z_cm": 0}, world.frame)
    sidecar = root/"sidecar.json"
    if sidecar.exists():
        data = __import__('json').loads(sidecar.read_text(encoding="utf-8")); cfg = data.get("config", {}); tr = cfg.get("transform", {})
        world._ground = HeightmapGround(samples, {"scale_xyz_cm": tr.get("scale_xyz_cm", [100,100,100]), "location_z_cm": tr.get("location_z_cm", 0)}, world.frame)
        world._sea_level = sample_to_cm(cfg.get("sea_level_sample", 0), tr.get("location_z_cm", 0), tr.get("scale_xyz_cm", [100,100,100])[2])
    return world


def _world_file_stamps(root):
    paths = [root / "heightmap.png", root / "objects.json"]
    config = root / "sidecar.json"
    if config.exists():
        paths.append(config)
    return tuple((path.name, path.stat().st_mtime_ns, path.stat().st_size) for path in paths)


def load_world_cached(build_dir):
    root = Path(build_dir).resolve()
    stamps = _world_file_stamps(root)
    entry = _WORLD_CACHE.get(root)
    if entry is not None and entry[0] == stamps:
        _WORLD_CACHE.move_to_end(root)
        return entry[1]
    world = load_world(root)
    _WORLD_CACHE[root] = (stamps, world)
    _WORLD_CACHE.move_to_end(root)
    while len(_WORLD_CACHE) > _WORLD_CACHE_CAPACITY:
        _WORLD_CACHE.popitem(last=False)
    return world


def clear_world_cache():
    _WORLD_CACHE.clear()
def _grid(world):
    if not hasattr(world, "_object_grid"):
        world._object_grid = ObjectGrid(world.objects)
    return world._object_grid
def _surface(world, x, y):
    found = world._ground.query_at(x, y)
    return found[0] if found else None
def get_height(world,x_cm,y_cm):
    s=_surface(world,x_cm,y_cm); return _result(height_cm=s.height_cm) if s else _result(error="outside heightmap coverage")
def get_slope(world,x_cm,y_cm):
    s=_surface(world,x_cm,y_cm); return _result(slope_deg=math.degrees(math.acos(max(-1,min(1,s.normal[2]))))) if s else _result(error="outside heightmap coverage")
def get_normal(world,x_cm,y_cm):
    s=_surface(world,x_cm,y_cm); return _result(normal=list(s.normal)) if s else _result(error="outside heightmap coverage")
def _xy_bounds(b): return Bounds((b[0],b[1],-float('inf')),(b[2],b[3],float('inf')))
def _json_bound(value): return value if math.isfinite(value) else None
def _json_bounds(bounds):
    return {"min": [_json_bound(value) for value in bounds.min_xyz],
            "max": [_json_bound(value) for value in bounds.max_xyz]}
def get_bounds(world):
    h,w=len(world._samples),len(world._samples[0]); frame=world.frame; terrain=Bounds((frame.origin_xy_cm[0],frame.origin_xy_cm[1],-float('inf')),(frame.origin_xy_cm[0]+(w-1)*frame.unit_cm,frame.origin_xy_cm[1]+(h-1)*frame.unit_cm,float('inf')))
    objects=None
    for o in world.objects: objects=Bounds((o.bounds_xy()[0],o.bounds_xy()[1],-float('inf')),(o.bounds_xy()[2],o.bounds_xy()[3],float('inf'))) if objects is None else objects.union(Bounds((o.bounds_xy()[0],o.bounds_xy()[1],-float('inf')),(o.bounds_xy()[2],o.bounds_xy()[3],float('inf'))))
    return _result(heightmap_bounds=_json_bounds(terrain), object_bounds=None if objects is None else _json_bounds(objects))
def get_region_summary(world,bounds_xy):
    vals=[]; slopes=[]
    frame = world.frame; rows, columns = len(world._samples), len(world._samples[0])
    col_min = max(0, math.ceil((bounds_xy[0] - frame.origin_xy_cm[0]) / frame.unit_cm))
    col_max = min(columns - 1, math.floor((bounds_xy[2] - frame.origin_xy_cm[0]) / frame.unit_cm))
    row_min = max(0, math.ceil((bounds_xy[1] - frame.origin_xy_cm[1]) / frame.unit_cm))
    row_max = min(rows - 1, math.floor((bounds_xy[3] - frame.origin_xy_cm[1]) / frame.unit_cm))
    for r in range(row_min, row_max + 1):
      for c in range(col_min, col_max + 1):
        x,y=frame.local_to_world(c,r); s=_surface(world,x,y)
        vals.append(s.height_cm); slopes.append(math.degrees(math.acos(max(-1,min(1,s.normal[2])))))
    return _result(min_height_cm=min(vals) if vals else None,max_height_cm=max(vals) if vals else None,mean_height_cm=sum(vals)/len(vals) if vals else None,mean_slope_deg=sum(slopes)/len(slopes) if slopes else None,sample_count=len(vals))
def get_objects_in_bounds(world,bounds_xy,limit=100):
    b=_xy_bounds(bounds_xy)
    records = _grid(world).query_bounds(*bounds_xy) if len(world.objects) > 200 else world.objects
    found=[{"id":o.id,"kind":o.kind,"position_cm":list(o.position_cm)} for o in records if _xy_bounds(o.bounds_xy()).intersects(b)]
    return _result(objects=found[:limit],truncated=len(found)>limit)
def find_flat_regions(world,min_size_cm,max_slope_deg):
    regions=[]; step=world.frame.unit_cm; h,w=len(world._samples),len(world._samples[0])
    for r in range(h):
      for c in range(w):
        s=_surface(world,*world.frame.local_to_world(c,r)); slope=math.degrees(math.acos(max(-1,min(1,s.normal[2]))))
        if slope<=max_slope_deg: regions.append({"bounds_xy":[world.frame.local_to_world(c,r)[0],world.frame.local_to_world(c,r)[1],world.frame.local_to_world(c,r)[0]+step,world.frame.local_to_world(c,r)[1]+step],"mean_slope_deg":slope,"size_cm":step*step})
    return _result(regions=sorted([x for x in regions if x["size_cm"]>=min_size_cm],key=lambda x:x["size_cm"],reverse=True)[:100])

def buildable_regions(world, min_area_cm2, max_slope_deg, min_width_cm):
    """Return connected (4-neighbour) low-slope regions suitable for building."""
    h, w = len(world._samples), len(world._samples[0]); good = set()
    for r in range(h):
        for c in range(w):
            surface = _surface(world, *world.frame.local_to_world(c, r))
            slope = math.degrees(math.acos(max(-1, min(1, surface.normal[2]))))
            if slope <= max_slope_deg: good.add((r, c))
    regions = []; seen = set(); cell_area = world.frame.unit_cm ** 2
    for start in sorted(good):
        if start in seen: continue
        stack, component = [start], []; seen.add(start)
        while stack:
            r, c = stack.pop(); component.append((r, c))
            for neighbour in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                if neighbour in good and neighbour not in seen: seen.add(neighbour); stack.append(neighbour)
        rs, cs = zip(*component); min_r, max_r, min_c, max_c = min(rs), max(rs), min(cs), max(cs)
        x0, y0 = world.frame.local_to_world(min_c, min_r); x1, y1 = world.frame.local_to_world(max_c, max_r)
        bounds = [x0, y0, x1 + world.frame.unit_cm, y1 + world.frame.unit_cm]
        width = min((max_c-min_c+1) * world.frame.unit_cm, (max_r-min_r+1) * world.frame.unit_cm)
        slopes = [math.degrees(math.acos(max(-1,min(1,_surface(world,*world.frame.local_to_world(c,r)).normal[2])))) for r,c in component]
        area = len(component) * cell_area
        if area >= min_area_cm2 and width >= min_width_cm:
            regions.append({"id": len(regions), "area_cm2": area, "bounds_xy": bounds,
                            "min_width_cm": width, "mean_slope_deg": sum(slopes)/len(slopes), "cell_count": len(component)})
    regions.sort(key=lambda item: (-item["area_cm2"], item["id"]))
    return regions
def find_nearest_object(world,x_cm,y_cm,kind=None):
    o = (_grid(world).nearest(x_cm, y_cm, kind) if len(world.objects) > 200 else
         min((o for o in world.objects if kind is None or o.kind == kind),
             key=lambda o: math.hypot(o.position_cm[0]-x_cm, o.position_cm[1]-y_cm), default=None))
    if not o:return _result(object=None)
    return _result(object={"id":o.id,"kind":o.kind,"distance_cm":math.hypot(o.position_cm[0]-x_cm,o.position_cm[1]-y_cm)})
def check_collision(world,object_id):
    o=world.get(object_id); violations=check_object_on_ground(o,world._ground,TOLERANCES_BY_KIND.get(o.kind),getattr(world,'_sea_level',0))+[v for v in check_collisions(world.objects) if v.object_id==object_id]; return _result(object_id=object_id,violations=[v.__dict__ for v in violations])
def validate_world_summary(world,sea_level_cm,protected_regions):
    result=validate_world(world.objects,world._ground,sea_level_cm,[_xy_bounds(x) for x in protected_regions]); return _result(counts=result["counts"],violating_ids=[k for k,v in result["violations"].items() if v])

"""Transactional stage-1 batch edits for offline world builds."""
from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import replace
from pathlib import Path

from agent_api import load_world
from constraints import check_protected, check_object_on_ground, resolve_tolerance, validate_world
from features import Feature, FeatureSet
from world_model import Bounds, ObjectRecord, WorldRecord


def _failure(code, revision, index=None, target=None, message=None, *, rejected=True):
    return {"status": "rejected" if rejected else "rolled_back", "error": {"code": code,
            "operation_index": index, "target_id": target, "message": message or code},
            "revision": revision, "rollback": "not_needed" if rejected else "complete"}


def _read_request(request):
    if isinstance(request, str):
        try: request = json.loads(request)
        except (TypeError, json.JSONDecodeError) as exc: raise ValueError("invalid_json") from exc
    if not isinstance(request, dict) or request.get("schema_version") != 1 or not isinstance(request.get("operations"), list):
        raise ValueError("invalid_argument")
    return request


def _feature(data):
    return Feature(**data)


def _bounds(config):
    return tuple(Bounds(tuple(item[:3]), tuple(item[3:6])) if len(item) == 6 else
                 Bounds((item[0], item[1], -float("inf")), (item[2], item[3], float("inf")))
                 for item in config.get("protected_regions", ()))


def _record(op):
    required = ("kind", "id", "position_cm", "rotation_deg", "scale", "footprint_half_extent_cm", "height_cm")
    if any(key not in op for key in required): raise ValueError("missing argument")
    return ObjectRecord(op["id"], op["kind"], tuple(op["position_cm"]), tuple(op["rotation_deg"]), tuple(op["scale"]),
                        footprint_half_extent_cm=tuple(op["footprint_half_extent_cm"]), height_cm=op["height_cm"],
                        pivot_offset_cm=tuple(op.get("pivot_offset_cm", (0, 0, 0))), fixed=bool(op.get("fixed", False)),
                        depends_on=tuple(op.get("depends_on", ())), protected=bool(op.get("protected", False)))


def execute_batch(build_dir, request, dry_run=False):
    started = time.perf_counter(); root = Path(build_dir)
    revision_path = root / "revision.json"
    try:
        request = _read_request(request)
    except ValueError as exc:
        code = "invalid_json" if str(exc) == "invalid_json" else "invalid_argument"
        return _failure(code, 0, message=str(exc))
    try:
        revision = json.loads(revision_path.read_text()).get("revision", 0) if revision_path.exists() else 0
        original = {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}
        world = load_world(root)
        sidecar = json.loads((root / "sidecar.json").read_text()) if (root / "sidecar.json").exists() else {}
        config = sidecar.get("config", {})
        features_path = root / "features.json"
        feature_set = FeatureSet.from_dict(json.loads(features_path.read_text())) if features_path.exists() else FeatureSet()
        if request.get("expected_revision") is not None and request["expected_revision"] != revision:
            return _failure("revision_conflict", revision, message="expected revision does not match current revision")
    except Exception as exc:
        return _failure("io_error", 0, message=str(exc))

    objects = list(world.objects); affected_objects = []; affected_features = []
    try:
        for index, op in enumerate(request["operations"]):
            if not isinstance(op, dict) or op.get("op") not in {"object_add", "object_remove", "object_move", "object_rotate", "object_scale", "feature_remove", "feature_set_params", "feature_add"}:
                return _failure("unknown_operation", revision, index, message="unknown operation")
            name = op["op"]; target = op.get("id")
            if name == "object_add":
                record = _record(op)
                if any(item.id == record.id for item in objects): return _failure("duplicate_id", revision, index, record.id, "object ID already exists")
                objects.append(record); affected_objects.append(record.id)
            elif name.startswith("object_"):
                if "id" not in op: return _failure("invalid_argument", revision, index, message="missing id")
                pos = next((i for i, item in enumerate(objects) if item.id == target), None)
                if pos is None: return _failure("unknown_id", revision, index, target, "unknown object ID")
                record = objects[pos]
                if record.fixed and name != "object_remove": return _failure("fixed_object", revision, index, target, "fixed object cannot be changed")
                if name == "object_remove": objects.pop(pos)
                elif name == "object_move": objects[pos] = replace(record, position_cm=tuple(op["position_cm"]))
                elif name == "object_rotate": objects[pos] = replace(record, rotation_deg=tuple(op["rotation_deg"]))
                else: objects[pos] = replace(record, scale=tuple(op["scale"]))
                affected_objects.append(target)
            elif name == "feature_add":
                item = _feature(op["feature"])
                if any(x.id == item.id for x in feature_set): return _failure("duplicate_id", revision, index, item.id, "feature ID already exists")
                feature_set = feature_set.add(item); affected_features.append(item.id)
            else:
                if "id" not in op: return _failure("invalid_argument", revision, index, message="missing id")
                if not any(x.id == target for x in feature_set): return _failure("unknown_id", revision, index, target, "unknown feature ID")
                if name == "feature_remove": feature_set = feature_set.remove(target)
                else:
                    params = op.get("params", {}); changes = {}
                    if "amount" in params: changes["amount_samples"] = params["amount"]
                    if "radius_cm" in params: changes["radius_cm"] = params["radius_cm"]
                    if "centre_xy" in params: changes["center_cm"] = tuple(params["centre_xy"])
                    feature_set = FeatureSet(replace(x, **changes) if x.id == target else x for x in feature_set)
                affected_features.append(target)
    except (KeyError, TypeError, ValueError) as exc:
        return _failure("invalid_argument", revision, index, target, str(exc))

    try:
        protected = _bounds(config); ground = world._ground; sea = getattr(world, "_sea_level", 0)
        before = validate_world(world.objects, ground, sea, protected)
        after = validate_world(objects, ground, sea, protected)
        old_ids = set(before["violations"])
        for object_id, violations in after["violations"].items():
            old = {json.dumps(v, sort_keys=True) for v in before["violations"].get(object_id, [])}
            new = [v for v in violations if json.dumps(v, sort_keys=True) not in old]
            if new:
                code = "protected_region" if any(v["kind"] == "protected_intrusion" for v in new) else "constraint_violation"
                return _failure(code, revision, target=object_id, message=new[0]["detail"])
        if dry_run:
            return {"status": "dry_run", "revision": revision, "operations_applied": len(request["operations"]), "affected_objects": sorted(set(affected_objects)), "affected_features": sorted(set(affected_features)), "repaired_objects": [], "unresolved_constraints": [], "elapsed_ms": round((time.perf_counter()-started)*1000, 3)}
        changed = {}
        new_world = WorldRecord(world.frame, objects)
        if new_world.to_dict() != world.to_dict(): changed["objects.json"] = (json.dumps(new_world.to_dict(), indent=2) + "\n").encode()
        if features_path.exists() and feature_set.to_dict() != json.loads(original["features.json"]): changed["features.json"] = (json.dumps(feature_set.to_dict(), indent=2) + "\n").encode()
        elif not features_path.exists() and len(feature_set): changed["features.json"] = (json.dumps(feature_set.to_dict(), indent=2) + "\n").encode()
        new_revision = revision + 1; changed["revision.json"] = (json.dumps({"revision": new_revision}, indent=2) + "\n").encode()
        temps = []
        for name, data in changed.items():
            temp = root / f".batch-edit-{uuid.uuid4().hex}.tmp"; temp.write_bytes(data); temps.append((temp, root / name))
        journal = root / ".batch-edit-journal"; journal.write_text(json.dumps([str(dst) for _, dst in temps]))
        for temp, dst in temps: os.replace(temp, dst)
        journal.unlink(missing_ok=True)
        return {"status": "committed", "revision": new_revision, "operations_applied": len(request["operations"]), "affected_objects": sorted(set(affected_objects)), "affected_features": sorted(set(affected_features)), "repaired_objects": [], "unresolved_constraints": [], "elapsed_ms": round((time.perf_counter()-started)*1000, 3)}
    except OSError as exc:
        for name, data in original.items():
            try: (root / name).write_bytes(data)
            except OSError: pass
        for name in ("objects.json", "features.json", "revision.json"):
            if name not in original:
                try: (root / name).unlink()
                except FileNotFoundError: pass
        for p in root.glob(".batch-edit-*"): p.unlink(missing_ok=True)
        return _failure("io_error", revision, message=str(exc), rejected=False)
    except Exception as exc:
        return _failure("constraint_violation", revision, message=str(exc))

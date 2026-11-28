"""Write edited object placements back into an offline world build."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from agent_api import load_world
from constraints import resolve_tolerance
from incremental import apply_update, plan_dict
from revalidate import revalidate_loop
from world_model import Bounds, ObjectRecord, WorldRecord

_FIELDS = ("position_cm", "height_cm", "footprint_half_extent_cm", "kind",
           "fixed", "protected", "depends_on")


def _record(value):
    return value if isinstance(value, ObjectRecord) else ObjectRecord(**value)


def diff_records(old_records, edited_records):
    """Return changed, added, and removed IDs without mutating either input."""
    old = {_record(item).id: _record(item) for item in old_records}
    new = {_record(item).id: _record(item) for item in edited_records}
    changed = [object_id for object_id, record in new.items()
               if object_id in old and any(getattr(old[object_id], field) != getattr(record, field)
                                           for field in _FIELDS)]
    return {"changed_ids": changed,
            "added_ids": [object_id for object_id in new if object_id not in old],
            "removed_ids": [object_id for object_id in old if object_id not in new]}


def _bounds(item):
    values = item.get("bounds", item.get("bounds_xy"))
    if not isinstance(values, list) or len(values) != 4:
        raise ValueError("protected regions require bounds [min_x, min_y, max_x, max_y]")
    return Bounds((values[0], values[1], -float("inf")), (values[2], values[3], float("inf")))


def writeback(build_dir, edited_doc, output_dir, sea_level_cm, tolerance_overrides=None):
    root, output = Path(build_dir), Path(output_dir)
    if output.exists() and any(output.iterdir()):
        raise ValueError("output directory must not exist or must be empty")
    if output.resolve() == root.resolve():
        raise ValueError("output directory must differ from build directory")
    world = load_world(root)
    edited = WorldRecord.from_dict(edited_doc)
    diff = diff_records(world.objects, edited.objects)
    if diff["added_ids"] or diff["removed_ids"]:
        raise ValueError("write-back rejects added or removed object IDs")
    originals = {record.id: record for record in world.objects}
    accepted, rejected = [], []
    final = []
    for record in edited.objects:
        original = originals[record.id]
        if record != original and (original.fixed or original.protected):
            rejected.append(record.id)
            final.append(original)
        else:
            final.append(record)
            if record != original:
                accepted.append(record.id)
    sidecar = root / "sidecar.json"
    sidecar_data = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.exists() else {}
    config = sidecar_data.get("config", {})
    protected = tuple(_bounds(item) for item in config.get("protected_regions", []))
    overrides = tolerance_overrides or config.get("tolerance_overrides", {})
    tolerances = {record.id: resolve_tolerance(record.kind, overrides.get(record.kind)) for record in final}
    unchanged = world._samples
    incremental_result = apply_update(unchanged, unchanged, config.get("transform", {}), world.frame,
                                      final, sea_level_cm, {}, protected, 0)
    revalidated = revalidate_loop(final, world._ground, tolerances, sea_level_cm, protected)
    passed = revalidated.passed and not rejected
    report = {"changed_ids": diff["changed_ids"], "accepted_ids": accepted,
              "rejected_ids": rejected, "affected_ids": list(diff["changed_ids"]),
              "fixed_affected_ids": list(incremental_result["plan"].fixed_affected_ids),
              "incremental_plan": plan_dict(incremental_result["plan"]),
              "revalidate": {"passed": revalidated.passed, "rounds": revalidated.rounds,
                             "unresolved": revalidated.unresolved}, "passed": passed}
    output.mkdir(parents=True, exist_ok=True)
    result_world = WorldRecord(world.frame, revalidated.records)
    (output / "objects.json").write_text(json.dumps(result_world.to_dict(), indent=2) + "\n", encoding="utf-8")
    (output / "update_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output / "update_report.md").write_text("# Edit write-back report\n\n" +
        f"- Changed IDs: {', '.join(diff['changed_ids']) or 'none'}\n"
        f"- Affected IDs: {', '.join(report['affected_ids']) or 'none'}\n"
        f"- Revalidation passed: {revalidated.passed}\n- Passed: {passed}\n\n"
        "Nothing is verified in UEFN.\n", encoding="utf-8")
    return report

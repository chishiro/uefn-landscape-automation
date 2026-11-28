"""Apply offline mountain and lake edits to a copied world build."""
from __future__ import annotations

import json
from pathlib import Path

from constraints import validate_world
from coords import sample_to_cm
from erosion import thermal_erosion
from features import FeatureSet, apply_features
from heightmap_png import read_heightmap, write_heightmap
from surface_query import HeightmapGround
from terrain_generator import generate_heightmap
from world_model import Bounds, Frame, WorldRecord


def _bounds(item):
    values = item.get("bounds", item.get("bounds_xy"))
    if not isinstance(values, list) or len(values) != 4:
        raise ValueError("protected regions require bounds [min_x, min_y, max_x, max_y]")
    return Bounds((values[0], values[1], -float("inf")), (values[2], values[3], float("inf")))


def _load_features(path):
    return FeatureSet.from_dict(json.loads(path.read_text(encoding="utf-8")))


def apply_feature_writeback(build_dir, feature_edits_path, output_dir, sea_level_sample=None):
    root, output = Path(build_dir), Path(output_dir)
    if not (root / "features.json").is_file():
        raise ValueError("build directory has no features.json")
    if output.exists() and any(output.iterdir()):
        raise ValueError("output directory must not exist or must be empty")
    if output.resolve() == root.resolve():
        raise ValueError("output directory must differ from build directory")
    original = _load_features(root / "features.json")
    edited = _load_features(Path(feature_edits_path))
    old_ids, new_ids = {item.id for item in original}, {item.id for item in edited}
    if old_ids != new_ids:
        raise ValueError("feature write-back rejects added or removed feature IDs")
    old = {item.id: item for item in original}
    changed = [item.id for item in edited if item != old[item.id]]
    sidecar = json.loads((root / "sidecar.json").read_text(encoding="utf-8"))
    config = sidecar.get("config", {})
    transform = config["transform"]
    samples = generate_heightmap(config["width"], config["height"], config["seed"],
                                 config["terrain"]["type"], config["terrain"].get("params"))
    erosion = config.get("erosion")
    if erosion is not None:
        samples = thermal_erosion(samples, transform.get("unit_cm", 100.0), erosion["talus_deg"],
                                  erosion["iterations"], erosion["rate"])
    frame = Frame(tuple(transform["origin_xy_cm"]), transform.get("unit_cm", 100.0))
    samples = apply_features(samples, edited, frame, transform.get("unit_cm", 100.0))
    objects_data = json.loads((root / "objects.json").read_text(encoding="utf-8"))
    world = WorldRecord.from_dict(objects_data)
    ground = HeightmapGround(samples, {"scale_xyz_cm": transform["scale_xyz_cm"],
                                       "location_z_cm": transform["location_z_cm"]}, frame)
    sea_sample = config.get("sea_level_sample") if sea_level_sample is None else sea_level_sample
    sea_cm = sample_to_cm(sea_sample, transform["location_z_cm"], transform["scale_xyz_cm"][2])
    protected = tuple(_bounds(item) for item in config.get("protected_regions", []))
    validation = validate_world(world.objects, ground, sea_cm, protected, config.get("tolerance_overrides", {}))
    passed = bool(validation["passed"])
    output.mkdir(parents=True, exist_ok=True)
    write_heightmap(output / "heightmap.png", samples)
    (output / "features.json").write_text(json.dumps(edited.to_dict(), indent=2) + "\n", encoding="utf-8")
    report = {"schema_version": 1, "changed_ids": changed, "validation": validation,
              "passed": passed, "not_verified_in_uefn": True}
    (output / "feature_writeback_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output / "feature_writeback_report.md").write_text(
        "# Feature write-back report\n\n" +
        f"- Changed IDs: {', '.join(changed) or 'none'}\n- Validation passed: {passed}\n\n"
        "Not verified in UEFN.\n", encoding="utf-8")
    return report

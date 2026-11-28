"""Export, edit, and verify offline world-build configurations."""
from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any

_REQUIRED = ("width", "height", "seed", "terrain", "transform", "sea_level_sample")
_FILES = ("heightmap.png", "objects.json", "report.json", "report.md")


def _validate_config(config: Any) -> dict:
    if not isinstance(config, dict):
        raise ValueError("saved config must be an object")
    missing = [key for key in _REQUIRED if key not in config]
    if missing:
        raise ValueError("saved config missing " + ", ".join(missing))
    if not isinstance(config["terrain"], dict) or "type" not in config["terrain"]:
        raise ValueError("terrain must be an object with type")
    if not isinstance(config["transform"], dict):
        raise ValueError("transform must be an object")
    for key in ("origin_xy_cm", "scale_xyz_cm"):
        expected = 2 if key == "origin_xy_cm" else 3
        value = config["transform"].get(key)
        if not isinstance(value, (list, tuple)) or len(value) != expected:
            raise ValueError(f"transform.{key} must contain {expected} values")
    if "placements" in config:
        _validate_placements(config["placements"])
    return config


def _validate_placements(placements: Any) -> None:
    if not isinstance(placements, list):
        raise ValueError("placements must be an array")
    for index, spec in enumerate(placements):
        if not isinstance(spec, dict):
            raise ValueError(f"placements[{index}] must be an object")
        if "kind" not in spec:
            raise ValueError(f"placements[{index}] missing kind")
        if "count" in spec:
            try:
                if int(spec["count"]) < 0:
                    raise ValueError
            except (TypeError, ValueError):
                raise ValueError(f"placements[{index}].count must be non-negative") from None


def export_config(build_dir: str | Path, output_path: str | Path, *, overwrite: bool = False) -> dict:
    sidecar_path = Path(build_dir) / "sidecar.json"
    if not sidecar_path.is_file():
        raise ValueError("sidecar.json is missing")
    try:
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"could not read sidecar.json: {exc}") from exc
    if "config" not in sidecar:
        raise ValueError("sidecar.json has no config")
    config = _validate_config(sidecar["config"])
    output = Path(output_path)
    if output.exists() and not overwrite:
        raise ValueError("output file already exists; use overwrite=True")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return config


def verify_roundtrip(build_dir: str | Path, scratch_dir: str | Path) -> dict:
    root, scratch = Path(build_dir), Path(scratch_dir)
    if scratch.exists():
        raise ValueError("scratch directory must not exist")
    handle = tempfile.NamedTemporaryFile(mode="w", suffix=".config.json", dir=scratch.parent,
                                         delete=False, encoding="utf-8")
    config_path = Path(handle.name)
    handle.close()
    config_path.unlink()
    try:
        config = export_config(root, config_path, overwrite=False)
        from world_build import build_world
        build_world(config, scratch)
    finally:
        if config_path.exists():
            config_path.unlink()
    files = {}
    for name in _FILES:
        original = root / name
        candidate = scratch / name
        if not original.is_file() or not candidate.is_file():
            files[name] = False
            continue
        files[name] = hashlib.sha256(original.read_bytes()).hexdigest() == hashlib.sha256(candidate.read_bytes()).hexdigest()
    return {**files, "files": files, "passed": all(files.values())}


def apply_placement_overrides(config: dict, overrides: list[dict]) -> dict:
    _validate_config(config)
    _validate_placements(overrides)
    result = dict(config)
    result["placements"] = [dict(item) for item in overrides]
    return result

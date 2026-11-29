"""Offline UEFN export package creation and verification."""
from __future__ import annotations
import hashlib, json, shutil
from pathlib import Path

FILES = ("heightmap.png", "objects.json", "report.json", "report.md", "sidecar.json", "water_mask.png", "roads.json", "caves.json", "biomes.png")

def export_package(build_output_dir, package_dir):
    source, package = Path(build_output_dir), Path(package_dir)
    state_path = source / "terrain_state.json"
    if state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        stale = state.get("derived_stale", [])
        if stale:
            raise ValueError("stale_derived:" + ",".join(stale))
        if state.get("features_revision", 0) > state.get("generated_features_revision", 0):
            raise ValueError("stale_terrain")
    if package.exists() and any(package.iterdir()): raise ValueError("package directory must not exist or must be empty")
    if not source.is_dir(): raise ValueError("build output directory does not exist")
    package.mkdir(parents=True, exist_ok=True)
    names = [name for name in FILES if (source / name).is_file()]
    names += [path.relative_to(source).as_posix() for path in source.rglob("*") if path.is_file() and path.suffix.lower() in (".obj", ".fbx", ".glb")]
    if not names: raise ValueError("build output has no exportable files")
    for name in names:
        (package / name).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(source / name, package / name)
    sidecar = source / "sidecar.json"
    sidecar_hash = hashlib.sha256(sidecar.read_bytes()).hexdigest() if sidecar.exists() else None
    (package / "UEFN_IMPORT.md").write_text("""# UEFN import checklist

- Import `heightmap.png` as a 16-bit grayscale heightmap into the existing Landscape with the same transform.
- Check dimensions.
- Place objects from `objects.json` by hand or with a supported UEFN workflow.
- Re-check constraints.

Nothing was verified in UEFN. Verified in UEFN: false.
""", encoding="utf-8")
    names.append("UEFN_IMPORT.md")
    config = json.loads(sidecar.read_text(encoding="utf-8")).get("config", {}) if sidecar.exists() else {}
    manifest = {"schema_version": 1, "source_sidecar_sha256": sidecar_hash,
                "verified_in_uefn": False, "files": {name: {"size": (package/name).stat().st_size,
                "sha256": hashlib.sha256((package/name).read_bytes()).hexdigest()} for name in names},
                "dimensions": {"width": config.get("width"), "height": config.get("height")},
                "transform": config.get("transform")}
    (package / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest

def verify_package(package_dir):
    package = Path(package_dir); manifest = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
    files = {}
    for name, expected in manifest.get("files", {}).items():
        path = package / name
        actual = path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == expected["sha256"] and path.stat().st_size == expected["size"]
        files[name] = {"status": "ok" if actual else "mismatch"}
    required = {"heightmap.png", "objects.json", "report.json", "UEFN_IMPORT.md"}
    listed = set(manifest.get("files", {}))
    passed = manifest.get("schema_version") == 1 and bool(listed) and required <= listed and all(item["status"] == "ok" for item in files.values())
    return {"schema_version": manifest.get("schema_version"), "files": files, "passed": passed}

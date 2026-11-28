"""Create a user-run UEFN editor verification checklist."""
from __future__ import annotations

import hashlib, json, os, tempfile
from pathlib import Path


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_editor_checklist(package_dir):
    package = Path(package_dir)
    target = package / "UEFN_EDITOR_CHECKLIST.md"
    if target.exists():
        raise ValueError("refusing to overwrite UEFN_EDITOR_CHECKLIST.md")
    manifest_path = package / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    text = """# UEFN editor check checklist

no UEFN check was performed by the tool. Run these checks manually in UEFN and record the result below.

1. Confirm the landscape size and transform match `landscape_settings.json`.
2. Import `heightmap.png` as a 16-bit heightmap.
3. Compare height samples at three known points.
4. Confirm the weightmap layer names match the intended layers.
5. Place objects from `objects.json` by their coordinates.
6. Check protected areas and water.
7. Record the result and the UEFN version.

| Check | Result | Notes |
|---|---|---|
| Size and transform | | |
| 16-bit heightmap import | | |
| Three height samples | | |
| Weightmap layer names | | |
| Object coordinates | | |
| Protected areas and water | | |
| Overall result / UEFN version | | |
"""
    target.write_text(text, encoding="utf-8")
    manifest.setdefault("files", {})[target.name] = {"size": target.stat().st_size, "sha256": _sha256(target)}
    fd, temp_name = tempfile.mkstemp(dir=manifest_path.parent, prefix="manifest.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(manifest, handle, indent=2); handle.write("\n")
        os.replace(temp_name, manifest_path)
    finally:
        if os.path.exists(temp_name): os.unlink(temp_name)
    return manifest["files"][target.name]

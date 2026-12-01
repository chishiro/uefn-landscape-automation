from __future__ import annotations
import json, platform, sys
from importlib import metadata
from pathlib import Path

def run(subcommand_count: int = 0):
    modules = {}
    for name in ("numpy", "scipy"):
        try:
            __import__(name); modules[name] = "present"
        except ImportError:
            modules[name] = "absent"
    info = {"version": platform.python_version(), "is_3_11": (sys.version_info[:2] == (3, 11))}
    package_version = "unknown"
    try:
        package_version = metadata.version("uefn-landscape-automation")
    except metadata.PackageNotFoundError:
        try:
            in_project = False
            for line in (Path(__file__).parents[1] / "pyproject.toml").read_text(encoding="utf-8").splitlines():
                if line.strip() == "[project]":
                    in_project = True
                elif in_project and line.startswith("["):
                    break
                elif in_project and line.strip().startswith("version ="):
                    package_version = line.split("=", 1)[1].strip().strip('"'); break
        except (OSError, ValueError):
            pass
    result = {"python": info, "modules": modules, "platform": platform.platform(),
              "package_version": package_version, "registered_subcommands": subcommand_count,
              "status": "ok" if info["is_3_11"] and all(v == "present" for v in modules.values()) else "warn"}
    return result, 0 if sys.version_info[:2] >= (3, 9) else 1

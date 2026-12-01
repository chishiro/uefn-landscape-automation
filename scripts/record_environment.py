"""Print a standard-library-only environment record."""
import json, os, platform, shutil, sys
def _ram():
    if hasattr(os, "sysconf"):
        try: return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        except (ValueError, OSError): pass
    return None
try:
    import importlib.util
    numpy = importlib.util.find_spec("numpy") is not None
    scipy = importlib.util.find_spec("scipy") is not None
except Exception:
    numpy = scipy = False
print(json.dumps({"cpu": platform.processor() or platform.machine(), "ram_bytes": _ram(), "os": platform.platform(), "python": platform.python_version(), "numpy_present": numpy, "scipy_present": scipy}, sort_keys=True))

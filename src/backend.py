"""Optional numerical backend selection."""
from __future__ import annotations

import importlib


def select_backend(requested: str) -> str:
    """Select ``auto``, standard-library ``python``, or optional ``numpy``."""
    if requested not in {"auto", "python", "numpy"}:
        raise ValueError("backend must be one of: auto, python, numpy")
    if requested == "python":
        return "python"
    try:
        importlib.import_module("numpy")
        available = True
    except ImportError:
        available = False
    if requested == "numpy":
        if not available:
            raise RuntimeError("NumPy backend requested, but numpy is not installed")
        return "numpy"
    return "numpy" if available else "python"

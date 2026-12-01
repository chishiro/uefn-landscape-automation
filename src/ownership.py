"""Canonical ownership handling for offline mutation safety."""
from pcg_bridge import OwnershipTag

_MANAGED_BY = {"pcg": OwnershipTag.PCG_GENERATED, "landscape_tool": OwnershipTag.TOOL_MANAGED}

def normalize_ownership(value) -> OwnershipTag:
    if isinstance(value, OwnershipTag): return value
    if isinstance(value, dict):
        values = []
        if value.get("owner") is not None: values.append(normalize_ownership(value["owner"]))
        if value.get("managed_by") is not None: values.append(normalize_ownership(value["managed_by"]))
        if not values: raise ValueError("missing ownership")
        if any(tag is not values[0] for tag in values[1:]): raise ValueError("contradictory ownership")
        return values[0]
    if isinstance(value, str):
        if value in _MANAGED_BY: return _MANAGED_BY[value]
        try: return OwnershipTag[value]
        except KeyError:
            try: return OwnershipTag(value)
            except ValueError: raise ValueError("unknown ownership") from None
    raise ValueError("unknown ownership")

def tool_may_change(record) -> bool:
    try: return normalize_ownership(record) in (OwnershipTag.PCG_GENERATED, OwnershipTag.TOOL_MANAGED)
    except ValueError: return False

def can_edit(record, *, action='update') -> bool:
    if not isinstance(record, dict) or record.get('fixed') or record.get('protected'): return False
    try: return normalize_ownership(record) in (OwnershipTag.PCG_GENERATED, OwnershipTag.TOOL_MANAGED)
    except ValueError: return False

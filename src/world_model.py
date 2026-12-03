"""Small, explicit shared spatial model for offline world records."""

from dataclasses import dataclass, field
from enum import Enum
import math
import re
from typing import Any


WORLD_MODEL_VERSION = 1
_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def _tuple(values: Any, length: int, name: str) -> tuple[float, ...]:
    if not isinstance(values, (list, tuple)):
        raise ValueError(f"{name} must be a sequence")
    result = tuple(float(value) for value in values)
    if len(result) != length:
        raise ValueError(f"{name} must contain {length} values")
    return result


@dataclass(frozen=True)
class Frame:
    origin_xy_cm: tuple[float, float]
    unit_cm: float = 100.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "origin_xy_cm", _tuple(self.origin_xy_cm, 2, "origin_xy_cm"))
        if self.unit_cm <= 0:
            raise ValueError("unit_cm must be positive")
        object.__setattr__(self, "unit_cm", float(self.unit_cm))

    def world_to_local(self, x_cm: float, y_cm: float) -> tuple[float, float]:
        return ((x_cm - self.origin_xy_cm[0]) / self.unit_cm,
                (y_cm - self.origin_xy_cm[1]) / self.unit_cm)

    def local_to_world(self, u: float, v: float) -> tuple[float, float]:
        return (self.origin_xy_cm[0] + u * self.unit_cm,
                self.origin_xy_cm[1] + v * self.unit_cm)


@dataclass(frozen=True)
class Bounds:
    min_xyz: tuple[float, float, float]
    max_xyz: tuple[float, float, float]

    def __post_init__(self) -> None:
        minimum = _tuple(self.min_xyz, 3, "min_xyz")
        maximum = _tuple(self.max_xyz, 3, "max_xyz")
        if any(a > b for a, b in zip(minimum, maximum)):
            raise ValueError("min_xyz must not be greater than max_xyz")
        object.__setattr__(self, "min_xyz", minimum)
        object.__setattr__(self, "max_xyz", maximum)

    def contains(self, point: tuple[float, float, float]) -> bool:
        point = _tuple(point, 3, "point")
        return all(a <= p <= b for a, p, b in zip(self.min_xyz, point, self.max_xyz))

    def intersects(self, other: "Bounds") -> bool:
        return all(a <= d and c <= b for a, b, c, d in zip(
            self.min_xyz, self.max_xyz, other.min_xyz, other.max_xyz))

    def union(self, other: "Bounds") -> "Bounds":
        return Bounds(tuple(min(a, c) for a, c in zip(self.min_xyz, other.min_xyz)),
                      tuple(max(b, d) for b, d in zip(self.max_xyz, other.max_xyz)))

    def expanded(self, margin_cm: float) -> "Bounds":
        if margin_cm < 0:
            raise ValueError("margin_cm must not be negative")
        return Bounds(tuple(value - margin_cm for value in self.min_xyz),
                      tuple(value + margin_cm for value in self.max_xyz))


class SurfaceKind(str, Enum):
    GROUND = "ground"
    CAVE_FLOOR = "cave_floor"
    CAVE_WALL = "cave_wall"
    CAVE_CEILING = "cave_ceiling"
    BUILDING_FLOOR = "building_floor"
    BUILDING_ROOF = "building_roof"
    BRIDGE_DECK = "bridge_deck"
    WATER_SURFACE = "water_surface"
    WATER_BED = "water_bed"


def footprint_world_geometry(position_cm, rotation_deg, scale, pivot_offset_cm,
                             footprint_half_extent_cm):
    """Map a local rectangular footprint to world space.

    ``aabb_xy`` is the fast broad-phase bound.  Exact contact tests should use
    ``corners_xy`` (or the corresponding rotated footprint), not the AABB.
    """
    x, y, z = (float(v) for v in position_cm)
    px, py, pz = (float(v) for v in pivot_offset_cm)
    sx, sy = float(scale[0]), float(scale[1])
    hx, hy = float(footprint_half_extent_cm[0]) * sx, float(footprint_half_extent_cm[1]) * sy
    angle = math.radians(float(rotation_deg[2])); c, s = math.cos(angle), math.sin(angle)
    center = (x + px, y + py, z + pz)
    corners = tuple((center[0] + dx * c - dy * s, center[1] + dx * s + dy * c)
                    for dx in (-hx, hx) for dy in (-hy, hy))
    xs, ys = zip(*corners)
    return {"center_cm": center, "half_extents_cm": (abs(hx * c) + abs(hy * s), abs(hx * s) + abs(hy * c)),
            "corners_xy": corners, "aabb_xy": (min(xs), min(ys), max(xs), max(ys))}


def estimate_footprint_half_extent_from_aabb(aabb_half_x_cm: float,
                                             aabb_half_y_cm: float,
                                             yaw_deg: float,
                                             determinant_epsilon: float = 1e-9) -> tuple[float, float]:
    """Estimate drawn local half extents from an actor AABB and yaw.

    This is valid only when the supplied AABB comes from the drawn footprint
    geometry alone.  It must not be used to recover a footprint from an AABB
    that also includes collision, attachments, or other actor bounds.
    """
    aabb_half_x_cm, aabb_half_y_cm = float(aabb_half_x_cm), float(aabb_half_y_cm)
    if not all(math.isfinite(value) and value >= 0
               for value in (aabb_half_x_cm, aabb_half_y_cm)):
        raise ValueError("AABB half extents must be finite and non-negative")
    angle = math.radians(float(yaw_deg))
    c, s = abs(math.cos(angle)), abs(math.sin(angle))
    determinant = c * c - s * s
    if abs(determinant) < determinant_epsilon:
        raise ValueError("yaw is degenerate for AABB footprint recovery")
    a = (c * aabb_half_x_cm - s * aabb_half_y_cm) / determinant
    b = (-s * aabb_half_x_cm + c * aabb_half_y_cm) / determinant
    if a < -determinant_epsilon or b < -determinant_epsilon:
        raise ValueError("AABB half extents are inconsistent with yaw")
    return max(0.0, a), max(0.0, b)


@dataclass(frozen=True)
class ObjectRecord:
    id: str
    kind: str
    position_cm: tuple[float, float, float]
    rotation_deg: tuple[float, float, float]
    scale: tuple[float, float, float]
    pivot_offset_cm: tuple[float, float, float] = (0.0, 0.0, 0.0)
    footprint_half_extent_cm: tuple[float, float] = (0.0, 0.0)
    fixed: bool = False
    depends_on: tuple[str, ...] = ()
    protected: bool = False
    height_cm: float = 0.0
    contact_bottom_offset_cm: float | None = None
    role: str = "visual"

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id or not _ID_RE.fullmatch(self.id):
            raise ValueError("id must be a non-empty string containing only letters, digits, dash, or underscore")
        object.__setattr__(self, "position_cm", _tuple(self.position_cm, 3, "position_cm"))
        if any(not math.isfinite(value) for value in self.position_cm):
            raise ValueError("position_cm must contain finite numbers")
        object.__setattr__(self, "rotation_deg", _tuple(self.rotation_deg, 3, "rotation_deg"))
        if any(not math.isfinite(value) for value in self.rotation_deg):
            raise ValueError("rotation_deg must contain finite numbers")
        scale = _tuple(self.scale, 3, "scale")
        if any(value <= 0 for value in scale):
            raise ValueError("scale values must be positive")
        if any(not math.isfinite(value) for value in scale):
            raise ValueError("scale values must be finite")
        object.__setattr__(self, "scale", scale)
        object.__setattr__(self, "pivot_offset_cm", _tuple(self.pivot_offset_cm, 3, "pivot_offset_cm"))
        if any(not math.isfinite(value) for value in self.pivot_offset_cm):
            raise ValueError("pivot_offset_cm must contain finite numbers")
        extent = _tuple(self.footprint_half_extent_cm, 2, "footprint_half_extent_cm")
        if any(not math.isfinite(value) for value in extent):
            raise ValueError("footprint half extents must be finite")
        if any(value < 0 for value in extent):
            raise ValueError("footprint half extents must be non-negative")
        object.__setattr__(self, "footprint_half_extent_cm", extent)
        if not math.isfinite(float(self.height_cm)) or float(self.height_cm) < 0:
            raise ValueError("height_cm must be finite and non-negative")
        object.__setattr__(self, "height_cm", float(self.height_cm))
        if self.contact_bottom_offset_cm is not None:
            offset = float(self.contact_bottom_offset_cm)
            if not math.isfinite(offset):
                raise ValueError("contact_bottom_offset_cm must be finite")
            object.__setattr__(self, "contact_bottom_offset_cm", offset)
        if self.role not in {"visual", "hidden_device", "underwater_visual"}:
            raise ValueError("role must be visual, hidden_device, or underwater_visual")
        dependencies = tuple(self.depends_on)
        if any(not isinstance(value, str) or not value or not _ID_RE.fullmatch(value) for value in dependencies):
            raise ValueError("depends_on must contain valid object IDs")
        object.__setattr__(self, "depends_on", dependencies)

    def bounds_xy(self) -> tuple[float, float, float, float]:
        return footprint_world_geometry(self.position_cm, self.rotation_deg, self.scale,
                                        self.pivot_offset_cm, self.footprint_half_extent_cm)["aabb_xy"]


@dataclass
class WorldRecord:
    frame: Frame
    objects: list[ObjectRecord] = field(default_factory=list)
    version: int = WORLD_MODEL_VERSION

    def __post_init__(self) -> None:
        if self.version != WORLD_MODEL_VERSION:
            raise ValueError(f"Unknown world model version: {self.version}")
        ids = [record.id for record in self.objects]
        if len(ids) != len(set(ids)):
            raise ValueError("Object IDs must be unique")
        known = set(ids)
        allowed = {"building", "tree", "rock", "bridge", "ground"}
        unknown = sorted({record.kind for record in self.objects if record.kind not in allowed})
        if unknown:
            raise ValueError(f"Unknown object kind: {', '.join(unknown)}")
        missing = sorted({dependency for record in self.objects for dependency in record.depends_on if dependency not in known})
        if missing:
            raise ValueError(f"Dependencies reference unknown IDs: {', '.join(missing)}")

    def get(self, object_id: str) -> ObjectRecord:
        for record in self.objects:
            if record.id == object_id:
                return record
        raise KeyError(object_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "frame": {"origin_xy_cm": list(self.frame.origin_xy_cm), "unit_cm": self.frame.unit_cm},
            "objects": [{
                "id": record.id, "kind": record.kind, "position_cm": list(record.position_cm),
                "rotation_deg": list(record.rotation_deg), "scale": list(record.scale),
                "pivot_offset_cm": list(record.pivot_offset_cm),
                "footprint_half_extent_cm": list(record.footprint_half_extent_cm),
                "fixed": record.fixed, "depends_on": list(record.depends_on), "protected": record.protected,
                "height_cm": record.height_cm,
                "role": record.role,
                **({"contact_bottom_offset_cm": record.contact_bottom_offset_cm}
                   if record.contact_bottom_offset_cm is not None else {}),
            } for record in self.objects],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "WorldRecord":
        version = data.get("version")
        if version != WORLD_MODEL_VERSION:
            raise ValueError(f"Unknown world model version: {version}")
        frame_data = data["frame"]
        objects = [ObjectRecord(**item) for item in data.get("objects", [])]
        return cls(Frame(tuple(frame_data["origin_xy_cm"]), frame_data.get("unit_cm", 100.0)), objects, version)

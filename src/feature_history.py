"""Feature-level undo/redo history using compact one-feature patches."""
from __future__ import annotations

from typing import Any

from features import Feature, FeatureSet, FEATURE_SCHEMA_VERSION

HISTORY_SCHEMA_VERSION = 1


def _feature_dict(feature: Feature | None) -> dict[str, Any] | None:
    if feature is None:
        return None
    return FeatureSet([feature]).to_dict()["features"][0]


def _feature(value: dict[str, Any] | None) -> Feature | None:
    return None if value is None else Feature(**value)


class FeatureHistory:
    def __init__(self, current: FeatureSet | None = None):
        self.current = current if current is not None else FeatureSet()
        self._undo: list[dict[str, Any]] = []
        self._redo: list[dict[str, Any]] = []

    @staticmethod
    def _find(features: FeatureSet, feature_id: str) -> Feature:
        for feature in features:
            if feature.id == feature_id:
                return feature
        raise ValueError(f"unknown feature ID: {feature_id}")

    def apply(self, operation: str, *args) -> FeatureSet:
        before = None
        after = None
        if operation == "add":
            feature = args[0]
            if not isinstance(feature, Feature):
                raise ValueError("add requires a Feature")
            after = feature
            updated = self.current.add(feature)
        elif operation == "remove":
            feature_id = args[0]
            before = self._find(self.current, feature_id)
            updated = self.current.remove(feature_id)
        elif operation == "move":
            feature_id, center_cm = args
            before = self._find(self.current, feature_id)
            updated = self.current.move(feature_id, center_cm)
            after = self._find(updated, feature_id)
        elif operation == "resize":
            feature_id, radius_cm = args
            before = self._find(self.current, feature_id)
            updated = self.current.resize(feature_id, radius_cm)
            after = self._find(updated, feature_id)
        elif operation == "modify":
            feature_id, amount_samples = args
            before = self._find(self.current, feature_id)
            updated = self.current.modify(feature_id, amount_samples=amount_samples)
            after = self._find(updated, feature_id)
        else:
            raise ValueError(f"unknown feature operation: {operation}")
        if operation == "add":
            patch = {"operation": operation, "before": None, "after": _feature_dict(after)}
        elif operation == "remove":
            patch = {"operation": operation, "before": _feature_dict(before), "after": None}
        else:
            patch = {"operation": operation, "before": _feature_dict(before), "after": _feature_dict(after)}
        self.current = updated
        self._undo.append(patch)
        self._redo.clear()
        return self.current

    def _apply_patch(self, patch: dict[str, Any], forward: bool) -> FeatureSet:
        source = _feature(patch["before"] if forward else patch["after"])
        target = _feature(patch["after"] if forward else patch["before"])
        if source is None and target is not None:
            self.current = self.current.add(target)
        elif source is not None and target is None:
            self.current = self.current.remove(source.id)
        elif source is not None and target is not None:
            self.current = self.current.remove(source.id).add(target)
        else:
            raise ValueError("invalid empty feature patch")
        return self.current

    def undo(self) -> FeatureSet:
        if not self._undo:
            raise ValueError("nothing to undo")
        patch = self._undo.pop()
        self._apply_patch(patch, False)
        self._redo.append(patch)
        return self.current

    def redo(self) -> FeatureSet:
        if not self._redo:
            raise ValueError("nothing to redo")
        patch = self._redo.pop()
        self._apply_patch(patch, True)
        self._undo.append(patch)
        return self.current

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": HISTORY_SCHEMA_VERSION, "current": self.current.to_dict(),
                "undo": self._undo, "redo": self._redo}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FeatureHistory":
        if data.get("schema_version") != HISTORY_SCHEMA_VERSION:
            raise ValueError(f"Unknown feature history schema version: {data.get('schema_version')}")
        result = cls(FeatureSet.from_dict(data["current"]))
        result._undo = list(data.get("undo", []))
        result._redo = list(data.get("redo", []))
        return result

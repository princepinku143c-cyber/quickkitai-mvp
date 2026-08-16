"""Skill registry with register/unregister/enable/disable and versioning."""
from __future__ import annotations

import importlib
import threading
from typing import Any, Callable, Dict, List, Optional


class SkillRecord:
    def __init__(self, name: str, cls: type, version: str = "1.0.0") -> None:
        self.name = name
        self.cls = cls
        self.version = version
        self.enabled = True
        self.errors: List[str] = []

    def __repr__(self) -> str:
        return f"SkillRecord(name={self.name!r}, version={self.version!r}, enabled={self.enabled})"


class SkillRegistry:
    def __init__(self) -> None:
        self._skills: Dict[str, SkillRecord] = {}
        self._lock = threading.RLock()

    def register(self, name: str, cls: Any, version: str = "1.0.0") -> None:
        with self._lock:
            if name in self._skills:
                raise ValueError(f"Skill already registered: {name}")
            self._skills[name] = SkillRecord(name=name, cls=cls, version=version or "1.0.0")

    def unregister(self, name: str) -> None:
        with self._lock:
            if name not in self._skills:
                raise KeyError(name)
            del self._skills[name]

    def enable(self, name: str) -> None:
        with self._lock:
            self._skills[name].enabled = True

    def disable(self, name: str) -> None:
        with self._lock:
            self._skills[name].enabled = False

    def get(self, name: str) -> SkillRecord:
        with self._lock:
            r = self._skills.get(name)
            if not r:
                raise KeyError(name)
            return r

    def all(self) -> List[SkillRecord]:
        with self._lock:
            return list(self._skills.values())

    def load_module(self, module_path: str) -> List[str]:
        """Import all SmartSkill subclasses from a module and register them."""
        mod = importlib.import_module(module_path)
        names: List[str] = []
        for obj in vars(mod).values():
            try:
                if isinstance(obj, type) and obj is not __import__("smart_skills.skill_base", fromlist=["SmartSkill"]).SmartSkill:
                    if hasattr(obj, "metadata") and hasattr(obj, "action"):
                        name = obj.metadata.name
                        self.register(name=name, cls=obj, version=getattr(obj.metadata, "version", "1.0.0"))
                        names.append(name)
            except Exception as e:
                continue
        return names


_registry = SkillRegistry()


def registry() -> SkillRegistry:
    return _registry

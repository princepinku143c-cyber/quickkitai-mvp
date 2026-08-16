"""Dynamic YAML-based skill loader for production skills."""
from __future__ import annotations

import importlib.util
import os
import sys
from typing import Any, Dict, List


def load_from_yaml(path: str) -> List[Dict[str, Any]]:
    import yaml  # type: ignore
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
        return data.get("skills", [])
    except Exception:
        return []


def load_skill_file(path: str, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(f"smart_skills.skills.{name}", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # type: ignore[index]
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    for obj in vars(mod).values():
        if isinstance(obj, type) and name in getattr(obj, "metadata", {}).get("name", ""):
            return obj
    raise ImportError(f"No SmartSkill found in {path}")

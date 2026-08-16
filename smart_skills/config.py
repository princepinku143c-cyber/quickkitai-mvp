"""Configuration loader with .env + YAML support and hot reload intent."""
from __future__ import annotations

import os
import threading
import time
from typing import Any, Dict

import yaml


class Config:
    def __init__(self) -> None:
        self._data: Dict[str, Any] = {}
        self._last_mtimes: Dict[str, float] = {}
        self._lock = threading.RLock()
        self._watch_thread: Optional[threading.Thread] = None
        self._watched: list[str] = []
        self.reload()

    def reload(self) -> None:
        with self._lock:
            self._data = {}
            self._load_yaml("/opt/data/quickkitai_mvp/smart_skills/config.yaml")
            self._load_env("/opt/data/quickkitai_mvp/.env")

    def _load_yaml(self, path: str) -> None:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                self._data["yaml"] = yaml.safe_load(fh) or {}
                self._last_mtimes[path] = os.path.getmtime(path)
        except Exception:
            self._data["yaml"] = {}

    def _load_env(self, path: str) -> None:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    self._data.setdefault("env", {})[k.strip()] = v.strip()
        except Exception:
            pass

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            y = self._data.get("yaml") or {}
            env = self._data.get("env") or {}
            dot = self._get_dot(y, key)
            if dot is not None:
                return dot
            return env.get(key, default)

    def watch(self, paths: list[str], callback) -> None:
        self._watched = paths or []

        def _watch() -> None:
            while True:
                time.sleep(5)
                with self._lock:
                    for path in self._watched:
                        m = os.path.getmtime(path) if os.path.exists(path) else None
                        if m and self._last_mtimes.get(path) != m:
                            self._load_yaml(path)
                            callback(path)

        t = threading.Thread(target=_watch, daemon=True)
        t.start()
        self._watch_thread = t

    @staticmethod
    def _get_dot(d: Any, key: str) -> Any:
        if d is None:
            return None
        parts = key.split(".")
        cur = d
        for p in parts:
            if isinstance(cur, dict) and p in cur:
                cur = cur[p]
            else:
                return None
        return cur


_instance: Optional[Config] = None
_initialized = False


def get_config() -> Config:
    global _instance, _initialized
    if _instance is None:
        _instance = Config()
        _initialized = True
    return _instance

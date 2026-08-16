"""Smart Skill: mlflow — local ML experiment tracking store using JSON/YAML."""
from __future__ import annotations

import os
import threading
import time
from typing import Any, Dict, List, Optional, Sequence

import yaml

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult
from smart_skills.security import validate_safe_output, redact_secrets

_DEFAULT_STORE_PATH = "/opt/data/quickkitai_mvp/smart_skills/mlflow_store.yaml"
_DEFAULT_LOCK = threading.RLock()


class MLflowSkill(SmartSkill):
    metadata = SkillMetadata(
        name="mlflow",
        version="1.0.0",
        description="ML experiment tracking via local JSON/YAML store.",
        timeout_seconds=60.0,
        retry_attempts=2,
        retry_backoff=0.5,
    )

    def __init__(self, store_path: Optional[str] = None) -> None:
        super().__init__()
        self._store_path = store_path or _DEFAULT_STORE_PATH
        self._lock = _DEFAULT_LOCK

    def _store_read(self) -> Dict[str, Any]:
        try:
            with open(self._store_path, "r", encoding="utf-8") as fh:
                data = yaml.safe_load(fh) or {}
                if not isinstance(data, dict):
                    data = {}
        except FileNotFoundError:
            data = {}
        except Exception:
            data = {}
        data.setdefault("experiments", {})
        return data

    def _store_write(self, data: Dict[str, Any]) -> None:
        os.makedirs(os.path.dirname(self._store_path) or ".", exist_ok=True)
        with open(self._store_path, "w", encoding="utf-8") as fh:
            yaml.safe_dump(data, fh, sort_keys=True, allow_unicode=True)

    def create_experiment(self, name: str) -> SkillResult:
        """Create a new experiment and return its id.

        If an experiment with the same name exists, return its existing id.
        """
        def _run() -> Dict[str, Any]:
            name_sanitized = validate_safe_output(name)
            with self._lock:
                data = self._store_read()
                experiments = data.setdefault("experiments", {})
                for exp_id, payload in experiments.items():
                    if payload.get("name") == name_sanitized:
                        return {"experiment_id": str(exp_id), "name": name_sanitized, "status": "existing"}
                exp_id = str(int(time.time() * 1000)) if experiments else "1"
                if str(exp_id) in experiments:
                    exp_id = str(max(int(x) for x in experiments.keys()) + 1)
                experiments[exp_id] = {
                    "name": name_sanitized,
                    "created_at": time.time(),
                    "runs": {},
                }
                self._store_write(data)
                return {"experiment_id": str(exp_id), "name": name_sanitized, "status": "created"}

        return self._execute_with_retry("create_experiment", _run)

    def log_run(
        self,
        experiment_id: str,
        params: Optional[Dict[str, Any]] = None,
        metrics: Optional[Dict[str, Any]] = None,
        artifacts: Optional[Dict[str, Any]] = None,
    ) -> SkillResult:
        """Log a new run in `experiment_id`.

        Parameters:
        - `experiment_id`: target experiment id from `create_experiment`.
        - `params`, `metrics`, `artifacts`: arbitrary stored payloads.
        """
        def _run() -> Dict[str, Any]:
            with self._lock:
                data = self._store_read()
                experiments = data.setdefault("experiments", {})
                if experiment_id not in experiments:
                    return {
                        "success": False,
                        "experiment_id": experiment_id,
                        "error": "experiment_not_found",
                    }
                run_id = f"run_{int(time.time()*1000)}"
                experiments[experiment_id]["runs"][run_id] = {
                    "params": validate_safe_output(params or {}),
                    "metrics": validate_safe_output(metrics or {}),
                    "artifacts": validate_safe_output(artifacts or {}),
                    "started_at": time.time(),
                    "status": "RUNNING",
                }
                self._store_write(data)
                return {"run_id": run_id, "experiment_id": experiment_id, "success": True}

        return self._execute_with_retry("log_run", _run)

    def search_runs(self, experiment_id: str) -> SkillResult:
        """Return all runs for `experiment_id`.

        Matches mlflow-style search semantics by filtering only if an id is given; otherwise returns all experiments' runs.
        """
        def _run() -> Dict[str, Any]:
            with self._lock:
                data = self._store_read()
                experiments = data.get("experiments", {})
                if experiment_id and experiment_id in experiments:
                    return {"experiment_id": experiment_id, "runs": redact_secrets(experiments[experiment_id].get("runs", {}))}
                if experiment_id:
                    return {"experiment_id": experiment_id, "runs": {}, "error": "experiment_not_found"}
                return {"experiments": redact_secrets(experiments)}

        return self._execute_with_retry("search_runs", _run)

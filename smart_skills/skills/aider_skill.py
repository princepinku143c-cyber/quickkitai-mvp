"""Smart Skill: aider — AI pair programming diff/change tracker with review checks."""
from __future__ import annotations

import difflib
import hashlib
import os
import re
import yaml
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult
from smart_skills.security import validate_safe_output, redact_secrets


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class AiderSkill(SmartSkill):
    metadata = SkillMetadata(
        name="aider",
        version="1.0.0",
        description="AI pair programming: diff tracking, suggested edits, review checks.",
        timeout_seconds=120.0,
        retry_attempts=2,
        retry_backoff=0.5,
    )

    _INDEX_PATH = "/opt/data/quickkitai_mvp/smart_skills/aider_index.json"
    _EDIT_PATH = "/opt/data/quickkitai_mvp/smart_skills/aider_edits.json"

    def __init__(self, index_path: Optional[str] = None, edit_path: Optional[str] = None) -> None:
        super().__init__()
        self._index_path = index_path or self._INDEX_PATH
        self._edit_path = edit_path or self._EDIT_PATH
        self._lock = None
        self._index = self._read_json(self._index_path, default={})
        self._edits = self._read_json(self._edit_path, default={})

    @staticmethod
    def _read_json(path: str, default: Dict[str, Any]) -> Dict[str, Any]:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                value = yaml.safe_load(fh)
                return value if isinstance(value, dict) else dict(default)
        except FileNotFoundError:
            return dict(default)
        except Exception:
            return dict(default)

    @staticmethod
    def _write_json(path: str, obj: Dict[str, Any]) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            yaml.safe_dump(obj, fh, sort_keys=True, allow_unicode=True)

    def _file_hash(self, file_path: str) -> str:
        h = hashlib.sha256()
        path = Path(file_path)
        if path.exists():
            h.update(path.read_bytes())
        return h.hexdigest()

    def _baseline_text(self, file_path: str) -> str:
        path = Path(file_path)
        if not path.exists():
            return ""
        return path.read_text(encoding="utf-8", errors="replace")

    def suggest_edit(self, file_path: str, instruction: str) -> SkillResult:
        """Record a suggested edit and queue a place-holder diff.

        Returns an `edit_id`; call `apply_edit(file_path, edit_id)` to persist a concrete patch.
        """
        def _run() -> Dict[str, Any]:
            safe_path = validate_safe_output(file_path)
            safe_instruction = validate_safe_output(instruction)
            if not Path(safe_path).exists():
                return {"edit_id": None, "success": False, "error": "file_not_found"}
            base_text = self._baseline_text(safe_path)
            current_hash = self._file_hash(safe_path)
            original_hash = self._index.get(safe_path, {}).get("last_hash")
            diff_text = ""
            if original_hash and original_hash != current_hash:
                prior_text = self._index.get(safe_path, {}).get("last_text", base_text)
                diff_text = "\n".join(difflib.unified_diff(
                    prior_text.splitlines(),
                    base_text.splitlines(),
                    fromfile="prior",
                    tofile="current",
                    lineterm=""
                ))
            staged_lines = [
                f"# SUGGESTED EDIT from instruction:\n# {safe_instruction}",
                "# Apply this edit by constructing a unified diff patch or replacement.",
            ]
            edit_id = f"edit_{int(datetime.now(timezone.utc).timestamp()*1000)}"
            edit_record = {
                "edit_id": edit_id,
                "file_path": safe_path,
                "instruction": safe_instruction,
                "created_at": _ts(),
                "status": "suggested",
                "base_hash": current_hash,
                "diff_vs_last": diff_text,
                "placeholder": staged_lines,
            }
            self._edits[edit_id] = edit_record
            self._index.setdefault(safe_path, {})
            self._index[safe_path]["last_hash"] = current_hash
            self._index[safe_path]["last_text"] = base_text
            self._write_json(self._index_path, self._index)
            self._write_json(self._edit_path, self._edits)
            return {"edit_id": edit_id, "success": True, "status": "suggested"}

        return self._execute_with_retry("suggest_edit", _run)

    def review(self, file_path: str) -> SkillResult:
        """Run lightweight review checks: size change, suspicious imports, long lines."""
        def _run() -> Dict[str, Any]:
            safe_path = validate_safe_output(file_path)
            if not Path(safe_path).exists():
                return {"success": False, "error": "file_not_found"}
            text = self._baseline_text(safe_path)
            issues: List[Dict[str, Any]] = []
            lines = text.splitlines()
            long_lines = [i + 1 for i, ln in enumerate(lines) if len(ln) > 120]
            if long_lines:
                issues.append({"type": "long_lines", "count": len(long_lines), "sample_lines": long_lines[:20]})
            suspicious_imports = [
                ln for ln in (ll.strip() for ll in lines)
                if ln.lower().startswith("import os") or ln.lower().startswith("import subprocess") or ln.lower().startswith("import sys")
            ]
            if suspicious_imports:
                issues.append({"type": "suspicious_imports", "count": len(suspicious_imports), "samples": suspicious_imports[:10]})
            for term in ("password", "api_key", "secret", "token"):
                matches = [i + 1 for i, ln in enumerate(lines) if term in ln.lower()]
                if matches:
                    issues.append({"type": "hardcoded_potential_secret", "term": term, "lines": matches[:10]})
            return {"success": True, "file_path": safe_path, "issues": issues, "cleared": len(issues) == 0}

        return self._execute_with_retry("review", _run)

    def apply_edit(self, file_path: str, edit_id: str) -> SkillResult:
        """Apply an edit place-holder by recording status move.

        Because there is no execution sandbox, we do not modify files automatically.
        Status becomes `queued_for_apply`; reconciler tooling may consume `edits/{edit_id}`.
        """
        def _run() -> Dict[str, Any]:
            safe_path = validate_safe_output(file_path)
            safe_edit_id = validate_safe_output(edit_id)
            edit = self._edits.get(safe_edit_id)
            if not edit:
                return {"edit_id": safe_edit_id, "success": False, "error": "edit_not_found"}
            if edit.get("file_path") != safe_path:
                return {"edit_id": safe_edit_id, "success": False, "error": "file_path_mismatch"}
            edit["status"] = "queued_for_apply"
            edit["applied_at"] = _ts()
            self._edits[safe_edit_id] = edit
            self._write_json(self._edit_path, self._edits)
            return {"edit_id": safe_edit_id, "success": True, "status": "queued_for_apply"}

        return self._execute_with_retry("apply_edit", _run)

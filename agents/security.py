#!/usr/bin/env python3
"""
QuickKitAI — Security System (Level 7)
=========================================
Enterprise-grade security with:
  1. Role-Based Access Control (RBAC) — agents, actions, resources
  2. Audit Logging — every action recorded with who/when/what
  3. Rate Limiter — prevent abuse and runaway agents
  4. API Key Rotation — automated key lifecycle management
"""

import json
import logging
import os
import time
import uuid
import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

logger = logging.getLogger("security")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
SECURITY_DIR = DATA_DIR / "security"
SECURITY_DIR.mkdir(parents=True, exist_ok=True)

AUDIT_LOG_PATH = LOG_DIR / "audit.jsonl"
RBAC_PATH = SECURITY_DIR / "rbac.json"
KEYS_PATH = SECURITY_DIR / "api_keys.json"
RATE_LOG_PATH = SECURITY_DIR / "rate_limits.json"


# ===================================================================
# 1. ROLE-BASED ACCESS CONTROL
# ===================================================================
class RBACManager:
    """
    Permissions matrix for agents, users, and actions.

    Built-in roles:
      - admin:    full access to everything
      - operator: can run agents, view logs, approve requests
      - agent:    limited to own action_resources
      - viewer:   read-only access

    Each role has a set of allowed (action, resource) tuples.
    """

    DEFAULT_ROLES = {
        "admin": {
            "permissions": ["*:*"],
            "description": "Full system access",
        },
        "operator": {
            "permissions": [
                "agent:run", "agent:view",
                "approve:*", "reject:*",
                "log:view", "plan:create", "plan:view",
                "memory:read", "monitor:view",
            ],
            "description": "Can run agents and approve requests",
        },
        "agent_sales": {
            "permissions": [
                "lead:read", "lead:write", "lead:contact",
                "email:send", "note:write",
                "memory:read", "memory:write",
            ],
            "description": "Sales agent permissions",
        },
        "agent_intel": {
            "permissions": [
                "deal:read", "deal:analyze",
                "lead:read", "report:generate",
                "memory:read", "memory:write",
            ],
            "description": "Intel agent permissions",
        },
        "agent_ops": {
            "permissions": [
                "followup:read", "followup:write",
                "task:read", "task:write",
                "calendar:write", "reminder:send",
                "memory:read", "memory:write",
            ],
            "description": "Ops agent permissions",
        },
        "agent_planner": {
            "permissions": [
                "plan:create", "plan:view", "plan:cancel",
                "task:assign",
                "memory:read", "memory:write",
            ],
            "description": "Planner agent permissions",
        },
        "viewer": {
            "permissions": [
                "*:read", "*:view",
                "log:view", "monitor:view",
            ],
            "description": "Read-only access",
        },
    }

    def __init__(self, path: Path = RBAC_PATH):
        self.path = path
        self._roles: dict = {}
        self._role_assignments: dict = {}  # entity -> [role1, role2]
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                with open(self.path) as f:
                    data = json.load(f)
                self._roles = data.get("roles", self.DEFAULT_ROLES)
                self._role_assignments = data.get("assignments", {})
            except Exception as e:
                logger.warning("Failed to load RBAC: %s — using defaults", e)
                self._roles = dict(self.DEFAULT_ROLES)
                self._role_assignments = {}
        else:
            self._roles = dict(self.DEFAULT_ROLES)
            self._role_assignments = {}
            self._save()

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w") as f:
            json.dump({
                "roles": self._roles,
                "assignments": self._role_assignments,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }, f, indent=2, default=str)

    def assign_role(self, entity: str, role: str) -> bool:
        """Assign a role to an entity (agent name, username, etc.)."""
        if role not in self._roles:
            logger.warning("Unknown role: %s", role)
            return False
        if entity not in self._role_assignments:
            self._role_assignments[entity] = []
        if role not in self._role_assignments[entity]:
            self._role_assignments[entity].append(role)
            self._save()
            audit_log("role.assign", {"entity": entity, "role": role}, "security")
        return True

    def remove_role(self, entity: str, role: str) -> bool:
        """Remove a role from an entity."""
        if entity in self._role_assignments and role in self._role_assignments[entity]:
            self._role_assignments[entity].remove(role)
            if not self._role_assignments[entity]:
                del self._role_assignments[entity]
            self._save()
            audit_log("role.remove", {"entity": entity, "role": role}, "security")
            return True
        return False

    def check_permission(self, entity: str, action: str, resource: str) -> bool:
        """
        Check if entity has permission for (action, resource).
        Returns True/False. Admin has wildcard access.
        """
        if entity not in self._role_assignments:
            entity_roles = ["viewer"]  # default fallback
        else:
            entity_roles = self._role_assignments[entity]

        for role_name in entity_roles:
            role = self._roles.get(role_name)
            if not role:
                continue
            perms = role.get("permissions", [])
            for perm in perms:
                if perm == "*:*":
                    return True  # admin bypass
                allowed_action, allowed_resource = perm.split(":", 1)
                if allowed_action == "*" or allowed_action == action:
                    if allowed_resource == "*" or allowed_resource == resource:
                        return True
        return False

    def check_namespace(self, entity: str, resource_ns: str) -> bool:
        """
        Check if entity has ANY permission for a resource namespace.
        E.g., for 'lead', checks if any permission starts with 'lead:'.
        This is used for event-based access control where we don't know
        the exact verb (read/write/etc.) in advance.
        """
        if entity not in self._role_assignments:
            entity_roles = ["viewer"]
        else:
            entity_roles = self._role_assignments[entity]

        for role_name in entity_roles:
            role = self._roles.get(role_name)
            if not role:
                continue
            perms = role.get("permissions", [])
            for perm in perms:
                if perm == "*:*":
                    return True  # admin bypass
                allowed_action = perm.split(":", 1)[0]
                # Match if wildcard or exact namespace match
                if allowed_action == "*" or allowed_action == resource_ns:
                    return True
        return False

    def require(self, entity: str, action: str, resource: str) -> None:
        """Raise SecurityError if permission denied."""
        if not self.check_permission(entity, action, resource):
            raise SecurityError(f"{entity} lacks {action}:{resource}")

    def list_roles(self) -> dict:
        return dict(self._roles)

    def list_assignments(self) -> dict:
        return dict(self._role_assignments)

    def get_permissions(self, entity: str) -> list:
        """Get all effective permissions for an entity."""
        effective = set()
        entity_roles = self._role_assignments.get(entity, ["viewer"])
        for role_name in entity_roles:
            role = self._roles.get(role_name, {})
            for perm in role.get("permissions", []):
                effective.add(perm)
        return sorted(effective)

    def add_role(self, name: str, permissions: list, description: str = "") -> bool:
        """Define a new role."""
        if name in self._roles:
            return False
        self._roles[name] = {
            "permissions": permissions,
            "description": description or f"Role: {name}",
        }
        self._save()
        return True

    def health(self) -> dict:
        return {
            "roles": len(self._roles),
            "assignments": len(self._role_assignments),
        }


class SecurityError(Exception):
    """Raised when a security check fails."""
    pass


# ===================================================================
# 2. AUDIT LOGGING
# ===================================================================
def audit_log(action: str, details: dict, source: str = "system",
              entity: str = "system") -> str:
    """
    Record an auditable event.

    Returns the event ID. Write-ahead logging to JSONL file.
    """
    event_id = f"aud-{uuid.uuid4().hex[:12]}"
    entry = {
        "id": event_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "entity": entity,
        "source": source,
        "details": details,
    }
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with open(AUDIT_LOG_PATH, "a") as f:
            f.write(json.dumps(entry, default=str) + "\n")
    except Exception as e:
        logger.error("Audit write failed: %s", e)
    return event_id


def query_audit_log(action_filter: str = None, entity_filter: str = None,
                    limit: int = 50, offset: int = 0) -> list:
    """Query the audit log with optional filters."""
    results = []
    if not AUDIT_LOG_PATH.exists():
        return results
    try:
        with open(AUDIT_LOG_PATH) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if action_filter and action_filter not in entry.get("action", ""):
                    continue
                if entity_filter and entity_filter not in entry.get("entity", ""):
                    continue
                results.append(entry)
    except Exception as e:
        logger.error("Audit read failed: %s", e)
    # Newest first
    results.reverse()
    return results[offset:offset + limit]


# ===================================================================
# 3. RATE LIMITER
# ===================================================================
class RateLimiter:
    """
    Sliding window rate limiter per entity+action combination.

    Default: 100 requests per 60 seconds per entity.
    """

    def __init__(self, default_limit: int = 100, window_seconds: int = 60):
        self.default_limit = default_limit
        self.window_seconds = window_seconds
        self._buckets: dict = {}  # key -> list of timestamps

    def _key(self, entity: str, action: str) -> str:
        return f"{entity}:{action}"

    def check(self, entity: str, action: str) -> bool:
        """
        Check if entity is rate-limited for action.
        Returns True if allowed, False if rate-limited.
        """
        key = self._key(entity, action)
        now = time.time()
        cutoff = now - self.window_seconds

        if key not in self._buckets:
            self._buckets[key] = []

        # Prune old entries
        self._buckets[key] = [t for t in self._buckets[key] if t > cutoff]

        if len(self._buckets[key]) >= self.default_limit:
            return False  # rate limited

        self._buckets[key].append(now)
        return True

    def remaining(self, entity: str, action: str) -> int:
        """Get remaining requests in current window."""
        key = self._key(entity, action)
        cutoff = time.time() - self.window_seconds
        if key not in self._buckets:
            return self.default_limit
        active = [t for t in self._buckets[key] if t > cutoff]
        return max(0, self.default_limit - len(active))

    def reset(self, entity: str = None, action: str = None):
        """Reset rate limits. If entity+action None, reset all."""
        if entity and action:
            self._buckets.pop(self._key(entity, action), None)
        elif entity:
            self._buckets = {k: v for k, v in self._buckets.items()
                             if not k.startswith(f"{entity}:")}
        else:
            self._buckets = {}

    def health(self) -> dict:
        return {
            "active_buckets": len(self._buckets),
            "window_seconds": self.window_seconds,
            "default_limit": self.default_limit,
        }


# ===================================================================
# 4. API KEY ROTATION
# ===================================================================
class APIKeyManager:
    """
    Manages API keys with:
      - Auto-generation with metadata
      - Expiry-based rotation
      - Revocation
      - Audit trail
    """

    def __init__(self, path: Path = KEYS_PATH):
        self.path = path
        self._keys: dict = {}
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                with open(self.path) as f:
                    self._keys = json.load(f)
            except Exception:
                self._keys = {}
        else:
            self._keys = {}
            self._save()

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w") as f:
            json.dump(self._keys, f, indent=2, default=str)

    def _hash_key(self, key: str) -> str:
        return hashlib.sha256(key.encode()).hexdigest()[:16]

    def create_key(self, owner: str, role: str = "agent",
                   expiry_days: int = 90, description: str = "") -> str:
        """
        Generate a new API key. Returns the raw key (shown once).
        The key hash is stored; the raw key cannot be retrieved later.
        """
        raw_key = f"qkai_{uuid.uuid4().hex}_{uuid.uuid4().hex[:8]}"
        key_hash = self._hash_key(raw_key)
        key_id = f"key_{uuid.uuid4().hex[:8]}"

        self._keys[key_id] = {
            "key_hash": key_hash,
            "owner": owner,
            "role": role,
            "description": description or f"Key for {owner}",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=expiry_days)).isoformat(),
            "active": True,
            "last_used": None,
        }
        self._save()
        audit_log("key.create", {
            "key_id": key_id, "owner": owner, "role": role,
            "expiry_days": expiry_days,
        }, "security", owner)
        return raw_key  # This is the ONLY time raw key is available

    def validate_key(self, raw_key: str) -> Optional[dict]:
        """Validate a raw API key. Returns key info or None."""
        key_hash = self._hash_key(raw_key)
        for key_id, info in self._keys.items():
            if info["key_hash"] == key_hash and info.get("active", True):
                now = datetime.now(timezone.utc)
                expiry = datetime.fromisoformat(info["expires_at"])
                if now > expiry:
                    logger.warning("Key %s expired at %s", key_id, info["expires_at"])
                    return None
                # Update last used
                info["last_used"] = now.isoformat()
                self._save()
                return {"key_id": key_id, "owner": info["owner"], "role": info["role"]}
        return None

    def revoke_key(self, key_id: str, reason: str = "manual") -> bool:
        """Revoke an API key."""
        if key_id not in self._keys:
            return False
        self._keys[key_id]["active"] = False
        self._keys[key_id]["revoked_at"] = datetime.now(timezone.utc).isoformat()
        self._keys[key_id]["revoke_reason"] = reason
        self._save()
        audit_log("key.revoke", {"key_id": key_id, "reason": reason}, "security")
        return True

    def rotate_expired(self) -> int:
        """Auto-rotate expired keys. Returns count rotated."""
        rotated = 0
        now = datetime.now(timezone.utc)
        for key_id, info in list(self._keys.items()):
            if not info.get("active", True):
                continue
            expiry = datetime.fromisoformat(info["expires_at"])
            if now > expiry:
                info["active"] = False
                info["rotated_at"] = now.isoformat()
                rotated += 1
        if rotated:
            self._save()
            audit_log("key.auto_rotate", {"count": rotated}, "security")
        return rotated

    def list_keys(self, active_only: bool = True) -> list:
        """List keys (without raw values)."""
        result = []
        for key_id, info in self._keys.items():
            if active_only and not info.get("active", True):
                continue
            result.append({"key_id": key_id, **info})
        return result

    def health(self) -> dict:
        active = sum(1 for k in self._keys.values() if k.get("active", True))
        expired = sum(1 for k in self._keys.values()
                      if datetime.now(timezone.utc) > datetime.fromisoformat(k["expires_at"]))
        return {
            "total_keys": len(self._keys),
            "active_keys": active,
            "expired_keys": expired,
        }


# ===================================================================
# SINGLETONS
# ===================================================================
rbac = RBACManager()
rate_limiter = RateLimiter()
api_keys = APIKeyManager()

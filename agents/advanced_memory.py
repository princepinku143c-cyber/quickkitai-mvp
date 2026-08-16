#!/usr/bin/env python3
"""
QuickKitAI — Advanced Memory System
======================================
Multi-tier memory architecture inspired by human memory:

  Episodic Memory   — Timeline of events (what happened, when)
  Semantic Memory   — Structured facts & knowledge (things we know)
  Long-term Memory  — Important memories consolidated over time
  Memory Search     — Search across all tiers
  Memory Compressor — Summarize and compress old entries

Usage:
    from agents.advanced_memory import AdvancedMemory
    mem = AdvancedMemory()
    mem.episodic.record("sale_closed", {"deal_id": "abc", "amount": 50000})
    mem.semantic.store_fact("avg_deal_size", 35000)
    results = mem.search("recent sales")
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
import uuid
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("advanced_memory")

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "memory"
EPISODIC_DIR = DATA_DIR / "episodic"
SEMANTIC_DIR = DATA_DIR / "semantic"
LONG_TERM_DIR = DATA_DIR / "long_term"
INDEX_FILE = DATA_DIR / "index" / "search_index.json"


# =============================================================================
# Memory Base
# =============================================================================
class MemoryEntry:
    """A single memory entry with metadata."""

    def __init__(self, memory_type: str, content: dict, importance: float = 0.5):
        self.id = str(uuid.uuid4())[:12]
        self.type = memory_type
        self.content = content
        self.importance = importance  # 0.0 (trivial) to 1.0 (critical)
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.last_accessed = self.created_at
        self.access_count = 0
        self.tags = content.get("tags", [])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "content": self.content,
            "importance": self.importance,
            "created_at": self.created_at,
            "last_accessed": self.last_accessed,
            "access_count": self.access_count,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MemoryEntry":
        entry = cls(data["type"], data["content"], data.get("importance", 0.5))
        entry.id = data["id"]
        entry.created_at = data.get("created_at", entry.created_at)
        entry.last_accessed = data.get("last_accessed", entry.created_at)
        entry.access_count = data.get("access_count", 0)
        entry.tags = data.get("tags", [])
        return entry

    def access(self):
        self.access_count += 1
        self.last_accessed = datetime.now(timezone.utc).isoformat()


# =============================================================================
# 1. Episodic Memory — Timeline of Events
# =============================================================================
class EpisodicMemory:
    """
    Stores events as episodes with temporal context.
    Each episode: {event_type, timestamp, actors, outcome, context}
    """

    def __init__(self, storage_dir: Path = EPISODIC_DIR):
        self.storage_dir = storage_dir
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._cache: list[MemoryEntry] = []
        self._load()

    def _episode_path(self, date_str: str) -> Path:
        return self.storage_dir / f"{date_str}.json"

    def _load(self):
        """Load recent episodes into cache."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        # Load today + yesterday
        for day_offset in [0, -1]:
            date = (datetime.now(timezone.utc) + timedelta(days=day_offset)).strftime("%Y-%m-%d")
            path = self._episode_path(date)
            if path.is_file():
                try:
                    with open(path) as f:
                        data = json.load(f)
                    for entry_data in data:
                        self._cache.append(MemoryEntry.from_dict(entry_data))
                except Exception:
                    pass
        logger.info("[Episodic] Loaded %d episodes into cache", len(self._cache))

    def _persist(self, entry: MemoryEntry):
        """Save a single episode to its date file."""
        date = entry.created_at[:10]  # YYYY-MM-DD
        path = self._episode_path(date)
        existing = []
        if path.is_file():
            try:
                with open(path) as f:
                    existing = json.load(f)
            except Exception:
                existing = []
        existing.append(entry.to_dict())
        # Keep last 1000 per day
        if len(existing) > 1000:
            existing = existing[-1000:]
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w") as f:
            json.dump(existing, f, indent=2)
        os.replace(tmp, path)

    def record(self, event_type: str, data: dict, importance: float = 0.3) -> str:
        """Record an episodic memory."""
        content = {
            "event_type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **data,
        }
        entry = MemoryEntry("episodic", content, importance)
        self._cache.append(entry)
        self._persist(entry)
        # Keep cache manageable
        if len(self._cache) > 500:
            self._cache = self._cache[-500:]
        return entry.id

    def recall_recent(self, event_type: Optional[str] = None, limit: int = 10) -> list[dict]:
        """Recall recent episodes, optionally filtered by type."""
        results = []
        for entry in reversed(self._cache):
            if event_type and entry.content.get("event_type") != event_type:
                continue
            results.append(entry.to_dict())
            entry.access()
            if len(results) >= limit:
                break
        return results

    def recall_since(self, since: str, event_type: Optional[str] = None) -> list[dict]:
        """Recall episodes since an ISO timestamp."""
        results = []
        for entry in reversed(self._cache):
            if entry.created_at < since:
                continue
            if event_type and entry.content.get("event_type") != event_type:
                continue
            results.append(entry.to_dict())
            entry.access()
        return results

    def count_events_today(self) -> dict[str, int]:
        """Count events by type for today."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        counts = defaultdict(int)
        for entry in self._cache:
            if entry.created_at[:10] == today:
                counts[entry.content.get("event_type", "unknown")] += 1
        return dict(counts)

    def get_timeline(self, hours: int = 24) -> list[dict]:
        """Get chronological timeline for last N hours."""
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        events = [e.to_dict() for e in self._cache if e.created_at >= cutoff]
        events.sort(key=lambda x: x["created_at"])
        return events


# =============================================================================
# 2. Semantic Memory — Structured Facts & Knowledge
# =============================================================================
class SemanticMemory:
    """
    Stores facts, knowledge, relationships, and metrics.
    Think of this as the agent's "knowledge base" — facts it has learned.
    """

    def __init__(self, storage_dir: Path = SEMANTIC_DIR):
        self.storage_dir = storage_dir
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._facts: dict[str, MemoryEntry] = {}
        self._load()

    def _facts_path(self) -> Path:
        return self.storage_dir / "facts.json"

    def _load(self):
        path = self._facts_path()
        if path.is_file():
            try:
                with open(path) as f:
                    data = json.load(f)
                for key, entry_data in data.items():
                    self._facts[key] = MemoryEntry.from_dict(entry_data)
            except Exception:
                pass

    def _save(self):
        data = {k: v.to_dict() for k, v in self._facts.items()}
        tmp = self._facts_path().with_suffix(".tmp")
        with open(tmp, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self._facts_path())

    def store_fact(self, key: str, value: Any, category: str = "general",
                   importance: float = 0.5, ttl: Optional[int] = None) -> None:
        """Store a semantic fact."""
        content = {
            "key": key,
            "value": value,
            "category": category,
            "ttl": (datetime.now(timezone.utc) + timedelta(seconds=ttl)).isoformat() if ttl else None,
        }
        entry = MemoryEntry("semantic", content, importance)
        entry.tags = [category]
        self._facts[key] = entry
        self._save()

    def get_fact(self, key: str) -> Optional[Any]:
        """Retrieve a fact by key."""
        entry = self._facts.get(key)
        if not entry:
            return None
        # Check TTL
        ttl = entry.content.get("ttl")
        if ttl and datetime.now(timezone.utc).isoformat() > ttl:
            del self._facts[key]
            self._save()
            return None
        entry.access()
        return entry.content.get("value")

    def get_all_facts(self, category: Optional[str] = None) -> dict[str, Any]:
        """Get all facts, optionally filtered by category."""
        if category:
            return {k: v.content["value"] for k, v in self._facts.items()
                    if v.content.get("category") == category}
        return {k: v.content["value"] for k, v in self._facts.items()}

    def delete_fact(self, key: str) -> bool:
        if key in self._facts:
            del self._facts[key]
            self._save()
            return True
        return False

    def increment(self, key: str, amount: int = 1) -> int:
        """Increment a numeric fact."""
        current = self.get_fact(key) or 0
        new_value = current + amount
        self.store_fact(key, new_value, category="counter")
        return new_value

    def consolidate(self, other_semantic: "SemanticMemory") -> int:
        """Merge facts from another semantic memory (for team sharing)."""
        count = 0
        for key, entry in other_semantic._facts.items():
            if key not in self._facts:
                self._facts[key] = entry
                count += 1
        if count > 0:
            self._save()
        return count


# =============================================================================
# 3. Long-Term Memory — Important Memories Consolidated Over Time
# =============================================================================
class LongTermMemory:
    """
    Important memories that survive across sessions.
    Uses importance scoring and consolidation to decide what to keep.
    """

    def __init__(self, storage_dir: Path = LONG_TERM_DIR):
        self.storage_dir = storage_dir
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._memories: list[MemoryEntry] = []
        self._load()

    def _path(self) -> Path:
        return self.storage_dir / "long_term.json"

    def _load(self):
        path = self._path()
        if path.is_file():
            try:
                with open(path) as f:
                    data = json.load(f)
                self._memories = [MemoryEntry.from_dict(d) for d in data]
            except Exception:
                pass

    def _save(self):
        data = [m.to_dict() for m in self._memories]
        tmp = self._path().with_suffix(".tmp")
        with open(tmp, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self._path())

    def store(self, memory_type: str, content: dict, importance: float = 0.7) -> str:
        """Store a long-term memory (only if important enough)."""
        if importance < 0.4:
            logger.info("[LTM] Skipped low-importance (%.1f) memory", importance)
            return ""

        # Check for duplicate
        for existing in self._memories:
            if (existing.type == memory_type
                and existing.content.get("key") == content.get("key")):
                # Update existing
                existing.content = content
                existing.importance = max(existing.importance, importance)
                existing.access()
                self._save()
                return existing.id

        entry = MemoryEntry(memory_type, content, importance)
        self._memories.append(entry)
        self._save()
        return entry.id

    def remember(self, memory_type: Optional[str] = None, limit: int = 20) -> list[dict]:
        """Retrieve memories, sorted by importance."""
        results = []
        for entry in self._memories:
            if memory_type and entry.type != memory_type:
                continue
            results.append(entry.to_dict())
            entry.access()

        results.sort(key=lambda x: (x["importance"], x["access_count"]), reverse=True)
        self._save()
        return results[:limit]

    def consolidate(self, episodic: EpisodicMemory, threshold: float = 0.7) -> int:
        """
        Consolidate important episodic memories into long-term.
        Scans recent episodes and promotes high-importance ones.
        """
        promoted = 0
        episodes = episodic.recall_recent(limit=50)
        for ep in episodes:
            imp = ep.get("importance", 0.3)
            if imp >= threshold:
                # Check not already stored
                ep_id = ep.get("id", "")
                if not any(m.content.get("episode_id") == ep_id for m in self._memories):
                    self.store("consolidated_episode", {
                        "episode_id": ep_id,
                        "event_type": ep.get("content", {}).get("event_type"),
                        "summary": ep.get("content", {}),
                        "original_importance": imp,
                    }, importance=imp)
                    promoted += 1
        if promoted > 0:
            self._save()
            logger.info("[LTM] Consolidated %d episodic → long-term memories", promoted)
        return promoted


# =============================================================================
# 4. Memory Search — Search Across All Tiers
# =============================================================================
class MemorySearch:
    """Unified search across episodic, semantic, and long-term memory."""

    def __init__(self, episodic: EpisodicMemory, semantic: SemanticMemory, ltm: LongTermMemory):
        self.episodic = episodic
        self.semantic = semantic
        self.ltm = ltm

    def search(self, query: str, limit: int = 10) -> list[dict]:
        """
        Search across all memory tiers using keyword matching.
        Returns ranked results with source tier labels.
        """
        query_lower = query.lower()
        results = []

        # Search episodic
        for entry in reversed(self.episodic._cache):
            content_str = json.dumps(entry.content).lower()
            if query_lower in content_str or query_lower in entry.type.lower():
                entry.access()
                results.append({
                    "tier": "episodic",
                    "id": entry.id,
                    "type": entry.content.get("event_type", entry.type),
                    "summary": str(entry.content)[:200],
                    "importance": entry.importance,
                    "time": entry.created_at,
                })

        # Search semantic
        for key, entry in self.semantic._facts.items():
            if query_lower in key.lower() or query_lower in str(entry.content.get("value", "")).lower():
                entry.access()
                results.append({
                    "tier": "semantic",
                    "id": entry.id,
                    "type": f"fact:{key}",
                    "summary": f"{key} = {entry.content.get('value')}",
                    "importance": entry.importance,
                    "time": entry.created_at,
                })

        # Search LTM
        for entry in self.ltm._memories:
            content_str = json.dumps(entry.content).lower()
            if query_lower in content_str or query_lower in entry.type.lower():
                entry.access()
                results.append({
                    "tier": "long_term",
                    "id": entry.id,
                    "type": entry.type,
                    "summary": str(entry.content)[:200],
                    "importance": entry.importance,
                    "time": entry.created_at,
                })

        # Rank by importance, then recency
        results.sort(key=lambda x: (x["importance"], x["time"]), reverse=True)
        self.semantic._save()
        self.ltm._save()
        return results[:limit]

    def search_by_tag(self, tag: str) -> list[dict]:
        """Search memories by tag."""
        results = []
        for entry in reversed(self.episodic._cache):
            if tag in entry.tags:
                results.append({"tier": "episodic", **entry.to_dict()})
        for entry in self.ltm._memories:
            if tag in entry.tags:
                results.append({"tier": "long_term", **entry.to_dict()})
        return results[:20]

    def recent_activity(self, minutes: int = 60) -> list[dict]:
        """Get all activity across tiers in last N minutes."""
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()
        results = []
        for entry in self.ltm._memories:
            if entry.created_at >= cutoff:
                results.append({"tier": "long_term", **entry.to_dict()})
        for entry in self.episodic._cache:
            if entry.created_at >= cutoff:
                results.append({"tier": "episodic", **entry.to_dict()})
        results.sort(key=lambda x: x["created_at"], reverse=True)
        return results[:30]


# =============================================================================
# 5. Memory Compressor — Summarize and Compress Old Memories
# =============================================================================
class MemoryCompressor:
    """
    Compresses old memories by:
    1. Dropping low-importance entries older than 7 days
    2. Merging duplicate event types into summaries
    3. Keeping only important semantic facts
    """

    def __init__(self, episodic: EpisodicMemory, semantic: SemanticMemory, ltm: LongTermMemory):
        self.episodic = episodic
        self.semantic = semantic
        self.ltm = ltm

    def compress(self, max_age_days: int = 7) -> dict:
        """Run compression cycle. Returns stats."""
        stats = {"episodic_removed": 0, "semantic_removed": 0, "ltm_consolidated": 0}
        cutoff = (datetime.now(timezone.utc) - timedelta(days=max_age_days)).isoformat()

        # Compress episodic: remove low-importance old entries
        pre_count = len(self.episodic._cache)
        self.episodic._cache = [
            e for e in self.episodic._cache
            if e.created_at >= cutoff or e.importance >= 0.5
        ]
        stats["episodic_removed"] = pre_count - len(self.episodic._cache)

        # Consolidate remaining important ones
        promoted = self.ltm.consolidate(self.episodic, threshold=0.6)
        stats["ltm_consolidated"] = promoted

        # Compress semantic: remove expired TTL facts
        pre_count = len(self.semantic._facts)
        now = datetime.now(timezone.utc).isoformat()
        self.semantic._facts = {
            k: v for k, v in self.semantic._facts.items()
            if not v.content.get("ttl") or v.content["ttl"] > now
        }
        stats["semantic_removed"] = pre_count - len(self.semantic._facts)

        self.semantic._save()
        self.ltm._save()

        # Also refresh episodic files
        for entry in self.episodic._cache:
            self.episodic._persist(entry)

        logger.info("[Compressor] Removed %d episodic, %d semantic. Promoted %d to LTM",
                    stats["episodic_removed"], stats["semantic_removed"], stats["ltm_consolidated"])
        return stats

    def stats(self) -> dict:
        """Get compression statistics."""
        return {
            "episodic_cache_size": len(self.episodic._cache),
            "semantic_facts": len(self.semantic._facts),
            "long_term_memories": len(self.ltm._memories),
        }


# =============================================================================
# Advanced Memory (Combined Interface)
# =============================================================================
class AdvancedMemory:
    """Combined interface to all memory tiers."""

    def __init__(self, *, namespace: str = "global", tenant_id: Optional[str] = None,
                 client_id: Optional[str] = None, data_dir: Optional[Path] = None):
        if tenant_id:
            namespace = f"{tenant_id}:{client_id or '_'}"
        namespace = str(namespace or "global").strip()
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", namespace):
            raise ValueError("namespace must contain only letters, numbers, _, ., :, or -")
        self.namespace = namespace
        root = Path(data_dir) if data_dir else DATA_DIR
        if namespace != "global":
            root = root / "namespaces" / namespace
        self.data_dir = root
        self.episodic = EpisodicMemory(root / "episodic")
        self.semantic = SemanticMemory(root / "semantic")
        self.long_term = LongTermMemory(root / "long_term")
        self.search = MemorySearch(self.episodic, self.semantic, self.long_term)
        self.compressor = MemoryCompressor(self.episodic, self.semantic, self.long_term)

    def health(self) -> dict:
        """Check that this namespace is backed by readable durable files."""
        paths = [self.data_dir / "episodic", self.data_dir / "semantic", self.data_dir / "long_term"]
        ok = all(path.is_dir() and os.access(path, os.R_OK | os.W_OK) for path in paths)
        return {"ok": ok, "durable": ok, "backend": "local-json", "namespace": self.namespace,
                "directories": {str(path): path.is_dir() for path in paths}}

    def delete_namespace(self) -> int:
        """Remove only this namespace's files; global memory is protected."""
        if self.namespace == "global":
            raise ValueError("global namespace cannot be deleted")
        removed = 0
        for path in (self.data_dir / "episodic", self.data_dir / "semantic", self.data_dir / "long_term"):
            for file_path in path.glob("*.json"):
                file_path.unlink()
                removed += 1
        return removed

    def retention(self, max_age_days: int = 7) -> dict:
        """Run explicit retention maintenance and return actual removal counts."""
        if max_age_days < 0:
            raise ValueError("max_age_days must be non-negative")
        return self.run_maintenance(max_age_days=max_age_days)

    def record_event(self, event_type: str, data: dict, importance: float = 0.3) -> str:
        """Record an event in episodic memory."""
        return self.episodic.record(event_type, data, importance)

    def learn_fact(self, key: str, value: Any, category: str = "general",
                   importance: float = 0.5) -> None:
        """Store a fact in semantic memory."""
        self.semantic.store_fact(key, value, category, importance)

    def remember_important(self, memory_type: str, content: dict, importance: float = 0.7) -> str:
        """Store in long-term memory (only if important enough)."""
        return self.long_term.store(memory_type, content, importance)

    def recall(self, query: str, limit: int = 10) -> list[dict]:
        """Search across all memory tiers."""
        return self.search.search(query, limit)

    def get_timeline(self, hours: int = 24) -> list[dict]:
        """Get event timeline."""
        return self.episodic.get_timeline(hours)

    def get_knowledge(self, category: Optional[str] = None) -> dict:
        """Get all semantic knowledge."""
        return self.semantic.get_all_facts(category)

    def get_important(self, limit: int = 20) -> list[dict]:
        """Get most important long-term memories."""
        return self.long_term.remember(limit=limit)

    def run_maintenance(self, max_age_days: int = 7) -> dict:
        """Run compression and consolidation maintenance."""
        return self.compressor.compress(max_age_days=max_age_days)

    def summary(self) -> dict:
        """Get full memory system summary."""
        return {
            "episodic": {
                "recent_count": len(self.episodic._cache),
                "events_today": self.episodic.count_events_today(),
            },
            "semantic": {
                "facts_count": len(self.semantic._facts),
                "categories": list(set(
                    f.content.get("category", "general") for f in self.semantic._facts.values()
                )),
            },
            "long_term": {
                "memories_count": len(self.long_term._memories),
                "avg_importance": round(
                    sum(m.importance for m in self.long_term._memories) / max(len(self.long_term._memories), 1), 2
                ),
            },
            "compressor": self.compressor.stats(),
        }


if __name__ == "__main__":
    # Quick self-test
    mem = AdvancedMemory()
    mem.record_event("test", {"message": "Memory system initialized"})
    mem.learn_fact("system_status", "active", "system")
    mem.remember_important("milestone", {"name": "Advanced Memory Built"}, importance=0.9)
    print("Memory system OK:", json.dumps(mem.summary(), indent=2))

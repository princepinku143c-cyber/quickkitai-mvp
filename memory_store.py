#!/usr/bin/env python3
"""QuickKitAI memory stack.

Layers:
- SQLite: canonical durable memory log
- redislite: fast cache / recent memory
- ChromaDB: semantic search over memory text
"""

from __future__ import annotations

import json
import re
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from redislite import Redis
except Exception:  # pragma: no cover - optional runtime dependency
    Redis = None

try:
    import chromadb
except Exception:  # pragma: no cover - optional runtime dependency
    chromadb = None


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class MemoryStore:
    def __init__(self, root: Path, sqlite_path: Path, *, namespace: str = "global",
                 tenant_id: str | None = None, client_id: str | None = None):
        namespace = f"{tenant_id}:{client_id or '_'}" if tenant_id else (namespace or "global")
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", namespace):
            raise ValueError("namespace must contain only letters, numbers, _, ., :, or -")
        self.namespace = namespace
        self.root = Path(root)
        self.sqlite_path = Path(sqlite_path)
        self.root.mkdir(parents=True, exist_ok=True)
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        self.redis = Redis(dbfilename=str(self.root / "memory.rdb")) if Redis else None
        self.chroma = None
        self.collection = None
        if chromadb is not None:
            chroma_dir = self.root / "chroma"
            chroma_dir.mkdir(parents=True, exist_ok=True)
            self.chroma = chromadb.PersistentClient(path=str(chroma_dir))
            self.collection = self.chroma.get_or_create_collection("quickkitai_memory")
        self._init_sqlite()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.sqlite_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_sqlite(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_items (
                    memory_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    namespace TEXT NOT NULL DEFAULT 'global',
                    category TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tags_json TEXT NOT NULL DEFAULT '[]',
                    source TEXT NOT NULL DEFAULT 'manual',
                    importance TEXT NOT NULL DEFAULT 'normal',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    expires_at REAL
                )
                """
            )
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(memory_items)")}
            if "namespace" not in columns:
                conn.execute("ALTER TABLE memory_items ADD COLUMN namespace TEXT NOT NULL DEFAULT 'global'")
            if "expires_at" not in columns:
                conn.execute("ALTER TABLE memory_items ADD COLUMN expires_at REAL")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_memory_namespace ON memory_items(namespace)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_memory_category ON memory_items(namespace, category)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_memory_created ON memory_items(created_at DESC)")
            conn.commit()

    def add(
        self,
        category: str,
        content: str,
        tags: list[str] | None = None,
        source: str = "manual",
        importance: str = "normal",
        ttl_seconds: int | None = None,
    ) -> dict[str, Any]:
        category = (category or "general").strip() or "general"
        content = (content or "").strip()
        if not content:
            raise ValueError("content is required")
        tags = [t.strip() for t in (tags or []) if t and t.strip()]
        ts = now_utc()
        expires_at = time.time() + ttl_seconds if ttl_seconds is not None else None
        if ttl_seconds is not None and ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO memory_items (namespace, category, content, tags_json, source, importance, created_at, updated_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (self.namespace, category, content, json.dumps(tags, ensure_ascii=False), source, importance, ts, ts, expires_at),
            )
            memory_id = int(cur.lastrowid)
            conn.commit()
        payload = {
            "memory_id": memory_id,
            "namespace": self.namespace,
            "category": category,
            "content": content,
            "tags": tags,
            "source": source,
            "importance": importance,
            "created_at": ts,
            "updated_at": ts,
            "expires_at": expires_at,
        }
        self._cache(payload)
        self._index_semantic(payload)
        return payload

    def _cache(self, payload: dict[str, Any]) -> None:
        if not self.redis:
            return
        key = f"memory:{self.namespace}:{payload['memory_id']}"
        self.redis.set(key, json.dumps(payload, ensure_ascii=False))
        self.redis.lpush("memory:recent", json.dumps(payload, ensure_ascii=False))
        self.redis.ltrim("memory:recent", 0, 99)

    def _index_semantic(self, payload: dict[str, Any]) -> None:
        if not self.collection:
            return
        try:
            self.collection.add(
                ids=[str(payload["memory_id"])],
                documents=[payload["content"]],
                metadatas=[{
                    "namespace": self.namespace,
                    "category": payload["category"],
                    "source": payload["source"],
                    "importance": payload["importance"],
                    "tags": ",".join(payload["tags"]),
                    "created_at": payload["created_at"],
                }],
            )
        except Exception:
            # Indexing failures should not break the main app.
            return

    def list(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM memory_items WHERE namespace = ? AND (expires_at IS NULL OR expires_at > ?) ORDER BY memory_id DESC LIMIT ?",
                (self.namespace, time.time(), limit),
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def recent_cached(self, limit: int = 20) -> list[dict[str, Any]]:
        if not self.redis:
            return []
        items = self.redis.lrange("memory:recent", 0, max(0, limit - 1))
        out = []
        for raw in items:
            try:
                payload = json.loads(raw)
                if payload.get("namespace") != self.namespace or (payload.get("expires_at") and payload["expires_at"] <= time.time()):
                    continue
                out.append(payload)
            except Exception:
                continue
        return out

    def search(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        query = (query or "").strip()
        if not query:
            return self.list(limit)
        results: list[dict[str, Any]] = []
        seen: set[int] = set()

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM memory_items
                WHERE namespace = ? AND (expires_at IS NULL OR expires_at > ?)
                  AND (content LIKE ? OR category LIKE ? OR tags_json LIKE ?)
                ORDER BY memory_id DESC
                LIMIT ?
                """,
                (self.namespace, time.time(), f"%{query}%", f"%{query}%", f"%{query}%", limit),
            ).fetchall()
            for row in rows:
                payload = self._row_to_dict(row)
                results.append(payload)
                seen.add(payload["memory_id"])

        if self.collection and self.namespace == "global":
            try:
                chroma = self.collection.query(query_texts=[query], n_results=limit)
                ids = chroma.get("ids") or [[]]
                if ids:
                    for raw_id in ids[0]:
                        try:
                            memory_id = int(raw_id)
                        except Exception:
                            continue
                        if memory_id in seen:
                            continue
                        row = self._fetch_one(memory_id)
                        if row:
                            results.append(row)
                            seen.add(memory_id)
            except Exception:
                pass
        return results[:limit]

    def _fetch_one(self, memory_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM memory_items WHERE memory_id = ? AND namespace = ?", (memory_id, self.namespace)).fetchone()
        return self._row_to_dict(row) if row else None

    def purge_expired(self) -> int:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM memory_items WHERE namespace = ? AND expires_at IS NOT NULL AND expires_at <= ?", (self.namespace, time.time()))
            return cur.rowcount

    def delete(self, memory_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM memory_items WHERE memory_id = ? AND namespace = ?", (memory_id, self.namespace))
            return cur.rowcount == 1

    def health(self) -> dict[str, Any]:
        try:
            with self._connect() as conn:
                conn.execute("SELECT 1 FROM memory_items LIMIT 1").fetchone()
            return {"ok": True, "durable": True, "backend": "sqlite", "namespace": self.namespace}
        except Exception as exc:
            return {"ok": False, "durable": False, "backend": "sqlite", "namespace": self.namespace, "error": str(exc)}

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        tags_raw = data.pop("tags_json", "[]")
        try:
            data["tags"] = json.loads(tags_raw or "[]")
        except Exception:
            data["tags"] = []
        return data

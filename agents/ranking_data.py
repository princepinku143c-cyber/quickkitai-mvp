#!/usr/bin/env python3
"""
QuickKitAI — Ranking Data Models & Storage
============================================
Stores ranking history per keyword per source (google, chatgpt, gemini, bing).
Provides save_check(), get_history(), get_latest() methods.

File-based storage: /opt/data/quickkitai_mvp/data/rankings.json
"""

from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("ranking_data")

# Default storage path
DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_RANKINGS_FILE = DEFAULT_DATA_DIR / "rankings.json"

# Target keywords
TARGET_KEYWORDS = [
    "AI agents for business",
    "sales automation AI",
    "AI lead generation",
    "business AI automation",
    "custom AI agents",
    "AI CRM integration",
    "multi-agent AI system",
    "AI sales pipeline",
    "AI employee",
    "best AI platform for business",
]

# Sources we track
SOURCES = ["google", "chatgpt", "gemini", "bing", "perplexity", "claude"]


class RankingStore:
    """Thread-safe JSON file-backed ranking history store."""

    def __init__(self, file_path: Optional[Path] = None):
        self._file_path = file_path or DEFAULT_RANKINGS_FILE
        self._lock = threading.Lock()
        self._data: dict[str, Any] = {"rankings": {}, "metadata": {}}
        self._load()

    def _ensure_dir(self):
        self._file_path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self):
        """Load ranking data from disk."""
        self._ensure_dir()
        if self._file_path.exists():
            try:
                with open(self._file_path) as f:
                    self._data = json.load(f)
                logger.info("Loaded rankings from %s", self._file_path)
            except Exception as e:
                logger.warning("Failed to load rankings: %s, starting fresh", e)
                self._data = {"rankings": {}, "metadata": {}}
        else:
            self._data = {"rankings": {}, "metadata": {}}
            logger.info("No rankings file yet at %s, starting fresh", self._file_path)

    def _save(self):
        """Persist ranking data to disk."""
        self._ensure_dir()
        tmp = self._file_path.with_suffix(".tmp")
        try:
            with open(tmp, "w") as f:
                json.dump(self._data, f, indent=2, default=str)
            os.replace(tmp, self._file_path)
        except Exception as e:
            logger.error("Failed to save rankings: %s", e)

    def save_check(
        self,
        keyword: str,
        source: str,
        rank: Optional[int],
        url: str = "",
        snippet: str = "",
        metadata: Optional[dict] = None,
    ) -> dict:
        """
        Save a ranking check result.

        Args:
            keyword: The search keyword.
            source: The source (google, chatgpt, gemini, bing, etc.).
            rank: Position (1-based, None if not found).
            url: The URL found.
            snippet: Snippet of text found.
            metadata: Additional data.

        Returns:
            The saved check record.
        """
        record = {
            "keyword": keyword,
            "source": source,
            "rank": rank,
            "url": url,
            "snippet": snippet[:200] if snippet else "",
            "found": rank is not None,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "metadata": metadata or {},
        }

        with self._lock:
            key = f"{source}:{keyword}"
            if key not in self._data["rankings"]:
                self._data["rankings"][key] = []
            self._data["rankings"][key].append(record)
            # Keep max 100 entries per keyword/source
            if len(self._data["rankings"][key]) > 100:
                self._data["rankings"][key] = self._data["rankings"][key][-100:]

            # Update metadata
            self._data["metadata"]["last_check"] = datetime.now(timezone.utc).isoformat()
            self._data["metadata"]["total_checks"] = self._data["metadata"].get("total_checks", 0) + 1

            self._save()

        logger.info(
            "Saved ranking: keyword='%s' source=%s rank=%s found=%s",
            keyword, source, rank, rank is not None,
        )
        return record

    def get_history(self, keyword: str, source: str, limit: int = 50) -> list[dict]:
        """Get ranking history for a keyword/source pair."""
        key = f"{source}:{keyword}"
        with self._lock:
            history = list(self._data["rankings"].get(key, []))
        return history[-limit:]

    def get_latest(self, keyword: str, source: str) -> Optional[dict]:
        """Get the most recent ranking check for a keyword/source."""
        history = self.get_history(keyword, source, limit=1)
        return history[0] if history else None

    def get_all_latest(self) -> dict[str, dict[str, Optional[dict]]]:
        """Get the latest check for every keyword/source combination."""
        result: dict[str, dict[str, Optional[dict]]] = {}
        with self._lock:
            for key, records in self._data["rankings"].items():
                if records:
                    source, keyword = key.split(":", 1)
                    if keyword not in result:
                        result[keyword] = {}
                    result[keyword][source] = records[-1]
        return result

    def get_summary(self) -> dict:
        """Get a summary of all current rankings."""
        latest = self.get_all_latest()
        summary = {}
        for keyword, sources in latest.items():
            summary[keyword] = {}
            for source, record in sources.items():
                if record:
                    summary[keyword][source] = {
                        "rank": record.get("rank"),
                        "found": record.get("found", False),
                        "url": record.get("url", ""),
                        "checked_at": record.get("checked_at", ""),
                    }
        return summary

    def get_keywords_with_rankings(self) -> list[str]:
        """Get all keywords that have been checked."""
        with self._lock:
            keywords = set()
            for key in self._data["rankings"]:
                _, keyword = key.split(":", 1)
                keywords.add(keyword)
            return sorted(keywords)

    def get_trends(self, keyword: str, source: str, days: int = 30) -> dict:
        """Get ranking trends for a keyword/source pair."""
        history = self.get_history(keyword, source)
        if not history:
            return {"keyword": keyword, "source": source, "trend": "no_data", "checks": 0}

        # Calculate trend
        ranks = [h.get("rank") for h in history if h.get("rank") is not None]

        if len(ranks) < 2:
            return {
                "keyword": keyword,
                "source": source,
                "current_rank": ranks[-1] if ranks else None,
                "trend": "stable",
                "checks": len(history),
            }

        trend_direction = "stable"
        if ranks[-1] is not None and ranks[0] is not None:
            if ranks[-1] < ranks[0]:
                trend_direction = "improving"
            elif ranks[-1] > ranks[0]:
                trend_direction = "declining"

        return {
            "keyword": keyword,
            "source": source,
            "first_rank": ranks[0],
            "current_rank": ranks[-1],
            "best_rank": min(ranks) if ranks else None,
            "worst_rank": max(ranks) if ranks else None,
            "trend": trend_direction,
            "checks": len(history),
        }


# Singleton instance
_store = None


def get_store(file_path: Optional[Path] = None) -> RankingStore:
    """Get or create the singleton RankingStore."""
    global _store
    if _store is None:
        _store = RankingStore(file_path)
    return _store


# Legacy function aliases for simple usage
def save_check(keyword: str, source: str, rank: Optional[int], **kwargs) -> dict:
    return get_store().save_check(keyword, source, rank, **kwargs)


def get_history(keyword: str, source: str, limit: int = 50) -> list[dict]:
    return get_store().get_history(keyword, source, limit)


def get_latest(keyword: str, source: str) -> Optional[dict]:
    return get_store().get_latest(keyword, source)

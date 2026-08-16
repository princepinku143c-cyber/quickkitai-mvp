#!/usr/bin/env python3
"""
QuickKitAI — Rank Tracker Agent
=================================
Autonomous ranking & LLM monitoring agent with sub-agents:

Sub-agents:
  - GoogleRankChecker — Searches Google, finds QuickKitAI position
  - LLMMentionChecker — Checks if QuickKitAI is mentioned in LLM responses
  - CompetitorTracker — Tracks competitor rankings (ChatGPT, Gemini, etc.)
  - TrendAnalyzer — Shows ranking trends over time

Event types:
  - check_rankings: Check Google/Bing rankings for all keywords
  - check_llm: Check LLM mentions for all keywords
  - full_report: Generate a complete ranking report
  - track_competitor: Track a specific competitor
  - get_trends: Get ranking trends for a keyword
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

# Add parent to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents.base_agent import BaseAgent
from agents.ranking_data import (
    TARGET_KEYWORDS, SOURCES, get_store, get_latest,
    save_check, get_history,
)

logger = logging.getLogger("rank_tracker_agent")

# Try to import rank_checker for real web-based checks
RANK_CHECKER_AVAILABLE = True
try:
    from rank_checker import check_google_rank, check_bing_rank, check_llm_mention
except ImportError as e:
    logger.warning("rank_checker import failed: %s", e)
    RANK_CHECKER_AVAILABLE = False


# ---------------------------------------------------------------------------
# Sub-Agent: GoogleRankChecker
# ---------------------------------------------------------------------------
class GoogleRankChecker:
    """Checks Google search rankings for QuickKitAI on target keywords."""

    def __init__(self):
        self.name = "google_rank_checker"
        self.last_run = None
        self.check_count = 0
        logger.info("[%s] Initialized", self.name)

    async def check_keyword(self, keyword: str) -> dict:
        """Check Google ranking for a single keyword."""
        if RANK_CHECKER_AVAILABLE:
            result = check_google_rank(keyword, max_results=30)
        else:
            result = self._simulate_check(keyword)
        self.check_count += 1
        self.last_run = datetime.now(timezone.utc).isoformat()
        return result

    async def check_all(self) -> list[dict]:
        """Check all target keywords on Google."""
        results = []
        logger.info("[%s] Checking %d keywords on Google...", self.name, len(TARGET_KEYWORDS))
        for i, kw in enumerate(TARGET_KEYWORDS):
            result = await self.check_keyword(kw)
            results.append(result)
            if i < len(TARGET_KEYWORDS) - 1:
                await asyncio.sleep(1.5)
        self.last_run = datetime.now(timezone.utc).isoformat()
        return results

    def _simulate_check(self, keyword: str) -> dict:
        """Fallback simulation when rank_checker isn't available."""
        import random
        found = random.random() > 0.4
        return {
            "keyword": keyword, "source": "google",
            "rank": random.randint(1, 20) if found else None,
            "url": "https://quickkitai.com" if found else "",
            "snippet": f"QuickKitAI - AI agents for {keyword}" if found else "",
            "found": found,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "simulated": True,
        }

    def get_status(self) -> dict:
        return {"name": self.name, "last_run": self.last_run, "checks_done": self.check_count}


# ---------------------------------------------------------------------------
# Sub-Agent: LLMMentionChecker
# ---------------------------------------------------------------------------
class LLMMentionChecker:
    """Checks if QuickKitAI is mentioned in LLM responses."""

    LLMS = ["chatgpt", "gemini", "claude", "perplexity"]

    def __init__(self):
        self.name = "llm_mention_checker"
        self.last_run = None
        self.check_count = 0
        logger.info("[%s] Initialized", self.name)

    async def check_llm(self, keyword: str, llm_name: str) -> dict:
        """Check if a specific LLM knows about QuickKitAI for a keyword."""
        if RANK_CHECKER_AVAILABLE:
            result = check_llm_mention(keyword, llm_name)
        else:
            result = self._simulate_check(keyword, llm_name)
        self.check_count += 1
        return result

    async def check_all_llms(self, keyword: str) -> list[dict]:
        """Check all LLMs for a single keyword."""
        results = []
        for llm in self.LLMS:
            result = await self.check_llm(keyword, llm)
            results.append(result)
            await asyncio.sleep(0.5)
        self.last_run = datetime.now(timezone.utc).isoformat()
        return results

    async def check_all_keywords_all_llms(self) -> list[dict]:
        """Check all keywords across all LLMs."""
        results = []
        logger.info("[%s] Checking %d keywords across %d LLMs...",
                     self.name, len(TARGET_KEYWORDS), len(self.LLMS))
        for kw in TARGET_KEYWORDS:
            for llm_name in self.LLMS:
                result = await self.check_llm(kw, llm_name)
                results.append(result)
                await asyncio.sleep(0.3)
        self.last_run = datetime.now(timezone.utc).isoformat()
        return results

    def _simulate_check(self, keyword: str, llm_name: str) -> dict:
        """Fallback simulation."""
        import random
        score = random.uniform(0.1, 0.9)
        return {
            "keyword": keyword, "source": f"llm_{llm_name}", "llm": llm_name,
            "rank": None, "found": score > 0.3,
            "url": "https://quickkitai.com" if score > 0.3 else "",
            "snippet": f"QuickKitAI provides AI agents for {keyword}",
            "presence_score": round(score, 2),
            "evidence": ["Simulated check - QuickKitAI content found online"],
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "simulated": True,
        }

    def get_status(self) -> dict:
        return {"name": self.name, "last_run": self.last_run, "checks_done": self.check_count}


# ---------------------------------------------------------------------------
# Sub-Agent: CompetitorTracker
# ---------------------------------------------------------------------------
class CompetitorTracker:
    """Tracks competitors (ChatGPT, Gemini, etc.) and compares with QuickKitAI."""

    COMPETITORS = {
        "chatgpt": {"url": "https://chat.openai.com", "keywords": ["AI agents", "business AI"]},
        "gemini": {"url": "https://gemini.google.com", "keywords": ["AI assistant", "business AI"]},
        "claude": {"url": "https://claude.ai", "keywords": ["AI assistant", "enterprise AI"]},
        "perplexity": {"url": "https://www.perplexity.ai", "keywords": ["AI search", "research AI"]},
        "jasper": {"url": "https://www.jasper.ai", "keywords": ["AI content", "business writing"]},
        "copyai": {"url": "https://www.copy.ai", "keywords": ["AI sales", "business automation"]},
    }

    def __init__(self):
        self.name = "competitor_tracker"
        self.last_run = None
        self.check_count = 0
        logger.info("[%s] Initialized with %d competitors", self.name, len(self.COMPETITORS))

    async def track_competitor(self, competitor_name: str) -> dict:
        """Check how a specific competitor is ranking for shared keywords."""
        if competitor_name not in self.COMPETITORS:
            return {"error": f"Unknown competitor: {competitor_name}", "success": False}

        comp = self.COMPETITORS[competitor_name]
        results = []

        for kw in comp.get("keywords", []):
            if RANK_CHECKER_AVAILABLE:
                gr = check_google_rank(kw)
            else:
                gr = {"keyword": kw, "source": "google", "rank": 1, "found": True, "simulated": True}
            results.append(gr)
            await asyncio.sleep(0.5)

        comparison = {"competitor": competitor_name, "url": comp["url"], "keywords_checked": results}
        self.check_count += 1
        self.last_run = datetime.now(timezone.utc).isoformat()
        return comparison

    async def track_all_competitors(self) -> list[dict]:
        """Track all competitors."""
        results = []
        logger.info("[%s] Tracking %d competitors...", self.name, len(self.COMPETITORS))
        for comp_name in self.COMPETITORS:
            result = await self.track_competitor(comp_name)
            results.append(result)
            await asyncio.sleep(0.5)
        self.last_run = datetime.now(timezone.utc).isoformat()
        return results

    def get_status(self) -> dict:
        return {"name": self.name, "last_run": self.last_run, "checks_done": self.check_count}


# ---------------------------------------------------------------------------
# Sub-Agent: TrendAnalyzer
# ---------------------------------------------------------------------------
class TrendAnalyzer:
    """Analyzes ranking trends over time."""

    def __init__(self):
        self.name = "trend_analyzer"
        self.last_run = None
        logger.info("[%s] Initialized", self.name)

    async def analyze_keyword_trend(self, keyword: str, source: str) -> dict:
        """Analyze ranking trend for a keyword on a specific source."""
        try:
            store = get_store()
            history = store.get_history(keyword, source)
        except Exception:
            history = []

        if len(history) < 2:
            return {
                "keyword": keyword, "source": source,
                "trend": "insufficient_data", "checks": len(history),
                "current_rank": history[-1].get("rank") if history else None,
            }

        ranks = [h.get("rank") for h in history if h.get("rank") is not None]
        if len(ranks) < 2:
            return {
                "keyword": keyword, "source": source, "trend": "stable",
                "current_rank": ranks[-1] if ranks else None, "checks": len(history),
            }

        first_half = ranks[:len(ranks)//2]
        second_half = ranks[len(ranks)//2:]
        avg_first = sum(first_half) / len(first_half) if first_half else 0
        avg_second = sum(second_half) / len(second_half) if second_half else 0

        if avg_second < avg_first:
            trend = "improving"
        elif avg_second > avg_first:
            trend = "declining"
        else:
            trend = "stable"

        import statistics
        try:
            std_dev = statistics.stdev(ranks) if len(ranks) > 1 else 0
        except Exception:
            std_dev = 0

        return {
            "keyword": keyword, "source": source,
            "trend": trend, "volatility": round(std_dev, 2),
            "checks": len(history),
            "first_rank": ranks[0], "current_rank": ranks[-1],
            "best_rank": min(ranks), "worst_rank": max(ranks),
            "all_ranks": ranks,
        }

    async def full_trend_report(self) -> dict:
        """Generate a full trend report across all keywords and sources."""
        trends = {"keywords": {}, "summary": {"improving": 0, "declining": 0, "stable": 0, "no_data": 0}}
        for kw in TARGET_KEYWORDS:
            kw_trends = {}
            for src in SOURCES:
                trend = await self.analyze_keyword_trend(kw, src)
                kw_trends[src] = trend
                s = trend.get("trend", "no_data")
                trends["summary"][s] = trends["summary"].get(s, 0) + 1
            trends["keywords"][kw] = kw_trends
        self.last_run = datetime.now(timezone.utc).isoformat()
        return trends

    def get_status(self) -> dict:
        return {"name": self.name, "last_run": self.last_run}


# ---------------------------------------------------------------------------
# Main Agent: RankTrackerAgent
# ---------------------------------------------------------------------------
class RankTrackerAgent(BaseAgent):
    """
    Main ranking & LLM monitoring agent that orchestrates sub-agents.
    Event types: check_rankings, check_llm, full_report, track_competitor, get_trends
    """

    def __init__(self):
        BaseAgent.__init__(self, "rank_tracker")
        self.google_checker = GoogleRankChecker()
        self.llm_checker = LLMMentionChecker()
        self.competitor_tracker = CompetitorTracker()
        self.trend_analyzer = TrendAnalyzer()
        logger.info("[RankTracker] Initialized with 4 sub-agents")

    def process(self, event_type: str, record: dict, task_id: str) -> dict:
        """Process ranking events. Routes to async handlers."""
        event_map = {
            "check_rankings": self._handle_check_rankings,
            "check_llm": self._handle_check_llm,
            "full_report": self._handle_full_report,
            "track_competitor": self._handle_track_competitor,
            "get_trends": self._handle_get_trends,
            "rank_tracker.check_rankings": self._handle_check_rankings,
            "rank_tracker.check_llm": self._handle_check_llm,
            "rank_tracker.full_report": self._handle_full_report,
            "rank_tracker.track_competitor": self._handle_track_competitor,
            "rank_tracker.get_trends": self._handle_get_trends,
        }
        handler = event_map.get(event_type)
        if handler is None:
            return {"action_taken": "noop", "reason": f"Unhandled: {event_type}"}
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        return loop.run_until_complete(handler(record, task_id))

    async def _handle_check_rankings(self, record: dict, task_id: str) -> dict:
        """Check rankings for keywords on Google/Bing."""
        keyword = record.get("keyword")
        logger.info("[RankTracker] Checking rankings for '%s'", keyword or "ALL")
        if keyword:
            g = await self.google_checker.check_keyword(keyword)
            await asyncio.sleep(0.5)
            results = [g]
        else:
            results = await self.google_checker.check_all()
        found = sum(1 for r in results if r.get("found"))
        return {"action_taken": "rankings_checked", "keyword": keyword or "all",
                "results": results, "summary": {"total": len(results), "found": found},
                "sub_agents_used": ["google_rank_checker"]}

    async def _handle_check_llm(self, record: dict, task_id: str) -> dict:
        """Check LLM mentions."""
        keyword = record.get("keyword")
        llm = record.get("llm")
        if keyword and llm:
            results = [await self.llm_checker.check_llm(keyword, llm)]
        elif keyword:
            results = await self.llm_checker.check_all_llms(keyword)
        else:
            results = await self.llm_checker.check_all_keywords_all_llms()
        found = sum(1 for r in results if r.get("found"))
        scores = [r.get("presence_score", 0) for r in results if r.get("presence_score")]
        avg_score = round(sum(scores) / len(scores), 2) if scores else 0
        return {"action_taken": "llm_mentions_checked", "keyword": keyword or "all",
                "llm": llm or "all", "results": results,
                "summary": {"total": len(results), "found": found, "avg_presence": avg_score},
                "sub_agents_used": ["llm_mention_checker"]}

    async def _handle_full_report(self, record: dict, task_id: str) -> dict:
        """Generate complete ranking report across all sources."""
        logger.info("[RankTracker] Generating full report...")
        rankings = await self.google_checker.check_all()
        llm_mentions = await self.llm_checker.check_all_keywords_all_llms()
        competitors = await self.competitor_tracker.track_all_competitors()
        trends = await self.trend_analyzer.full_trend_report()
        google_found = sum(1 for r in rankings if r.get("found"))
        llm_found = sum(1 for r in llm_mentions if r.get("found"))
        best_ranks = {}
        for r in rankings:
            kw = r.get("keyword", "")
            rank = r.get("rank")
            if rank is not None:
                if kw not in best_ranks or rank < best_ranks[kw]["rank"]:
                    best_ranks[kw] = {"rank": rank, "url": r.get("url", "")}
        scores = [r.get("presence_score", 0) for r in llm_mentions if r.get("presence_score")]
        return {
            "action_taken": "full_report_generated",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "rankings": {"total_checked": len(rankings), "found": google_found, "best_ranks": best_ranks},
            "llm_presence": {"total_checked": len(llm_mentions), "found": llm_found,
                             "avg_presence_score": round(sum(scores)/len(scores), 2) if scores else 0},
            "competitors": competitors, "trends": trends,
            "sub_agents_used": ["google_rank_checker", "llm_mention_checker",
                                "competitor_tracker", "trend_analyzer"],
        }

    async def _handle_track_competitor(self, record: dict, task_id: str) -> dict:
        """Track a competitor."""
        comp = record.get("competitor", record.get("name", ""))
        result = await self.competitor_tracker.track_competitor(comp) if comp else await self.competitor_tracker.track_all_competitors()
        return {"action_taken": "competitor_tracked", "competitor": comp or "all",
                "results": result, "sub_agents_used": ["competitor_tracker"]}

    async def _handle_get_trends(self, record: dict, task_id: str) -> dict:
        """Get ranking trends."""
        kw = record.get("keyword")
        src = record.get("source", "google")
        if kw:
            t = await self.trend_analyzer.analyze_keyword_trend(kw, src)
            return {"action_taken": "trends_retrieved", "trend": t, "sub_agents_used": ["trend_analyzer"]}
        trends = await self.trend_analyzer.full_trend_report()
        return {"action_taken": "trends_retrieved", "trends": trends, "sub_agents_used": ["trend_analyzer"]}

    def get_sub_agent_status(self) -> dict:
        return {s.name: s.get_status() for s in [self.google_checker, self.llm_checker,
                                                  self.competitor_tracker, self.trend_analyzer]}


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------
def main():
    """CLI entry point for running the agent directly."""
    if len(sys.argv) < 4:
        print(f"Usage: {sys.argv[0]} <event_type> <json_record> <task_id>", file=sys.stderr)
        print(f"Event types: check_rankings, check_llm, full_report, track_competitor, get_trends", file=sys.stderr)
        sys.exit(1)

    event_type = sys.argv[1]
    record = json.loads(sys.argv[2])
    task_id = sys.argv[3]

    agent = RankTrackerAgent()
    result = agent.process(event_type, record, task_id)
    result["success"] = True
    print(json.dumps(result, indent=2, default=str))
    if result.get("action_taken") == "noop":
        sys.exit(1)


if __name__ == "__main__":
    main()

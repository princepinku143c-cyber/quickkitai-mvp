#!/usr/bin/env python3
"""
QuickKitAI — Learning System (Level 10)
=========================================
Continuous learning and improvement for agents:
  1. Outcome Tracker — record action → result → reward
  2. Pattern Detector — find what strategies work best
  3. Feedback Loop — adjust agent behavior based on outcomes
  4. Strategy Optimizer — recommend better approaches
  5. Skill Memory — build a knowledge base of successful patterns
"""

import json
import logging
import os
import time
import math
from collections import defaultdict, Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, Any

logger = logging.getLogger("learning")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LEARNING_DIR = DATA_DIR / "learning"
LEARNING_DIR.mkdir(parents=True, exist_ok=True)

OUTCOMES_FILE = LEARNING_DIR / "outcomes.json"
PATTERNS_FILE = LEARNING_DIR / "patterns.json"
STRATEGIES_FILE = LEARNING_DIR / "strategies.json"
MODEL_FILE = LEARNING_DIR / "agent_model.json"


# ===================================================================
# 1. OUTCOME TRACKER
# ===================================================================
class OutcomeTracker:
    """
    Tracks agent actions and their outcomes.

    Each outcome has:
      - agent: which agent performed the action
      - action_type: what kind of action
      - context: details about the situation
      - result: success/failure + metrics
      - reward: a score (-100 to 100) indicating how good the outcome was
      - timestamp: when it happened
    """

    def __init__(self, path: Path = OUTCOMES_FILE, max_entries: int = 5000):
        self.path = path
        self.max_entries = max_entries
        self._outcomes: list = []
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                with open(self.path) as f:
                    self._outcomes = json.load(f)
            except Exception:
                self._outcomes = []

    def _save(self):
        # Trim to max entries
        if len(self._outcomes) > self.max_entries:
            self._outcomes = self._outcomes[-self.max_entries:]
        with open(self.path, "w") as f:
            json.dump(self._outcomes, f, indent=2, default=str)

    def record(self, agent: str, action_type: str, context: dict,
               result: dict, reward: float):
        """Record an action outcome with reward score."""
        entry = {
            "id": f"out-{int(time.time() * 1000)}-{hash(str(context)) % 10000}",
            "agent": agent,
            "action_type": action_type,
            "context": context,
            "result": result,
            "reward": max(-100, min(100, reward)),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._outcomes.append(entry)
        self._save()

    def get_recent(self, agent: str = None, limit: int = 50) -> list:
        """Get recent outcomes, optionally filtered by agent."""
        results = self._outcomes
        if agent:
            results = [o for o in results if o["agent"] == agent]
        results = list(results)
        results.reverse()
        return results[:limit]

    def get_agent_stats(self, agent: str) -> dict:
        """Get outcome statistics for an agent."""
        agent_outcomes = [o for o in self._outcomes if o["agent"] == agent]
        if not agent_outcomes:
            return {"total": 0, "avg_reward": 0, "success_rate": 0}

        total = len(agent_outcomes)
        rewards = [o["reward"] for o in agent_outcomes]
        successes = [o for o in agent_outcomes
                     if o["result"].get("success", False)]
        return {
            "total": total,
            "avg_reward": round(sum(rewards) / len(rewards), 2),
            "success_rate": round(len(successes) / total * 100, 1),
            "max_reward": max(rewards),
            "min_reward": min(rewards),
        }

    def get_action_stats(self, action_type: str) -> dict:
        """Get statistics for a specific action type across all agents."""
        actions = [o for o in self._outcomes if o["action_type"] == action_type]
        if not actions:
            return {"total": 0, "avg_reward": 0}

        rewards = [a["reward"] for a in actions]
        return {
            "total": len(actions),
            "avg_reward": round(sum(rewards) / len(rewards), 2),
        }

    def count(self) -> int:
        return len(self._outcomes)

    def health(self) -> dict:
        return {
            "total_outcomes": len(self._outcomes),
            "agents": len(set(o["agent"] for o in self._outcomes)),
            "action_types": len(set(o["action_type"] for o in self._outcomes)),
        }


# ===================================================================
# 2. PATTERN DETECTOR
# ===================================================================
class PatternDetector:
    """
    Analyzes outcomes to find patterns.

    What it learns:
      - Which action types perform best per agent
      - Which context factors correlate with success/failure
      - Time-of-day effectiveness patterns
      - Best strategies for different lead/deal types
    """

    def __init__(self, tracker: OutcomeTracker, path: Path = PATTERNS_FILE):
        self.tracker = tracker
        self.path = path
        self._patterns: dict = {}
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                with open(self.path) as f:
                    self._patterns = json.load(f)
            except Exception:
                self._patterns = {}

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w") as f:
            json.dump(self._patterns, f, indent=2, default=str)

    def analyze(self) -> dict:
        """Run full pattern analysis on all outcomes."""
        outcomes = self.tracker._outcomes
        if not outcomes:
            return {"patterns": [], "message": "No outcomes to analyze"}

        patterns = []

        # 1. Best action types per agent
        by_agent_action = defaultdict(list)
        for o in outcomes:
            key = (o["agent"], o["action_type"])
            by_agent_action[key].append(o["reward"])

        for (agent, action), rewards in by_agent_action.items():
            avg = sum(rewards) / len(rewards)
            patterns.append({
                "type": "agent_action_performance",
                "agent": agent,
                "action": action,
                "samples": len(rewards),
                "avg_reward": round(avg, 2),
                "verdict": "recommended" if avg > 30 else (
                    "neutral" if avg > -20 else "avoid"),
            })

        # 2. Time-based patterns
        hour_rewards = defaultdict(list)
        for o in outcomes:
            try:
                ts = datetime.fromisoformat(o["timestamp"])
                hour_rewards[ts.hour].append(o["reward"])
            except Exception:
                pass

        if hour_rewards:
            best_hour = max(hour_rewards, key=lambda h: sum(hour_rewards[h]) / len(hour_rewards[h]))
            worst_hour = min(hour_rewards, key=lambda h: sum(hour_rewards[h]) / len(hour_rewards[h]))
            patterns.append({
                "type": "time_performance",
                "best_hour": best_hour,
                "worst_hour": worst_hour,
                "best_avg": round(sum(hour_rewards[best_hour]) / len(hour_rewards[best_hour]), 2),
                "worst_avg": round(sum(hour_rewards[worst_hour]) / len(hour_rewards[worst_hour]), 2),
            })

        # 3. Success by context dimension
        context_keys = set()
        for o in outcomes:
            context_keys.update(o.get("context", {}).keys())

        for key in sorted(context_keys)[:5]:  # Limit to 5 keys
            val_rewards = defaultdict(list)
            for o in outcomes:
                val = o.get("context", {}).get(key)
                if val:
                    val_rewards[str(val)].append(o["reward"])
            if val_rewards:
                top = max(val_rewards, key=lambda v: sum(val_rewards[v]) / len(val_rewards[v]))
                patterns.append({
                    "type": "context_pattern",
                    "context_key": key,
                    "best_value": top,
                    "avg_reward": round(sum(val_rewards[top]) / len(val_rewards[top]), 2),
                    "samples": len(val_rewards[top]),
                })

        self._patterns["last_analysis"] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "outcomes_analyzed": len(outcomes),
            "patterns_found": len(patterns),
            "patterns": patterns[:20],  # Keep top 20
        }
        self._save()

        return self._patterns["last_analysis"]

    def get_top_strategies(self, agent: str) -> list:
        """Get top-performing strategies for an agent."""
        analysis = self._patterns.get("last_analysis", {})
        patterns = analysis.get("patterns", [])
        return [
            p for p in patterns
            if p.get("agent") == agent and p.get("verdict") == "recommended"
        ]

    def get_insights(self) -> list:
        """Get human-readable insights from patterns."""
        analysis = self._patterns.get("last_analysis", {})
        patterns = analysis.get("patterns", [])
        insights = []

        for p in patterns:
            if p["type"] == "agent_action_performance":
                if p["verdict"] == "recommended":
                    insights.append(
                        f"💡 {p['agent']}: '{p['action']}' performs well "
                        f"(avg reward: {p['avg_reward']}, {p['samples']} samples)")
                elif p["verdict"] == "avoid":
                    insights.append(
                        f"⚠️ {p['agent']}: '{p['action']}' underperforms "
                        f"(avg reward: {p['avg_reward']}, {p['samples']} samples)")

            if p["type"] == "time_performance":
                insights.append(
                    f"⏰ Best results at {p['best_hour']}:00, "
                    f"worst at {p['worst_hour']}:00")

        return insights

    def health(self) -> dict:
        return {
            "last_analysis": self._patterns.get("last_analysis", {}).get("timestamp", "never"),
            "patterns_count": len(self._patterns.get("last_analysis", {}).get("patterns", [])),
        }


# ===================================================================
# 3. FEEDBACK LOOP — Adaptive Agent Behavior
# ===================================================================
class FeedbackLoop:
    """
    Uses outcomes and patterns to adjust agent behavior in real-time.

    Adjustments:
      - Action priorities (do more of what works)
      - Threshold sensitivity (be more/less aggressive based on success)
      - Strategy selection (choose best approach for each situation)
    """

    def __init__(self, tracker: OutcomeTracker, detector: PatternDetector,
                 path: Path = STRATEGIES_FILE):
        self.tracker = tracker
        self.detector = detector
        self.path = path
        self._strategies: dict = {}
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                with open(self.path) as f:
                    self._strategies = json.load(f)
            except Exception:
                self._strategies = {}

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w") as f:
            json.dump(self._strategies, f, indent=2, default=str)

    def get_adjustment(self, agent: str, action_type: str) -> dict:
        """
        Get behavioral adjustments for an agent action.

        Returns priority adjustment and strategy tips.
        """
        stats = self.tracker.get_agent_stats(agent)
        actions_stats = self.tracker.get_action_stats(action_type)

        # Base adjustment
        adjustment = {
            "agent": agent,
            "action": action_type,
            "priority_adjustment": 0,  # -5 to +5
            "confidence": 0.5,
            "recommendation": "proceed",
        }

        # Adjust based on success rate
        if stats["total"] >= 3:
            if stats["success_rate"] > 80:
                adjustment["priority_adjustment"] = 2
                adjustment["confidence"] = 0.8
                adjustment["recommendation"] = "prioritize"
            elif stats["success_rate"] < 40:
                adjustment["priority_adjustment"] = -2
                adjustment["confidence"] = 0.6
                adjustment["recommendation"] = "review"

        # Adjust based on avg reward
        if actions_stats["total"] >= 3:
            if actions_stats["avg_reward"] > 40:
                adjustment["priority_adjustment"] = 2
            elif actions_stats["avg_reward"] < -30:
                adjustment["priority_adjustment"] = -3
                adjustment["recommendation"] = "avoid"

        # Cache strategy
        key = f"{agent}:{action_type}"
        self._strategies[key] = {
            **adjustment,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self._save()

        return adjustment

    def should_auto_approve(self, action_type: str, risk_level: int,
                            agent: str = "sales") -> bool:
        """
        Learn whether actions of this type should auto-approve.

        Returns True if historical success rate is high enough.
        """
        stats = self.tracker.get_agent_stats(agent)
        if stats["total"] < 10:
            return False  # Not enough data

        # Auto-approve low-risk actions with high success rate
        if risk_level <= 2 and stats["success_rate"] > 85:
            return True

        return False

    def get_agent_profile(self, agent: str) -> dict:
        """Build a learning profile for an agent."""
        stats = self.tracker.get_agent_stats(agent)
        top_strategies = self.detector.get_top_strategies(agent)

        # Recent trend
        recent = self.tracker.get_recent(agent=agent, limit=20)
        recent_rewards = [o["reward"] for o in recent]
        trend = "improving" if len(recent_rewards) >= 3 and \
            sum(recent_rewards[-3:]) > sum(recent_rewards[:3]) else "stable"

        return {
            "agent": agent,
            "stats": stats,
            "top_strategies": top_strategies,
            "trend": trend,
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }


# ===================================================================
# 4. LEARNING ENGINE — unified API
# ===================================================================
class LearningEngine:
    """
    Master learning system that coordinates all learning subsystems.

    Provides a single API for agents to record outcomes,
    get feedback, and improve over time.
    """

    def __init__(self):
        self.tracker = OutcomeTracker()
        self.detector = PatternDetector(self.tracker)
        self.feedback = FeedbackLoop(self.tracker, self.detector)

    def record_outcome(self, agent: str, action_type: str,
                       context: dict, result: dict, reward: float):
        """Record an action outcome and trigger learning."""
        self.tracker.record(agent, action_type, context, result, reward)

        # Auto-analyze every 50 new outcomes
        total = self.tracker.count()
        if total > 0 and total % 50 == 0:
            self.detector.analyze()

    def get_recommendation(self, agent: str, action_type: str) -> dict:
        """Get learning-based recommendation for an action."""
        return self.feedback.get_adjustment(agent, action_type)

    def get_insights(self) -> list:
        """Get human-readable learning insights."""
        self.detector.analyze()
        return self.detector.get_insights()

    def get_agent_profile(self, agent: str) -> dict:
        """Get full learning profile for an agent."""
        return self.feedback.get_agent_profile(agent)

    def get_system_stats(self) -> dict:
        """Get overall learning system statistics."""
        return {
            "total_outcomes": self.tracker.count(),
            "agents_with_data": len(set(o["agent"] for o in self.tracker._outcomes)),
            "patterns_analyzed": self.detector.health()["patterns_count"],
            "strategies_tracked": len(self.feedback._strategies),
        }

    def analyze_patterns(self) -> dict:
        """Force pattern analysis."""
        return self.detector.analyze()

    def health(self) -> dict:
        return {
            **self.get_system_stats(),
            "tracker": self.tracker.health(),
            "detector": self.detector.health(),
        }


# ===================================================================
# SINGLETON
# ===================================================================
learning_engine = LearningEngine()

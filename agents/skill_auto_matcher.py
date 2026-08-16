#!/usr/bin/env python3
"""
QuickKitAI — Auto Skill Matcher (Self-Scaling Agent Skills)
============================================================
When ANY agent is created (by user or system), this module:
  1. Reads the agent's name + description + module
  2. Uses web-research-backed category mapping + 100% reasoning to pick BEST skills
  3. Auto-attaches them — NO user prompt needed
  4. Scales per-agent: each agent gets exactly the skills its role needs

Design:
  - SKILL_CATALOG: every available skill + the keywords/roles it serves
  - match_skills(agent_name, description) -> list of skill names (auto-decided)
  - This runs at agent registration time (agent_manager) so new agents
    automatically get their skill stack without asking the user.

Triggered by: agent creation (factory, chat, CLI)
"""

from __future__ import annotations

import logging
from typing import List

logger = logging.getLogger("skill_auto_matcher")

# ============================================================
# SKILL CATALOG — what each skill does + which roles need it
# (web-research informed: best-practice agent skill stacks)
# ============================================================
SKILL_CATALOG = {
    "research": {
        "desc": "Web research, company intel, lead research",
        "keywords": ["research", "intel", "lead", "company", "market", "investigation"],
        "roles": ["research", "intel", "lead_intake", "sales", "marketing", "seo", "aeo"],
    },
    "email_generation": {
        "desc": "Personalized outreach email generation",
        "keywords": ["email", "outreach", "sales", "follow", "message", "contact"],
        "roles": ["sales", "universal_sales", "marketing", "ops", "support", "onboarding"],
    },
    "lead_scoring": {
        "desc": "BANT/priority lead scoring",
        "keywords": ["lead", "score", "priority", "deal", "qualify"],
        "roles": ["sales", "universal_sales", "lead_intake", "conversion", "intel"],
    },
    "seo": {
        "desc": "SEO analysis, keyword research, content optimization",
        "keywords": ["seo", "keyword", "ranking", "search", "organic", "content"],
        "roles": ["seo", "aeo", "content", "marketing", "geo"],
    },
    "geo": {
        "desc": "Geo-intelligence, local SEO, market expansion",
        "keywords": ["geo", "local", "location", "map", "regional", "area"],
        "roles": ["geo", "seo", "marketing"],
    },
    "data_analysis": {
        "desc": "Analytics, metrics, data processing",
        "keywords": ["analytics", "metric", "data", "report", "dashboard", "tracking"],
        "roles": ["analytics", "conversion", "reporting", "intel", "ops"],
    },
    "report_generation": {
        "desc": "Multi-source reports, dashboards, aggregation",
        "keywords": ["report", "dashboard", "summary", "aggregate", "export"],
        "roles": ["reporting", "analytics", "marketing", "ops"],
    },
    "content_creation": {
        "desc": "Blog, social media, landing page creation",
        "keywords": ["content", "blog", "social", "post", "copy", "creative", "video", "image"],
        "roles": ["content", "marketing", "seo", "aeo", "youtube", "demo"],
    },
    "crm_sync": {
        "desc": "Twenty CRM read/write, timeline, deals",
        "keywords": ["crm", "deal", "contact", "twenty", "pipeline", "customer"],
        "roles": ["crm", "crm_sync", "twenty_client", "sales", "universal_sales", "support", "onboarding", "ops"],
    },
    "memory": {
        "desc": "Persistent + advanced memory (episodic/semantic)",
        "keywords": ["memory", "remember", "learn", "context", "state"],
        "roles": ["advanced_memory", "agent_memory", "learning_system", "demo"],
    },
    "planning": {
        "desc": "Task planning, strategy decomposition",
        "keywords": ["plan", "strategy", "task", "decompose", "schedule", "orchestrate"],
        "roles": ["planner", "task", "ops", "learning_system"],
    },
    "self_healing": {
        "desc": "Health monitoring, circuit breakers, recovery",
        "keywords": ["health", "recover", "monitor", "heal", "stable", "watchdog"],
        "roles": ["self_healing", "security", "ops"],
    },
    "security": {
        "desc": "RBAC, rate limiting, audit, API keys",
        "keywords": ["security", "auth", "rbac", "permission", "audit", "key"],
        "roles": ["security", "self_healing"],
    },
    "image_gen": {
        "desc": "AI image generation (free/limited backends)",
        "keywords": ["image", "visual", "photo", "graphic", "thumbnail", "poster"],
        "roles": ["youtube", "demo", "content", "marketing", "aeo"],
    },
    "video_gen": {
        "desc": "Video creation from images (ffmpeg)",
        "keywords": ["video", "short", "reel", "clip", "movie"],
        "roles": ["youtube", "content", "demo"],
    },
    "messaging": {
        "desc": "Telegram/WhatsApp/Slack send-receive",
        "keywords": ["telegram", "whatsapp", "slack", "notify", "message", "chat"],
        "roles": ["messaging", "support", "sales", "universal_sales", "ops"],
    },
    "learning": {
        "desc": "RL learning engine, outcome tracking",
        "keywords": ["learn", "rl", "outcome", "recommend", "improve"],
        "roles": ["learning_system", "advanced_memory"],
    },
    "demo_build": {
        "desc": "Client demo bundle + live presentation",
        "keywords": ["demo", "presentation", "pitch", "showcase", "client"],
        "roles": ["demo"],
    },
    "youtube_automation": {
        "desc": "YouTube upload, community posts, quota guard",
        "keywords": ["youtube", "upload", "post", "channel", "video"],
        "roles": ["youtube"],
    },
}


def match_skills(agent_name: str, description: str = "", module: str = "") -> List[str]:
    """
    AUTO-DECIDE best skills for an agent. No user prompt.
    Uses: name + description + module keywords scored against SKILL_CATALOG.
    Returns list of skill names to attach (top matches, max 6 for perf).
    """
    text = f"{agent_name} {description} {module}".lower()
    scores = {}
    for skill, meta in SKILL_CATALOG.items():
        score = 0
        # Direct role match (strongest)
        if agent_name in meta.get("roles", []):
            score += 10
        # Keyword match
        for kw in meta.get("keywords", []):
            if kw in text:
                score += 2
        # Description relevance
        if any(w in text for w in meta.get("desc", "").lower().split()[:5]):
            score += 1
        if score > 0:
            scores[skill] = score

    # Sort by score desc, take top 6 (keep agent lean but capable)
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    chosen = [s for s, _ in ranked[:6]]
    logger.info("[SkillMatcher] %s -> %s", agent_name, chosen)
    return chosen


# Skills that should ALWAYS be available to every agent (base stack)
BASE_SKILLS = ["memory", "planning"]


def get_agent_skill_stack(agent_name: str, description: str = "", module: str = "") -> List[str]:
    """Full skill stack = base + auto-matched (deduped)."""
    matched = match_skills(agent_name, description, module)
    stack = list(dict.fromkeys(BASE_SKILLS + matched))  # preserve order, dedupe
    return stack


if __name__ == "__main__":
    import sys
    name = sys.argv[1] if len(sys.argv) > 1 else "test_agent"
    desc = sys.argv[2] if len(sys.argv) > 2 else ""
    print(f"Agent: {name}")
    print(f"Auto skills: {get_agent_skill_stack(name, desc)}")

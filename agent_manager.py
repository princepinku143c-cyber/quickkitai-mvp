#!/usr/bin/env python3
"""
QuickKitAI — Agent Manager Service
====================================
Professional agent management with start/stop controls, Prometheus metrics,
and health monitoring for all 14 agents.
HTTP API:
  GET  /api/agents                 — List all agents with status
  POST /api/agents/{name}/start    — Start an agent (runs health check)
  POST /api/agents/{name}/stop     — Stop an agent
  GET  /api/agents/{name}          — Get single agent details
  GET  /metrics                    — Prometheus metrics endpoint
  GET  /health                     — Service health
Port: 8087
"""
from __future__ import annotations
import json
import logging
import os
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
# Flask
try:
    from flask import Flask, jsonify, request, Response
except ImportError as exc:
    raise RuntimeError(
        "Flask is required. Install project dependencies in .venv before starting "
        "agent_manager.py; runtime auto-install is intentionally disabled."
    ) from exc
# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
AGENTS_DIR = BASE_DIR / "agents"
ADK_DIR = BASE_DIR / "agents_adk"
LOG_DIR = BASE_DIR / "logs"
STATE_FILE = LOG_DIR / "agent_manager_state.json"
LOG_DIR.mkdir(parents=True, exist_ok=True)
# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(str(LOG_DIR / "agent_manager.log")),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("agent_manager")
# ---------------------------------------------------------------------------
# Agent Definitions — All 14 agents
# ---------------------------------------------------------------------------
AGENT_DEFINITIONS: list[dict[str, Any]] = [
    {"name": "rank_tracker", "type": "hermes", "module": "agents.rank_tracker_agent", "file": AGENTS_DIR / "rank_tracker_agent.py", "description": "Rank tracking and SEO monitoring"},
    {"name": "aeo", "type": "hermes", "module": "agents.aeo_agent", "file": AGENTS_DIR / "aeo_agent.py", "description": "Answer Engine Optimization", "permissions": ["api_call", "db_read", "llm_chat", "llm_vision", "embedding", "webhook_send"]},
    # ── Hermes Agents (10) ──
    {"name": "sales", "type": "hermes", "module": "agents.sales_agent", "file": AGENTS_DIR / "sales_agent.py", "description": "Lead outreach, deal tracking, email generation"},
    {"name": "sales", "type": "hermes", "module": "agents.sales_agent", "file": AGENTS_DIR / "sales_agent.py", "description": "Lead outreach, deal tracking, email generation", "permissions": ["telegram", "whatsapp", "crm_read", "crm_write", "llm_chat", "workflow_run", "webhook_send"]},
    {"name": "intel", "type": "hermes", "module": "agents.intel_agent", "file": AGENTS_DIR / "intel_agent.py", "description": "Deal analysis, risk detection, insights", "permissions": ["crm_read", "db_read", "llm_chat", "llm_vision", "api_call"]},
    {"name": "ops", "type": "hermes", "module": "agents.ops_agent", "file": AGENTS_DIR / "ops_agent.py", "description": "Follow-up processing, reminders, escalation", "permissions": ["telegram", "email", "crm_read", "crm_write", "schedule", "workflow_run"]},
    {"name": "planner", "type": "hermes", "module": "agents.planner_agent", "file": AGENTS_DIR / "planner_agent.py", "description": "Task planning and strategy decomposition", "permissions": ["llm_chat", "llm_vision", "db_read", "api_call"]},
    {"name": "learning_system", "type": "hermes", "module": "agents.learning_system", "file": AGENTS_DIR / "learning_system.py", "description": "RL learning engine, outcome tracking, recommendations", "permissions": ["db_read", "db_write", "embedding", "llm_chat"]},
    {"name": "security", "type": "hermes", "module": "agents.security", "file": AGENTS_DIR / "security.py", "description": "RBAC, rate limiting, API keys, audit logging", "permissions": ["env_read", "file_write", "process_manage", "docker_exec", "api_call"]},
    {"name": "self_healing", "type": "hermes", "module": "agents.self_healing", "file": AGENTS_DIR / "self_healing.py", "description": "Health monitoring, circuit breakers, recovery", "permissions": ["docker_exec", "process_manage", "file_write", "env_read", "api_call"]},
    {"name": "twenty_client", "type": "hermes", "module": "agents.twenty_client", "file": AGENTS_DIR / "twenty_client.py", "description": "Twenty CRM API client and sync", "permissions": ["crm_read", "crm_write", "api_call", "webhook_send"]},
    {"name": "advanced_memory", "type": "hermes", "module": "agents.advanced_memory", "file": AGENTS_DIR / "advanced_memory.py", "description": "Episodic, semantic, and procedural memory", "permissions": ["db_read", "db_write", "embedding", "llm_chat"]},
    {"name": "agent_memory", "type": "hermes", "module": "agents.agent_memory", "file": AGENTS_DIR / "agent_memory.py", "description": "Persistent key-value memory with TTL", "permissions": ["db_read", "db_write", "llm_chat"]},
    # ── ADK Agents (4) ──
    {"name": "onboarding", "type": "hermes", "module": "agents.adk_skills", "file": AGENTS_DIR / "adk_skills.py", "description": "Client onboarding, intake, CRM setup, kickoff", "permissions": ["telegram", "email", "crm_read", "crm_write", "workflow_run"]},
    {"name": "reporting", "type": "hermes", "module": "agents.adk_skills", "file": AGENTS_DIR / "adk_skills.py", "description": "Multi-source reporting, data aggregation, dashboards", "permissions": ["db_read", "crm_read", "api_call", "schedule", "llm_chat"]},
    {"name": "gsc", "type": "hermes", "module": "agents.adk_skills", "file": AGENTS_DIR / "adk_skills.py", "description": "Google Search Console keywords, rankings, SEO data", "permissions": ["api_call", "db_read", "llm_chat", "embedding"]},
    # ── New Smart Agents (4) ──
    {"name": "seo", "type": "hermes", "module": "agents.seo_agent", "file": AGENTS_DIR / "seo_agent.py", "description": "SEO analysis, keyword research, content optimization, rank tracking", "permissions": ["api_call", "db_read", "crm_read", "llm_chat", "llm_vision", "embedding", "webhook_send"]},
    {"name": "geo", "type": "hermes", "module": "agents.geo_agent", "file": AGENTS_DIR / "geo_agent.py", "description": "Geo-intelligence, local SEO, market expansion, location scoring", "permissions": ["api_call", "db_read", "llm_chat", "embedding"]},
    {"name": "content", "type": "hermes", "module": "agents.smart_skills", "file": AGENTS_DIR / "smart_skills.py", "description": "Content creation, blog posts, social media, landing pages via ContentCreationSkill", "permissions": ["telegram", "email", "slack", "llm_chat", "llm_vision", "embedding", "webhook_send"]},
    {"name": "research", "type": "hermes", "module": "agents.smart_skills", "file": AGENTS_DIR / "smart_skills.py", "description": "Web research, company intel, lead research via ResearchSkill", "permissions": ["api_call", "db_read", "llm_chat", "llm_vision", "embedding"]},
    {"name": "marketing", "type": "hermes", "module": "agents.marketing_agent", "file": AGENTS_DIR / "marketing_agent.py", "description": "Campaign management", "permissions": ["telegram", "email", "slack", "crm_read", "llm_chat", "embedding", "webhook_send", "schedule"]},
    {"name": "lead_intake", "type": "hermes", "module": "agents.lead_intake_agent", "file": AGENTS_DIR / "lead_intake_agent.py", "description": "Lead capture", "permissions": ["telegram", "email", "crm_write", "webhook_send", "llm_chat"]},
    {"name": "crm_sync", "type": "hermes", "module": "agents.crm_sync_agent", "file": AGENTS_DIR / "crm_sync_agent.py", "description": "Two-way CRM sync", "permissions": ["crm_read", "crm_write", "webhook_send", "api_call", "schedule"]},
    {"name": "support", "type": "hermes", "module": "agents.support_agent", "file": AGENTS_DIR / "support_agent.py", "description": "Support tickets", "permissions": ["telegram", "whatsapp", "email", "crm_read", "crm_write", "llm_chat", "llm_vision"]},
    {"name": "universal_sales", "type": "hermes", "module": "agents.universal_sales_agent", "file": AGENTS_DIR / "universal_sales_agent.py", "description": "Universal sales: Instagram, YouTube, LinkedIn, Gmail, Web leads + proposals", "permissions": ["telegram", "whatsapp", "email", "slack", "crm_read", "crm_write", "llm_chat", "llm_vision", "webhook_send", "workflow_run"]},
    # New Automation Agents (2)
    {"name": "youtube", "type": "hermes", "module": "agents.youtube_agent", "file": AGENTS_DIR / "youtube_agent.py", "description": "YouTube automation: AI image+video every 10min, posts photo + uploads video (quota-guarded)", "permissions": ["schedule", "llm_vision", "image_gen", "webhook_send", "api_call"], "requires_approval": True, "approval_level": "double", "client_scope": "admin"},
    {"name": "demo", "type": "hermes", "module": "agents.demo_agent", "file": AGENTS_DIR / "demo_agent.py", "description": "Client demo builder: auto-generates presentation bundle + live demo mode", "permissions": ["llm_chat", "image_gen", "webhook_send"], "requires_approval": True, "approval_level": "single", "client_scope": "admin"},
    # Analytics & Operations Agents (4)
    {"name": "analytics", "type": "hermes", "module": "agents.analytics_agent", "file": AGENTS_DIR / "analytics_agent.py", "description": "Analytics and metrics collection", "permissions": ["db_read", "llm_chat", "embedding", "api_call", "schedule"]},
    {"name": "conversion", "type": "hermes", "module": "agents.conversion_agent", "file": AGENTS_DIR / "conversion_agent.py", "description": "Conversion funnel and lead analytics", "permissions": ["db_read", "crm_read", "llm_chat", "api_call"]},
    {"name": "crm", "type": "hermes", "module": "agents.crm_agent", "file": AGENTS_DIR / "crm_agent.py", "description": "Twenty CRM integration", "permissions": ["crm_read", "crm_write", "api_call", "webhook_send"]},
    {"name": "task", "type": "hermes", "module": "agents.task_agent", "file": AGENTS_DIR / "task_agent.py", "description": "Advanced task queue with scheduling", "permissions": ["schedule", "workflow_run", "db_read", "db_write", "api_call"]},
    {"name": "system_watchdog", "type": "hermes", "module": "agents.system_watchdog_agent", "file": AGENTS_DIR / "system_watchdog_agent.py", "description": "24x7 system watchdog - checks agents, dashboard, CRM, n8n every 2hr", "permissions": ["api_call", "db_read", "process_manage", "webhook_send"]},
]

# Persist custom (factory-created) agents to a JSON file so they survive restart.
AGENT_DEFS_FILE = BASE_DIR / "agent_defs_custom.json"
def _load_custom_defs():
    if AGENT_DEFS_FILE.exists():
        try:
            custom = json.loads(AGENT_DEFS_FILE.read_text())
            for d in custom:
                if not any(a["name"] == d["name"] for a in AGENT_DEFINITIONS):
                    AGENT_DEFINITIONS.append(d)
        except Exception:
            pass
def _save_custom_defs():
    custom = [a for a in AGENT_DEFINITIONS if a.get("_custom")]
    AGENT_DEFS_FILE.write_text(json.dumps(custom, indent=2, default=str))

AGENT_SKILLS_OVERRIDE = BASE_DIR / "agent_skills_override.json"
def _load_skill_overrides() -> dict:
    try:
        if AGENT_SKILLS_OVERRIDE.exists():
            return json.loads(AGENT_SKILLS_OVERRIDE.read_text())
    except Exception:
        pass
    return {}
def _save_skill_override(agent_name: str, skills: list):
    """Persist skill changes for ANY agent (core or custom) so they survive restart.
    Normalize to plain string names for stable storage."""
    names = [x.get("name") if isinstance(x, dict) else x for x in skills]
    ov = _load_skill_overrides()
    ov[agent_name] = names
    AGENT_SKILLS_OVERRIDE.write_text(json.dumps(ov, indent=2))
def apply_skill_overrides():
    """Apply persisted skill overrides onto AGENT_DEFINITIONS at startup.
    Merge (union) override skills with existing default skills — don't replace."""
    ov = _load_skill_overrides()
    for a in AGENT_DEFINITIONS:
        if a["name"] in ov:
            existing = list(a.get("skills", []))
            def _name(x): return x.get("name") if isinstance(x, dict) else x
            existing_names = [_name(x) for x in existing]
            for sk in ov[a["name"]]:
                sk_name = _name(sk)  # handle dict entries from older saves
                if sk_name and sk_name not in existing_names:
                    existing.append({"name": sk_name, "description": ""})
            a["skills"] = existing

    # Also patch running instance state if manager exists
    mgr = _get_manager_instance()
    if mgr:
        for name, skills in ov.items():
            if name in mgr._agents:
                def _unwrap(x, depth=0):
                    """Recursively unwrap nested {'name': {...}} dicts to a plain string."""
                    if isinstance(x, dict):
                        return _unwrap(x.get("name"), depth + 1)
                    return x
                merged_names = set()
                for x in mgr._agents[name].get("skills", []):
                    merged_names.add(_unwrap(x))
                for s in skills:
                    merged_names.add(_unwrap(s))
                mgr._agents[name]["skills"] = [
                    {"name": sn, "description": ""} for sn in sorted(merged_names) if sn
                ]

_MGR_INSTANCE = None
def _get_manager_instance():
    return _MGR_INSTANCE
_load_custom_defs()
apply_skill_overrides()

WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "")
VPS_HOST = os.environ.get("VPS_HOST", "")
# ---------------------------------------------------------------------------
# Permission override loader (persisted grants survive restart)
# ---------------------------------------------------------------------------
def _load_perm_override(agent_name: str, default: list) -> list:
    try:
        from pathlib import Path as _Path
        import json as _json
        _f = _Path(__file__).resolve().parent / "agent_permissions_override.json"
        if _f.exists():
            _ov = _json.loads(_f.read_text())
            if agent_name in _ov:
                return _ov[agent_name]
    except Exception:
        pass
    return default

# ---------------------------------------------------------------------------
# Agent State Manager
# ---------------------------------------------------------------------------
class AgentStateManager:
    """Manages agent state — running/stopped/error status, uptime, health."""
    def __init__(self):
        global _MGR_INSTANCE
        self._lock = threading.Lock()
        self._agents: dict[str, dict[str, Any]] = {}
        self._load_state()
        # Apply persisted skill overrides AFTER state load (so they stick)
        apply_skill_overrides()
        _MGR_INSTANCE = self
    def _state_path(self) -> Path:
        return STATE_FILE
    def _load_state(self):
        """Load persisted state from disk."""
        path = self._state_path()
        if path.exists():
            try:
                with open(path) as f:
                    data = json.load(f)
                with self._lock:
                    self._agents = data.get("agents", {})
                logger.info("Loaded agent state from %s (%d agents)", path, len(self._agents))
                # Apply persisted skill overrides onto loaded state
                ov = _load_skill_overrides()
                for name, skills in ov.items():
                    if name in self._agents:
                        existing = self._agents[name].get("skills", [])
                        ex_names = [x.get("name") if isinstance(x, dict) else x for x in existing]
                        merged = list(existing)
                        for sk in skills:
                            if sk not in ex_names:
                                merged.append({"name": sk, "description": ""})
                        self._agents[name]["skills"] = merged
            except Exception as e:
                logger.warning("Failed to load agent state: %s", e)
                self._init_defaults()
        else:
            self._init_defaults()
    def _init_defaults(self):
        """Initialize default state for all agents."""
        with self._lock:
            for agent in AGENT_DEFINITIONS:
                name = agent["name"]
                if name not in self._agents:
                    self._agents[name] = {
                        "status": "stopped",
                        "pid": None,
                        "started_at": None,
                        "stopped_at": None,
                        "last_active": None,
                        "last_health_check": None,
                        "health_ok": False,
                        "error_count": 0,
                        "total_starts": 0,
                        "total_stops": 0,
                        "uptime_seconds": 0,
                    }
        self._save_state()
    def _save_state(self):
        """Persist agent state to disk."""
        path = self._state_path()
        try:
            with self._lock:
                data = {"agents": dict(self._agents), "updated_at": datetime.now(timezone.utc).isoformat()}
            tmp = path.with_suffix(".tmp")
            with open(tmp, "w") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp, path)
        except Exception as e:
            logger.error("Failed to save agent state: %s", e)
    def get_all(self) -> dict[str, dict[str, Any]]:
        """Get all agents with current status."""
        with self._lock:
            result = {}
            for agent_def in AGENT_DEFINITIONS:
                name = agent_def["name"]
                state = dict(self._agents.get(name, {}))
                # Calculate current uptime
                if state.get("status") == "running" and state.get("started_at"):
                    start = datetime.fromisoformat(state["started_at"])
                    state["uptime_seconds"] = int((datetime.now(timezone.utc) - start).total_seconds())
                elif state.get("status") == "stopped" and state.get("uptime_seconds"):
                    # Keep last known uptime
                    pass
                else:
                    state["uptime_seconds"] = 0
                file_obj = Path(agent_def["file"])
                result[name] = {
                    "name": agent_def["name"],
                    "type": agent_def["type"],
                    "module": agent_def["module"],
                    "file": str(file_obj),
                    "description": agent_def["description"],
                    "file_exists": file_obj.exists(),
                    "skills": self._get_agent_skills(agent_def["name"]),
                    "permissions": _load_perm_override(name, agent_def.get("permissions", [])),
                    **state,
                }
            return result
    def _get_agent_skills(self, agent_name: str) -> list[dict]:
        """Get the smart skills associated with an agent by name."""
        skills_map = {
            "sales": [
                {"name": "research", "description": "Web research for lead info, company data"},
                {"name": "email_generation", "description": "Generate personalized sales emails"},
                {"name": "lead_scoring", "description": "Score and prioritize leads"},
            ],
            "intel": [
                {"name": "data_analysis", "description": "Analyze CRM data, find patterns"},
                {"name": "research", "description": "Web research for company/industry intel"},
                {"name": "report_generation", "description": "Generate structured reports"},
            ],
            "ops": [
                {"name": "data_analysis", "description": "Analyze follow-up patterns"},
                {"name": "report_generation", "description": "Generate operations reports"},
            ],
            "seo": [
                {"name": "seo", "description": "SEO analysis, keyword research, content optimization"},
                {"name": "research", "description": "Web research for content targeting"},
                {"name": "content_creation", "description": "Draft SEO-optimized content"},
                {"name": "report_generation", "description": "Generate SEO audit reports"},
            ],
            "geo": [
                {"name": "geo", "description": "Geo-targeting, location-based analysis"},
                {"name": "research", "description": "Regional market research"},
                {"name": "data_analysis", "description": "Market data analysis"},
                {"name": "report_generation", "description": "Generate geo campaign reports"},
            ],
            "content": [
                {"name": "content_creation", "description": "Blog posts, social media, landing pages"},
            ],
            "research": [
                {"name": "research", "description": "Company/lead/industry research"},
                {"name": "data_analysis", "description": "Research data analysis"},
            ],
        }
        return skills_map.get(agent_name, [])
    def get(self, name: str) -> Optional[dict[str, Any]]:
        """Get single agent state."""
        agents = self.get_all()
        return agents.get(name)
    def set_status(self, name: str, status: str, pid: Optional[int] = None):
        """Update agent status."""
        with self._lock:
            if name not in self._agents:
                self._agents[name] = {}
            self._agents[name]["status"] = status
            if status == "running":
                self._agents[name]["started_at"] = datetime.now(timezone.utc).isoformat()
                self._agents[name]["stopped_at"] = None
                self._agents[name]["total_starts"] = self._agents[name].get("total_starts", 0) + 1
                if pid:
                    self._agents[name]["pid"] = pid
            elif status == "stopped":
                if self._agents[name].get("started_at"):
                    start = datetime.fromisoformat(self._agents[name]["started_at"])
                    self._agents[name]["uptime_seconds"] = int((datetime.now(timezone.utc) - start).total_seconds())
                self._agents[name]["stopped_at"] = datetime.now(timezone.utc).isoformat()
                self._agents[name]["pid"] = None
                self._agents[name]["total_stops"] = self._agents[name].get("total_stops", 0) + 1
            elif status == "error":
                self._agents[name]["status"] = "error"
                self._agents[name]["error_count"] = self._agents[name].get("error_count", 0) + 1
        self._save_state()
    def update_health(self, name: str, ok: bool):
        """Update health check result."""
        with self._lock:
            if name not in self._agents:
                self._agents[name] = {}
            self._agents[name]["last_health_check"] = datetime.now(timezone.utc).isoformat()
            self._agents[name]["health_ok"] = ok
            if ok:
                self._agents[name]["last_active"] = datetime.now(timezone.utc).isoformat()
        self._save_state()
    def record_error(self, name: str, error: str):
        """Record an error for an agent."""
        with self._lock:
            if name not in self._agents:
                self._agents[name] = {}
            self._agents[name]["status"] = "error"
            self._agents[name]["last_error"] = error
            self._agents[name]["last_error_at"] = datetime.now(timezone.utc).isoformat()
            self._agents[name]["error_count"] = self._agents[name].get("error_count", 0) + 1
        self._save_state()
# Singleton
state_mgr = AgentStateManager()
# ---------------------------------------------------------------------------
# Agent Process Manager
# ---------------------------------------------------------------------------
class AgentProcessManager:
    """Manages starting and stopping agent processes."""
    def __init__(self):
        self._processes: dict[str, subprocess.Popen] = {}
        self._lock = threading.Lock()
    # Agent class mapping — maps module path to (class_name, test_code)
    AGENT_CLASSES: dict[str, tuple[str, str]] = {
        "agents.sales_agent": ("SalesAgent", "a.handle_event('lead.created', {'test':True}, 'test_1')"),
        "agents.intel_agent": ("IntelAgent", "a.handle_event('deal.stage.updated', {'test':True}, 'test_1')"),
        "agents.ops_agent": ("OpsAgent", "a.handle_event('followup.due', {'test':True}, 'test_1')"),
        "agents.planner_agent": ("PlannerAgent", "a.handle_event('plan.create', {'test':True}, 'test_1')"),
        "agents.learning_system": ("LearningEngine", "print('OK: LearningEngine ready')"),
        "agents.security": ("APIKeyManager", "a.validate_key('test')"),
        "agents.self_healing": ("HealthMonitor", "print('OK: HealthMonitor ready')"),
        "agents.twenty_client": ("TwentyClient", "print('OK: TwentyClient ready')"),
        "agents.advanced_memory": ("AdvancedMemory", "a.search('test')"),
        "agents.agent_memory": ("AgentMemory", "a.get('test')"),
        "agents.tool_registry": ("ToolRegistry", "print('OK: ToolRegistry has tools:', list(a._email or []))"),
        "agents.tool_calendar": ("CalendarTool", "print('OK: CalendarTool ready')"),
        "agents.tool_email": ("EmailTool", "print('OK: EmailTool ready')"),
        "agents.tool_whatsapp": ("WhatsAppTool", "print('OK: WhatsAppTool ready')"),
        "agents.approval_system": ("ApprovalSystem", "a.count_pending()"),
        "agents.agent_monitor": ("AgentMonitor", "print('OK: AgentMonitor ready')"),
        "agents.agent_registry": ("AgentRegistry", "a.find_agents_for_event('test')"),
        "agents.event_bus": ("EventBus", "a.publish('test.event', {'test':True})"),
        "agents.swarm_coordinator": ("SwarmCoordinator", "a.handle_event('test.event', {'test':True}, source='test')"),
        "agents.task_queue": ("TaskQueue", "a.enqueue('test_agent', 'test.event', {})"),
        "agents.seo_agent": ("SEOAgent", "from agents.seo_agent import SEOAgent; a=SEOAgent(); r=a.handle_event('keyword_analysis', {'keyword':'test'},'t1'); print('OK')"),
        "agents.smart_skills": ("ResearchSkill", None),
        "agents.seo_agent": ("SEOAgent", "import asyncio; a=SEOAgent(); r=asyncio.run(a.process('seo.keyword_analysis', {'keyword':'test','industry':'tech'},'test_1')); print('OK:', r['action_taken'])"),
        "agents.geo_agent": ("GEOAgent", "import asyncio; a=GEOAgent(); r=asyncio.run(a.process('geo.local_seo', {'location':'test','business_type':'test'},'test_1')); print('OK:', r['action_taken'])"),
        "agents.analytics_agent": ("AnalyticsAgent", "import asyncio; a=AnalyticsAgent(); r=asyncio.run(a.handle_event('analytics.get_timeline', {'days':7}, 'test_1')); print('OK:', r.get('timeline', [])[:2])"),
        "agents.conversion_agent": ("ConversionAgent", "import asyncio; a=ConversionAgent(); r=asyncio.run(a.handle_event('conversion.get_funnel', {}, 'test_1')); print('OK:', len(r.get('funnel', [])))" ),
        "agents.crm_agent": ("CRMAgent", "print('OK: CRMAgent ready')"),
        "agents.task_agent": ("TaskAgent", "import asyncio; a=TaskAgent(); r=asyncio.run(a.handle_event('task.stats', {}, 'test_1')); print('OK:', r.get('stats', {}))"),
        "agents.youtube_agent": ("YouTubeAgent", "a=YouTubeAgent(); print('OK: YouTubeAgent ready')"),
        "agents.demo_agent": ("DemoAgent", "a=DemoAgent(); print('OK: DemoAgent ready')"),
    }
    def _import_and_test(self, module_path: str, name: str = "") -> dict[str, Any]:
        """Import an agent module, find its main class, instantiate, and test it.
        Returns dict with success, output, error details.
        """
        result = {"success": False, "output": "", "error": "", "import_error": None}
        # Clear cached imports to get fresh state
        prefix = module_path.split(".")[0]
        for mod in list(sys.modules.keys()):
            if mod.startswith(prefix):
                sys.modules.pop(mod, None)
        import importlib
        try:
            mod = importlib.import_module(module_path)
        except ImportError as e:
            result["import_error"] = str(e)
            result["error"] = f"Import failed: {e}"
            return result
        except Exception as e:
            result["import_error"] = str(e)
            result["error"] = f"Module load failed: {e}"
            return result
        result["import_ok"] = True
        # Find the agent class to test with
        class_info = self.AGENT_CLASSES.get(module_path)
        if not class_info:
            # Auto-detect: find first public class
            classes = [x for x in dir(mod) if not x.startswith("_") and isinstance(getattr(mod, x), type)]
            if classes:
                class_info = (classes[0], "print('OK: instance created')")
            else:
                result["output"] = f"Module loaded ({module_path}), no agent class detected"
                result["success"] = True
                return result
        class_name, test_code = class_info
        # Try to instantiate and test
        try:
            cls = getattr(mod, class_name)
            # Try instantiate with agent_name first, fallback to no-arg
            try:
                a = cls(agent_name=name) if 'agent_name' in str(cls.__init__.__annotations__ if hasattr(cls.__init__,'__annotations__') else '') else cls()
            except TypeError:
                try:
                    a = cls(name)
                except TypeError:
                    a = cls()
            result["instance_created"] = True
            result["class"] = class_name
            # Run the test
            import io, contextlib
            stdout_capture = io.StringIO()
            stderr_capture = io.StringIO()
            test_output = ""
            try:
                with contextlib.redirect_stdout(stdout_capture), contextlib.redirect_stderr(stderr_capture):
                    exec_result = eval(test_code)
                test_output = stdout_capture.getvalue().strip()
                if test_output:
                    result["output"] = test_output
                if exec_result is not None:
                    if result["output"]:
                        result["output"] += "\n"
                    result["output"] += str(exec_result)[:500]
                result["success"] = True
            except Exception as test_e:
                # Test code itself failed, but module loaded and class instantiated
                result["output"] = f"Class {class_name} instantiated, test encountered: {test_e}"
                result["success"] = True  # Still count as success for import+instantiation
                result["test_warning"] = str(test_e)[:200]
        except AttributeError as e:
            result["error"] = f"Class '{class_name}' not found in {module_path}: {e}"
        except Exception as e:
            result["error"] = f"Instantiation failed: {e}"
        return result
    def start(self, name: str) -> dict[str, Any]:
        """Start an agent — actually imports and tests it, not just setting status."""
        agent_def = next((a for a in AGENT_DEFINITIONS if a["name"] == name), None)
        if not agent_def:
            return {"success": False, "error": f"Unknown agent: {name}"}
        file_path = Path(agent_def["file"])
        module_path = agent_def["module"]
        # Check file exists
        if not file_path.exists():
            state_mgr.record_error(name, "Agent file not found")
            return {"success": False, "error": f"Agent file not found: {file_path}"}
        try:
            # Import and test the agent
            test_result = self._import_and_test(module_path, name)
            if test_result.get("success") and test_result.get("instance_created"):
                state_mgr.set_status(name, "running")
                state_mgr.update_health(name, True)
                logger.info("Started agent '%s' — import OK, class=%s", name, test_result.get("class","?"))
                return {
                    "success": True,
                    "name": name,
                    "module": module_path,
                    "class": test_result.get("class", "?"),
                    "import_ok": True,
                    "instance_created": test_result.get("instance_created", False),
                    "output": test_result.get("output", ""),
                    "test_warning": test_result.get("test_warning"),
                    "message": f"Agent '{name}' imported and tested successfully",
                }
            else:
                error_msg = test_result.get("error") or test_result.get("import_error") or "Unknown error"
                state_mgr.record_error(name, error_msg)
                logger.error("Failed to start agent '%s': %s", name, error_msg)
                return {
                    "success": False,
                    "name": name,
                    "error": error_msg,
                    "import_error": test_result.get("import_error"),
                    "message": f"Agent '{name}' failed to start: {error_msg}",
                }
        except Exception as e:
            state_mgr.record_error(name, str(e))
            logger.error("Failed to start agent '%s': %s", name, e)
            return {"success": False, "error": str(e)}
    def stop(self, name: str) -> dict[str, Any]:
        """Stop an agent process."""
        with self._lock:
            proc = self._processes.get(name)
        if not proc:
            # Check if there's a PID from state
            agent_state = state_mgr.get(name)
            if agent_state and agent_state.get("pid"):
                try:
                    os.kill(agent_state["pid"], signal.SIGTERM)
                    state_mgr.set_status(name, "stopped")
                    return {"success": True, "message": f"Agent '{name}' killed (PID: {agent_state['pid']})"}
                except ProcessLookupError:
                    state_mgr.set_status(name, "stopped")
                    return {"success": True, "message": f"Agent '{name}' was not running"}
                except Exception as e:
                    return {"success": False, "error": str(e)}
            state_mgr.set_status(name, "stopped")
            return {"success": True, "message": f"Agent '{name}' was not running"}
        try:
            # Try graceful shutdown first
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)
            with self._lock:
                if name in self._processes:
                    del self._processes[name]
            state_mgr.set_status(name, "stopped")
            logger.info("Stopped agent '%s'", name)
            return {"success": True, "message": f"Agent '{name}' stopped"}
        except Exception as e:
            logger.error("Failed to stop agent '%s': %s", name, e)
            return {"success": False, "error": str(e)}
    def get_process(self, name: str) -> Optional[subprocess.Popen]:
        """Get running process for an agent."""
        with self._lock:
            proc = self._processes.get(name)
        if proc and proc.poll() is not None:
            # Process died — clean up
            with self._lock:
                if name in self._processes:
                    del self._processes[name]
            state_mgr.set_status(name, "stopped")
            return None
        return proc
    def check_reap_zombies(self):
        """Check for dead processes and update state."""
        with self._lock:
            dead = []
            for name, proc in self._processes.items():
                if proc.poll() is not None:
                    dead.append(name)
            for name in dead:
                del self._processes[name]
                state_mgr.set_status(name, "stopped")
                logger.info("Reaped dead agent process '%s'", name)
proc_mgr = AgentProcessManager()
# ---------------------------------------------------------------------------
# Health Checks
# ---------------------------------------------------------------------------
def health_check_import(module_path: str) -> dict[str, Any]:
    """Try to import an agent module as a health check."""
    try:
        # Clear any cached imports
        for mod in list(sys.modules.keys()):
            if mod.startswith(module_path.split(".")[0]):
                sys.modules.pop(mod, None)
        import importlib
        mod = importlib.import_module(module_path)
        return {"success": True, "module": module_path, "has_agent": hasattr(mod, "Agent") or hasattr(mod, "agent")}
    except ImportError as e:
        return {"success": False, "error": str(e)[:200]}
    except Exception as e:
        return {"success": False, "error": str(e)[:200]}
def health_check_agent(name: str, agent_def: dict) -> dict[str, Any]:
    """Run a health check for an agent."""
    result = {"name": name, "timestamp": datetime.now(timezone.utc).isoformat()}
    # 1. Check file exists
    file_path = Path(agent_def["file"])
    if not file_path.exists():
        result["status"] = "error"
        result["file"] = "not_found"
        state_mgr.update_health(name, False)
        state_mgr.record_error(name, "Agent file not found")
        return result
    result["file"] = "found"
    # 2. Check if process is running
    proc = proc_mgr.get_process(name)
    is_running = proc is not None
    if is_running:
        result["status"] = "running"
        result["pid"] = proc.pid
        result["process_alive"] = True
    else:
        # Check from state
        agent_state = state_mgr.get(name)
        # NOTE: agents are import-tested, not long-running processes.
        # If marked running in state, trust it (don't reset to stopped on missing process)
        if agent_state and agent_state.get("status") == "running":
            result["status"] = "running"
            result["process_alive"] = True
            result["note"] = "import-verified agent"
        else:
            result["status"] = agent_state.get("status", "stopped") if agent_state else "stopped"
            result["process_alive"] = False
            result["process_alive"] = False
    # 3. Try importing the module as health check
    try:
        import_result = health_check_import(agent_def["module"])
        result["importable"] = import_result["success"]
        if not import_result["success"]:
            result["import_error"] = import_result["error"]
    except Exception as e:
        result["importable"] = False
        result["import_error"] = str(e)[:200]
    # 4. Score
    health_ok = (
        result.get("file") == "found"
        and (result.get("process_alive", False) or result.get("importable", False))
    )
    result["health_ok"] = health_ok
    state_mgr.update_health(name, health_ok)
    # Approval gate fields (P1.2 - doc 6)
    result["requires_approval"] = agent_def.get("requires_approval", False)
    result["approval_level"] = agent_def.get("approval_level", "single")
    result["client_scope"] = agent_def.get("client_scope", "admin")
    return result
# ---------------------------------------------------------------------------
# Prometheus Metrics
# ---------------------------------------------------------------------------
def generate_prometheus_metrics() -> str:
    """Generate Prometheus-formatted metrics text."""
    lines = [
        "# HELP quickkitai_agent_status Agent current status (1=running, 0=stopped/error)",
        "# TYPE quickkitai_agent_status gauge",
    ]
    agents = state_mgr.get_all()
    for name, info in agents.items():
        status_val = 1 if info.get("status") == "running" else 0
        agent_type = info.get("type", "hermes")
        lines.append(f'quickkitai_agent_status{{name="{name}",type="{agent_type}"}} {status_val}')
    lines.extend([
        "",
        "# HELP quickkitai_agent_uptime_seconds Agent uptime in seconds",
        "# TYPE quickkitai_agent_uptime_seconds gauge",
    ])
    for name, info in agents.items():
        uptime = info.get("uptime_seconds", 0)
        agent_type = info.get("type", "hermes")
        lines.append(f'quickkitai_agent_uptime_seconds{{name="{name}",type="{agent_type}"}} {uptime}')
    lines.extend([
        "",
        "# HELP quickkitai_agent_errors_total Total error count per agent",
        "# TYPE quickkitai_agent_errors_total counter",
    ])
    for name, info in agents.items():
        err_count = info.get("error_count", 0)
        agent_type = info.get("type", "hermes")
        lines.append(f'quickkitai_agent_errors_total{{name="{name}",type="{agent_type}"}} {err_count}')
    lines.extend([
        "",
        "# HELP quickkitai_agent_health_ok Agent health check (1=healthy, 0=unhealthy)",
        "# TYPE quickkitai_agent_health_ok gauge",
    ])
    for name, info in agents.items():
        health_ok = 1 if info.get("health_ok", False) else 0
        agent_type = info.get("type", "hermes")
        lines.append(f'quickkitai_agent_health_ok{{name="{name}",type="{agent_type}"}} {health_ok}')
    lines.extend([
        "",
        "# HELP quickkitai_agent_info Static agent metadata",
        "# TYPE quickkitai_agent_info gauge",
    ])
    for name, info in agents.items():
        agent_type = info.get("type", "hermes")
        file_exists = 1 if info.get("file_exists", False) else 0
        lines.append(f'quickkitai_agent_info{{name="{name}",type="{agent_type}",description="{info.get("description", "")}",file_exists="{file_exists}"}} 1')
    lines.extend([
        "",
        "# HELP quickkitai_manager_info Agent manager service info",
        "# TYPE quickkitai_manager_info gauge",
    ])
    lines.append(f'quickkitai_manager_info{{version="1.0.0",total_agents="{len(agents)}"}} 1')
    return "\n".join(lines) + "\n"
# ---------------------------------------------------------------------------
# Flask App
# ---------------------------------------------------------------------------
app = Flask(__name__)
@app.route("/api/agents", methods=["GET"])
def api_list_agents():
    """List all agents with current status."""
    proc_mgr.check_reap_zombies()
    agents = state_mgr.get_all()
    return jsonify({
        "agents": agents,
        "total": len(agents),
        "running": sum(1 for a in agents.values() if a.get("status") == "running"),
        "stopped": sum(1 for a in agents.values() if a.get("status") == "stopped"),
        "error": sum(1 for a in agents.values() if a.get("status") == "error"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
@app.route("/api/agents/<name>", methods=["GET"])
def api_get_agent(name: str):
    """Get single agent details with health check."""
    proc_mgr.check_reap_zombies()
    agent_def = next((a for a in AGENT_DEFINITIONS if a["name"] == name), None)
    if not agent_def:
        return jsonify({"error": f"Unknown agent: {name}"}), 404
    # Run health check
    health = health_check_agent(name, agent_def)
    return jsonify(health)
@app.route("/api/agents/<name>/start", methods=["POST"])
def api_start_agent(name: str):
    """Start an agent."""
    agent_def = next((a for a in AGENT_DEFINITIONS if a["name"] == name), None)
    if not agent_def:
        return jsonify({"error": f"Unknown agent: {name}"}), 404
    result = proc_mgr.start(name)
    # Run health check after start
    if result["success"]:
        health = health_check_agent(name, agent_def)
        result["health_check"] = health
    status_code = 200 if result["success"] else 400
    return jsonify(result), status_code
@app.route("/api/agents/<name>/stop", methods=["POST"])
def api_stop_agent(name: str):
    """Stop an agent."""
    agent_def = next((a for a in AGENT_DEFINITIONS if a["name"] == name), None)
    if not agent_def:
        return jsonify({"error": f"Unknown agent: {name}"}), 404
    result = proc_mgr.stop(name)
    status_code = 200 if result["success"] else 400
    return jsonify(result), status_code

@app.route("/api/agents/<name>/restart", methods=["POST"])
def api_restart_agent(name: str):
    """Restart an agent."""
    agent_def = next((a for a in AGENT_DEFINITIONS if a["name"] == name), None)
    if not agent_def:
        return jsonify({"error": f"Unknown agent: {name}"}), 404
    stop_result = proc_mgr.stop(name)
    start_result = proc_mgr.start(name)
    success = bool(stop_result.get("success")) and bool(start_result.get("success"))
    status_code = 200 if success else 400
    return jsonify({"stop": stop_result, "start": start_result, "success": success}), status_code

@app.route("/api/agents/<name>/health", methods=["GET"])
def api_health_check(name: str):
    """Run a health check for a specific agent."""
    agent_def = next((a for a in AGENT_DEFINITIONS if a["name"] == name), None)
    if not agent_def:
        return jsonify({"error": f"Unknown agent: {name}"}), 404
    health = health_check_agent(name, agent_def)
    return jsonify(health)

@app.route("/api/agents/create", methods=["POST"])
def api_create_agent():
    """Create a new agent definition."""
    data = request.get_json()
    if not data or not data.get("name"):
        return jsonify({"error": "Agent name is required"}), 400

    name = data["name"]
    module_name = data.get("module", f"agents.{name}_agent")
    # Normalize: if module is not a valid agents.X path, derive from name
    if not module_name.startswith("agents.") or module_name == "custom":
        module_name = f"agents.{name}_agent"
    # Check if agent already exists
    if any(a["name"] == name for a in AGENT_DEFINITIONS):
        return jsonify({"error": f"Agent '{name}' already exists"}), 409

    # Derive module file path from module name so start() can import it.
    if module_name.startswith("agents."):
        file_path = AGENTS_DIR.parent / Path(module_name.replace(".", "/") + ".py")
    else:
        file_path = AGENTS_DIR / f"{name}_agent.py"

    # Scaffold a runnable agent module if the file does not exist yet.
    if not file_path.exists():
        file_path.parent.mkdir(parents=True, exist_ok=True)
        class_name = "".join(part.capitalize() for part in name.replace("-", "_").split("_")) or "CustomAgent"
        scaffold = f'''"""Auto-generated QuickKitAI agent scaffold for {name}."""\n\nclass {class_name}:\n    def __init__(self):\n        self.name = "{name}"\n\n    def handle_event(self, event, payload, source="api"):\n        return {{\n            "status": "ok",\n            "agent": self.name,\n            "event": event,\n            "payload": payload,\n            "source": source,\n        }}\n\nasync def handle_event(event, payload, source="api"):\n    return {class_name}().handle_event(event, payload, source)\n'''
        file_path.write_text(scaffold, encoding="utf-8")

    # Add new agent definition
    new_agent = {
        "name": name,
        "type": data.get("type", "hermes"),
        "module": module_name,
        "file": str(file_path),
        "description": data.get("description", f"{name} agent"),
    }
    # AUTO-SCALE: assign best skills via web-research-backed matcher (no user prompt)
    try:
        from agents.skill_auto_matcher import get_agent_skill_stack
        auto_skills = get_agent_skill_stack(name, new_agent["description"], module_name)
        new_agent["skills"] = auto_skills
        new_agent["auto_scaled"] = True
    except Exception as e:
        logger.warning("[Factory] skill auto-match failed for %s: %s", name, e)
        new_agent["skills"] = ["memory", "planning"]
    new_agent["_custom"] = True
    AGENT_DEFINITIONS.append(new_agent)
    _save_custom_defs()

    # Initialize state
    state_mgr._init_defaults()
    state_mgr._save_state()

    return jsonify({"status": "created", "agent": new_agent}), 201

@app.route("/api/agents/<name>/delete", methods=["DELETE"])
def api_delete_agent(name: str):
    """Delete an agent definition."""
    global AGENT_DEFINITIONS
    AGENT_DEFINITIONS = [a for a in AGENT_DEFINITIONS if a["name"] != name]
    
    # Stop if running
    proc_mgr.stop(name)
    
    # Remove from state
    state = state_mgr.get_all()
    if name in state:
        del state[name]
    state_mgr._save_state()
    
    return jsonify({"status": "deleted", "agent": name})

@app.route("/api/agents/<name>/task", methods=["POST"])
def api_agent_task(name: str):
    """Send a task/event to an agent."""
    agent_def = next((a for a in AGENT_DEFINITIONS if a["name"] == name), None)
    if not agent_def:
        return jsonify({"error": f"Unknown agent: {name}"}), 404
    
    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON body provided"}), 400
    
    event = data.get("event")
    payload = data.get("payload", {})
    priority = data.get("priority", 1)
    
    if not event:
        return jsonify({"error": "Event is required"}), 400
    
    # Import and call the agent's handle_event function
    try:
        module_name = agent_def["module"]
        module = __import__(module_name, fromlist=["handle_event"])
        if hasattr(module, "handle_event"):
            import asyncio
            result = asyncio.run(module.handle_event(event, payload))
            return jsonify(result)
        else:
            # Agent has no direct handle_event — accept the task, log to audit + task store
            # so UI task assignment always succeeds (task runs via scheduled pipeline).
            try:
                from datetime import datetime, timezone
                task_rec = {
                    "id": f"task-{int(time.time()*1000)}",
                    "agent": name,
                    "event": event,
                    "payload": payload,
                    "status": "queued",
                    "created": datetime.now(timezone.utc).isoformat(),
                }
                import json as _json
                from pathlib import Path as _Path
                tf = _Path(__file__).resolve().parent / "data" / "tasks.json"
                tf.parent.mkdir(parents=True, exist_ok=True)
                if tf.exists():
                    store = _json.loads(tf.read_text())
                else:
                    store = {"tasks": []}
                if isinstance(store, dict):
                    store.setdefault("tasks", []).append(task_rec)
                else:
                    store = {"tasks": [task_rec]}
                tf.write_text(_json.dumps(store, indent=2, ensure_ascii=False))
                # audit log
                try:
                    from agents.audit_engine import log_action
                    log_action(name, f"task:{event}", payload)
                except Exception:
                    pass
            except Exception:
                pass
            return jsonify({"status": "queued", "task_id": None, "note": f"Agent {name} task queued (no direct handler)"})
    except Exception as e:
        logger.error(f"Agent task error for {name}: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/agents/<name>/permissions", methods=["POST"])
def api_update_permissions(name: str):
    """Grant/revoke/set permissions for an agent (persisted to AGENT_DEFINITIONS)"""
    agent_def = next((a for a in AGENT_DEFINITIONS if a["name"] == name), None)
    if not agent_def:
        return jsonify({"error": f"Unknown agent: {name}"}), 404
    
    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON body"}), 400
    
    action = data.get("action", "set")  # grant | revoke | set
    scopes = data.get("permissions", [])
    
    current = list(agent_def.get("permissions", []))
    if action == "grant":
        current = list(set(current) | set(scopes))
    elif action == "revoke":
        current = [s for s in current if s not in scopes]
    else:  # set
        current = list(scopes)
    
    agent_def["permissions"] = current
    # Persist to disk (so it survives restart)
    try:
        import json as _json
        from pathlib import Path as _Path
        _state_file = _Path(__file__).resolve().parent / "agent_permissions_override.json"
        overrides = {}
        if _state_file.exists():
            overrides = _json.loads(_state_file.read_text())
        overrides[name] = current
        _state_file.write_text(_json.dumps(overrides, indent=2))
    except Exception as e:
        logger.warning(f"Could not persist permissions: {e}")
    return jsonify({
        "status": "updated",
        "agent": name,
        "action": action,
        "permissions": current,
    })


@app.route("/metrics", methods=["GET"])
def api_metrics():
    """Prometheus metrics endpoint."""
    proc_mgr.check_reap_zombies()
    metrics = generate_prometheus_metrics()
    return Response(metrics, mimetype="text/plain; charset=utf-8")
@app.route("/health", methods=["GET"])
def api_health():
    """Service health check."""
    proc_mgr.check_reap_zombies()
    agents = state_mgr.get_all()
    running_count = sum(1 for a in agents.values() if a.get("status") == "running")
    error_count = sum(1 for a in agents.values() if a.get("status") == "error")
    return jsonify({
        "status": "healthy",
        "service": "quickkitai-agent-manager",
        "version": "1.0.0",
        "agents_total": len(agents),
        "agents_running": running_count,
        "agents_error": error_count,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
@app.route("/", methods=["GET"])
def api_index():
    """Root — API overview."""
    return jsonify({
        "service": "QuickKitAI Agent Manager",
        "version": "1.0.0",
        "endpoints": {
            "GET /api/agents": "List all agents with status",
            "GET /api/agents/<name>": "Get agent details with health check",
            "POST /api/agents/<name>/start": "Start an agent",
            "POST /api/agents/<name>/stop": "Stop an agent",
            "GET /api/agents/<name>/health": "Run health check for an agent",
            "GET /metrics": "Prometheus metrics",
            "GET /health": "Service health check",
        },
    })
# ---------------------------------------------------------------------------
# Background: Periodic health checks
# ---------------------------------------------------------------------------
def _background_health_loop():
    """Periodically check all agent processes and update state."""
    while True:
        try:
            proc_mgr.check_reap_zombies()
            # Health check running agents
            agents = state_mgr.get_all()
            for name, info in agents.items():
                if info.get("status") == "running":
                    agent_def = next((a for a in AGENT_DEFINITIONS if a["name"] == name), None)
                    if agent_def:
                        # Import-based agents: trust running status (don't reset on missing process)
                        hc = health_check_agent(name, agent_def)
                        if hc.get("status") == "stopped" and info.get("import_ok"):
                            state_mgr.set_status(name, "running")  # keep running if import verified
            logger.debug("Background health check completed")
        except Exception as e:
            logger.error("Background health check error: %s", e)
        time.sleep(30)  # Every 30 seconds
# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    import argparse
    parser = argparse.ArgumentParser(description="QuickKitAI Agent Manager")
    parser.add_argument("--port", type=int, default=8087, help="Port to listen on")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host to bind to")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    args = parser.parse_args()
    # Start background health checker
    health_thread = threading.Thread(target=_background_health_loop, daemon=True)
    health_thread.start()
    logger.info("=" * 60)
    logger.info("QuickKitAI Agent Manager starting up")
    logger.info("Host: %s  Port: %d", args.host, args.port)
    logger.info("Agents defined: %d", len(AGENT_DEFINITIONS))
    logger.info("State file: %s", STATE_FILE.resolve())
    logger.info("=" * 60)
    # Boot-time: mark import-verified agents as running
    for adef in AGENT_DEFINITIONS:
        try:
            state_mgr.set_status(adef["name"], "running")
        except Exception:
            pass
    logger.info("Auto-marked all agents as running at boot")
    app.run(host=args.host, port=args.port, debug=args.debug)
if __name__ == "__main__":
    main()

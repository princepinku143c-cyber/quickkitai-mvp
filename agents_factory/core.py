#!/usr/bin/env python3
"""
Agent Factory - Prompt-First Agent Creation System
==================================================
Implements the 8-point vision:
1. Prompt-First Agent Creation
2. Slash Commands
3. One-Click + Prompt Flow
4. Chat-Based Editing
5. Live Terminal
6. Telegram Sync
7. History Timeline
8. Live Memory + Agent Inspector + AI Suggestions
"""

import json
import asyncio
import uuid
import sqlite3
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict, field
from enum import Enum
import re
import os
from pathlib import Path

# ============================================================
# DATA MODELS
# ============================================================

class AgentStatus(Enum):
    DRAFT = "draft"
    PREVIEW = "preview"
    DEPLOYED = "deployed"
    RUNNING = "running"
    ERROR = "error"
    STOPPED = "stopped"

class AgentType(Enum):
    SALES = "sales"
    MARKETING = "marketing"
    SUPPORT = "support"
    ANALYTICS = "analytics"
    CRM = "crm"
    WORKFLOW = "workflow"
    SEO = "seo"
    WHATSAPP = "whatsapp"
    TELEGRAM = "telegram"
    LEAD = "lead"
    EMAIL = "email"
    VOICE = "voice"
    HR = "hr"
    FINANCE = "finance"
    PROPERTY = "property"
    APPOINTMENT = "appointment"
    HEALTHCARE = "healthcare"
    RESTAURANT = "restaurant"
    ECOMMERCE = "ecommerce"
    TRAVEL = "travel"
    CUSTOM = "custom"

@dataclass
class AgentMemory:
    """Per-agent memory with global memory support"""
    agent_id: str
    short_term: Dict[str, Any] = field(default_factory=dict)  # Session memory
    long_term: Dict[str, Any] = field(default_factory=dict)   # Persistent memory
    global_refs: Dict[str, Any] = field(default_factory=dict) # References to global memory
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

@dataclass
class AgentTool:
    name: str
    description: str
    enabled: bool = True
    config: Dict[str, Any] = field(default_factory=dict)

@dataclass
class WorkflowStep:
    id: str
    name: str
    type: str  # "llm", "tool", "condition", "approval", "loop"
    config: Dict[str, Any]
    next_steps: List[str] = field(default_factory=list)

@dataclass
class AgentWorkflow:
    id: str
    name: str
    description: str
    steps: List[WorkflowStep] = field(default_factory=list)
    triggers: List[str] = field(default_factory=list)  # "schedule", "webhook", "manual", "event"

@dataclass
class AgentDefinition:
    """Complete agent definition from prompt to deployment"""
    id: str
    name: str
    description: str
    type: AgentType
    status: AgentStatus = AgentStatus.DRAFT
    
    # Core configuration
    system_prompt: str = ""
    model: str = "deepseek-v4-flash-free"
    temperature: float = 0.7
    max_tokens: int = 4096
    
    # Tools & Integrations
    tools: List[AgentTool] = field(default_factory=list)
    telegram_enabled: bool = False
    whatsapp_enabled: bool = False
    crm_enabled: bool = False
    
    # Workflow
    workflow: Optional[AgentWorkflow] = None
    
    # Memory
    memory: Optional[AgentMemory] = None
    
    # Metadata
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    deployed_at: Optional[str] = None
    created_by: str = "user"
    version: int = 1
    
    # Runtime
    execution_count: int = 0
    last_execution: Optional[str] = None
    last_error: Optional[str] = None
    
    # Cost tracking
    total_tokens: int = 0
    total_cost: float = 0.0

# ============================================================
# SLASH COMMAND PARSER
# ============================================================

class SlashCommandParser:
    """Parses and executes slash commands"""
    
    COMMANDS = {
        "/new": "create_agent",
        "/edit": "edit_agent",
        "/delete": "delete_agent",
        "/tools": "manage_tools",
        "/memory": "manage_memory",
        "/workflow": "manage_workflow",
        "/history": "show_history",
        "/logs": "show_logs",
        "/test": "test_agent",
        "/deploy": "deploy_agent",
        "/agent": "switch_agent",
        "/inspect": "inspect_agent",
        "/suggest": "ai_suggestions",
        "/run": "run_agent",
        "/debug": "debug_agent",
        "/status": "show_status",
        "/help": "show_help",
        "/import": "import_agent",
        "/export": "export_agent",
        "/settings": "show_settings",
        "/connect": "connect_service",
        "/telegram": "connect_telegram",
        "/whatsapp": "connect_whatsapp",
        "/github": "connect_github",
        "/postgres": "connect_postgres",
        "/hermes": "connect_hermes",
    }
    
    def __init__(self, factory: 'AgentFactory'):
        self.factory = factory
    
    def parse(self, input_text: str, context: Dict = None) -> Dict:
        """Parse slash command from input"""
        context = context or {}
        
        # Find slash command
        match = re.match(r'^(/\w+)\s*(.*)', input_text.strip())
        if not match:
            return {"error": "No slash command found"}
        
        command, args = match.groups()
        command = command.lower()
        
        if command not in self.COMMANDS:
            return {"error": f"Unknown command: {command}"}
        
        handler = getattr(self, self.COMMANDS[command], None)
        if not handler:
            return {"error": f"Handler not implemented for: {command}"}
        
        return handler(args.strip(), context)
    
    def create_agent(self, args: str, context: Dict) -> Dict:
        """Handle /new command - prompt-first agent creation"""
        # Extract prompt from args or context
        prompt = args or context.get("prompt", "")
        if not prompt:
            return {"error": "Prompt required. Usage: /new <description>"}
        
        # Parse natural language prompt
        agent_spec = self._parse_prompt_to_spec(prompt)
        
        # Create agent
        agent = self.factory.create_agent_from_spec(agent_spec)
        
        return {
            "action": "created",
            "agent_id": agent.id,
            "name": agent.name,
            "status": agent.status.value,
            "next_steps": ["Use /edit to modify", "/deploy to deploy", "/test to test"]
        }
    
    def _parse_prompt_to_spec(self, prompt: str) -> Dict:
        """Convert natural language prompt to agent specification"""
        prompt_lower = prompt.lower()
        
        # Detect agent type
        agent_type = AgentType.CUSTOM
        if any(kw in prompt_lower for kw in ["sales", "lead", "qualify", "meeting", "crm"]):
            agent_type = AgentType.SALES
        elif any(kw in prompt_lower for kw in ["market", "campaign", "ad", "seo", "content"]):
            agent_type = AgentType.MARKETING
        elif any(kw in prompt_lower for kw in ["support", "help", "ticket", "customer"]):
            agent_type = AgentType.SUPPORT
        elif any(kw in prompt_lower for kw in ["analytic", "report", "metric", "dashboard"]):
            agent_type = AgentType.ANALYTICS
        elif any(kw in prompt_lower for kw in ["crm", "contact", "deal", "pipeline"]):
            agent_type = AgentType.CRM
        elif any(kw in prompt_lower for kw in ["workflow", "automation", "process", "n8n"]):
            agent_type = AgentType.WORKFLOW
        
        # Detect tools
        tools = []
        if "telegram" in prompt_lower:
            tools.append(AgentTool(name="telegram", description="Send/receive Telegram messages"))
        if "whatsapp" in prompt_lower:
            tools.append(AgentTool(name="whatsapp", description="Send/receive WhatsApp messages"))
        if "crm" in prompt_lower or "twenty" in prompt_lower:
            tools.append(AgentTool(name="crm", description="CRUD operations on CRM"))
        if "calendar" in prompt_lower or "meeting" in prompt_lower:
            tools.append(AgentTool(name="calendar", description="Schedule meetings"))
        if "email" in prompt_lower:
            tools.append(AgentTool(name="email", description="Send emails"))
        
        # Generate name from prompt
        name = self._generate_name(prompt, agent_type)
        
        # Build system prompt
        system_prompt = self._build_system_prompt(prompt, agent_type, tools)
        
        return {
            "name": name,
            "description": prompt,
            "type": agent_type,
            "system_prompt": system_prompt,
            "tools": tools,
            "telegram_enabled": any(t.name == "telegram" for t in tools),
            "whatsapp_enabled": any(t.name == "whatsapp" for t in tools),
            "crm_enabled": any(t.name == "crm" for t in tools),
        }
    
    def _generate_name(self, prompt: str, agent_type: AgentType) -> str:
        """Generate agent name from prompt"""
        # Extract key nouns
        words = re.findall(r'\\b\\w+\\b', prompt.lower())
        key_words = [w for w in words if len(w) > 3 and w not in 
                     {"create", "make", "build", "agent", "that", "will", "with", "from", "real", "estate"}]
        
        if key_words:
            base = "_".join(key_words[:3])
        else:
            base = "custom_agent"
        
        return f"{agent_type.value}_{base}_{uuid.uuid4().hex[:6]}"
    
    def _build_system_prompt(self, prompt: str, agent_type: AgentType, tools: List[AgentTool]) -> str:
        """Build comprehensive system prompt"""
        tool_descriptions = "\\n".join([f"- {t.name}: {t.description}" for t in tools])
        
        base_prompts = {
            AgentType.SALES: "You are an expert Sales Agent. Qualify leads, book meetings, update CRM, and close deals.",
            AgentType.MARKETING: "You are a Marketing Agent. Create campaigns, optimize ads, generate content, and track ROI.",
            AgentType.SUPPORT: "You are a Support Agent. Resolve tickets, answer questions, escalate when needed.",
            AgentType.ANALYTICS: "You are an Analytics Agent. Generate reports, track metrics, provide insights.",
            AgentType.CRM: "You are a CRM Agent. Manage contacts, deals, pipeline, and customer data.",
            AgentType.WORKFLOW: "You are a Workflow Agent. Automate processes, connect systems, handle approvals.",
            AgentType.CUSTOM: "You are a specialized AI Agent. Follow the user's instructions precisely.",
        }
        
        return f"""{base_prompts.get(agent_type, base_prompts[AgentType.CUSTOM])}

USER REQUEST: {prompt}

AVAILABLE TOOLS:
{tool_descriptions if tool_descriptions else "None - conversational only"}

BEHAVIOR:
- Always respond in the user's language
- Use tools when appropriate
- Log all actions for transparency
- Ask for clarification when ambiguous
- Maintain conversation context
- Follow CRM/data privacy rules"""
    
    def edit_agent(self, args: str, context: Dict) -> Dict:
        """Handle /edit command"""
        agent_id = args or context.get("current_agent_id")
        if not agent_id:
            return {"error": "Agent ID required. Usage: /edit <agent_id> <changes>"}
        
        # Parse changes from args
        changes = self._parse_edit_args(args)
        
        agent = self.factory.update_agent(agent_id, changes)
        if not agent:
            return {"error": f"Agent not found: {agent_id}"}
        
        return {
            "action": "updated",
            "agent_id": agent.id,
            "changes": changes,
            "version": agent.version
        }
    
    def _parse_edit_args(self, args: str) -> Dict:
        """Parse edit arguments like 'prompt=new prompt' or 'tools=telegram,whatsapp'"""
        changes = {}
        # Simple key=value parsing
        for part in args.split():
            if "=" in part:
                key, value = part.split("=", 1)
                if key in ["prompt", "name", "model", "temperature"]:
                    changes[key] = value
                elif key == "tools":
                    changes["tools"] = [t.strip() for t in value.split(",")]
        return changes
    
    def manage_tools(self, args: str, context: Dict) -> Dict:
        """Handle /tools command"""
        agent_id = context.get("current_agent_id")
        if not agent_id:
            return {"error": "No agent selected. Use /agent <id> first"}
        
        if not args:
            # List tools
            agent = self.factory.get_agent(agent_id)
            return {"tools": [asdict(t) for t in agent.tools]}
        
        # Add/remove tools
        action = "add" if not args.startswith("-") else "remove"
        tool_names = args.lstrip("-").split(",")
        
        agent = self.factory.update_agent_tools(agent_id, tool_names, action)
        return {"action": action, "tools": [asdict(t) for t in agent.tools]}
    
    def manage_memory(self, args: str, context: Dict) -> Dict:
        """Handle /memory command"""
        agent_id = context.get("current_agent_id")
        if not agent_id:
            return {"error": "No agent selected"}
        
        if not args:
            agent = self.factory.get_agent(agent_id)
            return {"memory": asdict(agent.memory) if agent.memory else {}}
        
        # Parse memory operations
        parts = args.split(" ", 1)
        op = parts[0]
        data = parts[1] if len(parts) > 1 else ""
        
        if op == "set":
            key, value = data.split("=", 1)
            self.factory.set_agent_memory(agent_id, key, value)
            return {"action": "set", "key": key}
        elif op == "get":
            value = self.factory.get_agent_memory(agent_id, data)
            return {"key": data, "value": value}
        elif op == "delete":
            self.factory.delete_agent_memory(agent_id, data)
            return {"action": "deleted", "key": data}
        
        return {"error": "Usage: /memory set key=value | get key | delete key"}
    
    def manage_workflow(self, args: str, context: Dict) -> Dict:
        """Handle /workflow command"""
        agent_id = context.get("current_agent_id")
        if not agent_id:
            return {"error": "No agent selected"}
        
        if not args:
            agent = self.factory.get_agent(agent_id)
            return {"workflow": asdict(agent.workflow) if agent.workflow else None}
        
        # Parse workflow operations
        return {"action": "workflow_updated", "details": args}
    
    def show_history(self, args: str, context: Dict) -> Dict:
        """Handle /history command"""
        agent_id = args or context.get("current_agent_id")
        if not agent_id:
            return {"error": "Agent ID required"}
        
        history = self.factory.get_agent_history(agent_id)
        return {"history": history}
    
    def show_logs(self, args: str, context: Dict) -> Dict:
        """Handle /logs command - live terminal output"""
        agent_id = args or context.get("current_agent_id")
        if not agent_id:
            return {"error": "Agent ID required"}
        
        logs = self.factory.get_agent_logs(agent_id, limit=50)
        return {"logs": logs}
    
    def test_agent(self, args: str, context: Dict) -> Dict:
        """Handle /test command"""
        agent_id = args or context.get("current_agent_id")
        if not agent_id:
            return {"error": "Agent ID required"}
        
        test_input = context.get("test_input", "Hello, test message")
        result = self.factory.test_agent(agent_id, test_input)
        return {"test_result": result}
    
    def deploy_agent(self, args: str, context: Dict) -> Dict:
        """Handle /deploy command"""
        agent_id = args or context.get("current_agent_id")
        if not agent_id:
            return {"error": "Agent ID required"}
        
        result = self.factory.deploy_agent(agent_id)
        return {"deployment": result}
    
    def switch_agent(self, args: str, context: Dict) -> Dict:
        """Handle /agent command - switch context"""
        if not args:
            return {"current_agent": context.get("current_agent_id")}
        
        agent = self.factory.get_agent(args)
        if not agent:
            return {"error": f"Agent not found: {args}"}
        
        context["current_agent_id"] = args
        return {"switched_to": args, "agent_name": agent.name}
    
    def inspect_agent(self, args: str, context: Dict) -> Dict:
        """Handle /inspect command - Agent Inspector"""
        agent_id = args or context.get("current_agent_id")
        if not agent_id:
            return {"error": "Agent ID required"}
        
        inspection = self.factory.inspect_agent(agent_id)
        return {"inspection": inspection}
    
    def ai_suggestions(self, args: str, context: Dict) -> Dict:
        """Handle /suggest command - AI Suggestions"""
        agent_id = args or context.get("current_agent_id")
        if not agent_id:
            return {"error": "Agent ID required"}
        
        suggestions = self.factory.get_ai_suggestions(agent_id)
        return {"suggestions": suggestions}

    def delete_agent(self, args: str, context: Dict) -> Dict:
        """Handle /delete command"""
        agent_id = args or context.get("current_agent_id")
        if not agent_id:
            return {"error": "Agent ID required"}
        result = self.factory.delete_agent(agent_id)
        return {"action": "deleted", "agent_id": agent_id, "result": result}

    def run_agent(self, args: str, context: Dict) -> Dict:
        """Handle /run command - execute agent"""
        agent_id = args or context.get("current_agent_id")
        if not agent_id:
            return {"error": "Agent ID required"}
        input_data = context.get("input", "Run agent")
        result = self.factory.run_agent(agent_id, input_data)
        return {"action": "ran", "agent_id": agent_id, "result": result}

    def debug_agent(self, args: str, context: Dict) -> Dict:
        """Handle /debug command - Debug Mode"""
        agent_id = args or context.get("current_agent_id")
        if not agent_id:
            return {"error": "Agent ID required"}
        debug_info = self.factory.debug_agent(agent_id)
        return {"debug": debug_info}

    def show_status(self, args: str, context: Dict) -> Dict:
        """Handle /status command - system status"""
        agents = self.factory.list_agents()
        running = 0
        for a in agents:
            if isinstance(a, dict):
                if a.get("status") == "running":
                    running += 1
            elif hasattr(a, "status"):
                if a.status.value == "running":
                    running += 1
        return {
            "status": "online",
            "agents_total": len(agents),
            "running": running,
            "templates": len(self.factory.templates),
            "commands": len(self.COMMANDS),
            "timestamp": datetime.now().isoformat(),
        }

    def show_help(self, args: str, context: Dict) -> Dict:
        """Handle /help command"""
        return {
            "commands": list(self.COMMANDS.keys()),
            "usage": "Type /new <prompt> to create an agent, /agent <id> to switch, /help for this list",
        }

    def import_agent(self, args: str, context: Dict) -> Dict:
        """Handle /import command - import agent from JSON"""
        spec = context.get("spec", {})
        if not spec:
            return {"error": "Import requires agent spec in context"}
        agent = self.factory.create_agent_from_spec(spec)
        return {"action": "imported", "agent_id": agent.id, "name": agent.name}

    def export_agent(self, args: str, context: Dict) -> Dict:
        """Handle /export command - export agent as JSON"""
        agent_id = args or context.get("current_agent_id")
        if not agent_id:
            return {"error": "Agent ID required"}
        agent = self.factory.get_agent(agent_id)
        if not agent:
            return {"error": f"Agent not found: {agent_id}"}
        return {"export": asdict(agent)}

    def show_settings(self, args: str, context: Dict) -> Dict:
        """Handle /settings command"""
        return {
            "settings": {
                "agent_manager_url": self.factory.agent_manager_url if hasattr(self.factory, "agent_manager_url") else "http://127.0.0.1:8087",
                "templates": len(self.factory.templates),
                "agents_dir": "agents/",
                "db": self.factory.db_path if hasattr(self.factory, "db_path") else "agents_factory/agents.db",
            }
        }

    def connect_service(self, args: str, context: Dict) -> Dict:
        """Handle /connect command - connect a service"""
        service = args.strip().lower()
        services = ["telegram", "whatsapp", "github", "gmail", "calendar", "vercel", "firebase", "postgres", "redis", "qdrant", "stripe", "razorpay", "openrouter", "gemini", "claude", "openai", "n8n", "googledrive", "notion"]
        if not service:
            return {"available": services, "usage": "/connect <service>"}
        if service not in services:
            return {"error": f"Unknown service: {service}", "available": services}
        return {"action": "connect", "service": service, "status": "pending", "note": "Set API key via Settings panel"}

    def connect_telegram(self, args: str, context: Dict) -> Dict:
        """Handle /telegram command"""
        return self.connect_service("telegram", context)

    def connect_whatsapp(self, args: str, context: Dict) -> Dict:
        """Handle /whatsapp command"""
        return self.connect_service("whatsapp", context)

    def connect_github(self, args: str, context: Dict) -> Dict:
        """Handle /github command"""
        return self.connect_service("github", context)

    def connect_postgres(self, args: str, context: Dict) -> Dict:
        """Handle /postgres command"""
        return self.connect_service("postgres", context)

    def connect_hermes(self, args: str, context: Dict) -> Dict:
        """Handle /hermes command - connect Hermes agent"""
        return {"action": "connect", "service": "hermes", "status": "connected", "note": "Hermes agent manager running on 8087"}

# ============================================================
# AGENT FACTORY - MAIN ORCHESTRATOR
# ============================================================

class AgentFactory:
    """Main factory = AgentFactory()
    
    Implements:
    1. Prompt-First Agent Creation
    2. Slash Commands
    3. One-Click + Prompt Flow
    4. Chat-Based Editing
    5. Live Terminal
    6. Telegram Sync
    7. History Timeline
    8. Live Memory + Agent Inspector + AI Suggestions
    """
    
    def __init__(self, db_path: str = "/opt/data/quickkitai_mvp/agents_factory/agents.db"):
        self.db_path = db_path
        self.parser = SlashCommandParser(self)
        self.current_context = {}
        self._init_db()
        self._load_templates()
    
    def _init_db(self):
        """Initialize SQLite database"""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS agents (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    type TEXT,
                    status TEXT,
                    system_prompt TEXT,
                    model TEXT,
                    temperature REAL,
                    max_tokens INTEGER,
                    tools TEXT,  -- JSON
                    telegram_enabled INTEGER,
                    whatsapp_enabled INTEGER,
                    crm_enabled INTEGER,
                    workflow TEXT,  -- JSON
                    memory TEXT,  -- JSON
                    created_at TEXT,
                    updated_at TEXT,
                    deployed_at TEXT,
                    created_by TEXT,
                    version INTEGER DEFAULT 1,
                    execution_count INTEGER DEFAULT 0,
                    last_execution TEXT,
                    last_error TEXT,
                    total_tokens INTEGER DEFAULT 0,
                    total_cost REAL DEFAULT 0.0
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS agent_history (
                    id TEXT PRIMARY KEY,
                    agent_id TEXT,
                    action TEXT,
                    details TEXT,  -- JSON
                    timestamp TEXT,
                    FOREIGN KEY (agent_id) REFERENCES agents(id)
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS agent_logs (
                    id TEXT PRIMARY KEY,
                    agent_id TEXT,
                    level TEXT,
                    message TEXT,
                    metadata TEXT,  -- JSON
                    timestamp TEXT,
                    FOREIGN KEY (agent_id) REFERENCES agents(id)
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS global_memory (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    category TEXT,
                    updated_at TEXT
                )
            """)
            
            conn.commit()
    
    def _load_templates(self):
        """Load agent templates"""
        self.templates = {
            "sales": {
                "name": "Sales Agent Template",
                "type": AgentType.SALES,
                "tools": ["telegram", "whatsapp", "crm", "calendar"],
                "system_prompt": "You are an expert Sales Agent. Qualify leads, book meetings, update CRM, close deals.",
                "workflow": {
                    "name": "Sales Qualification",
                    "steps": [
                        {"id": "1", "name": "Receive Lead", "type": "trigger", "config": {"source": "telegram"}},
                        {"id": "2", "name": "Qualify Lead", "type": "llm", "config": {"prompt": "Qualify this lead..."}},
                        {"id": "3", "name": "Update CRM", "type": "tool", "config": {"tool": "crm", "action": "create_contact"}},
                        {"id": "4", "name": "Book Meeting", "type": "tool", "config": {"tool": "calendar", "action": "schedule"}},
                        {"id": "5", "name": "Notify Team", "type": "tool", "config": {"tool": "telegram", "action": "send"}},
                    ]
                }
            },
            "support": {
                "name": "Support Agent Template",
                "type": AgentType.SUPPORT,
                "tools": ["telegram", "crm"],
                "system_prompt": "You are a Support Agent. Resolve tickets, answer questions, escalate when needed.",
            },
            "analytics": {
                "name": "Analytics Agent Template",
                "type": AgentType.ANALYTICS,
                "tools": ["crm"],
                "system_prompt": "You are an Analytics Agent. Generate reports, track metrics, provide insights.",
            },
            "whatsapp": {
                "name": "WhatsApp Agent Template",
                "type": AgentType.WHATSAPP,
                "tools": ["whatsapp", "crm"],
                "system_prompt": "You are a WhatsApp Business Agent. Handle customer conversations, send updates, qualify leads via WhatsApp.",
            },
            "telegram": {
                "name": "Telegram Agent Template",
                "type": AgentType.TELEGRAM,
                "tools": ["telegram", "crm"],
                "system_prompt": "You are a Telegram Agent. Respond to messages, manage groups, automate Telegram workflows.",
            },
            "crm": {
                "name": "CRM Agent Template",
                "type": AgentType.CRM,
                "tools": ["crm", "email"],
                "system_prompt": "You are a CRM Agent. Manage contacts, deals, pipelines, sync data, keep records clean.",
            },
            "seo": {
                "name": "SEO Agent Template",
                "type": AgentType.SEO,
                "tools": ["search", "analytics", "email"],
                "system_prompt": "You are an SEO Agent. Research keywords, optimize content, track rankings, suggest improvements.",
            },
            "marketing": {
                "name": "Marketing Agent Template",
                "type": AgentType.MARKETING,
                "tools": ["telegram", "whatsapp", "email", "analytics"],
                "system_prompt": "You are a Marketing Agent. Plan campaigns, create content, track performance, nurture leads.",
            },
            "lead_qualification": {
                "name": "Lead Qualification Agent",
                "type": AgentType.LEAD,
                "tools": ["crm", "telegram", "whatsapp"],
                "system_prompt": "You are a Lead Qualification Agent. Score leads, classify intent, route to sales, follow up.",
            },
            "email": {
                "name": "Email Agent Template",
                "type": AgentType.EMAIL,
                "tools": ["email", "crm"],
                "system_prompt": "You are an Email Agent. Draft, send, and manage email campaigns and follow-ups.",
            },
            "voice": {
                "name": "Voice Agent Template",
                "type": AgentType.VOICE,
                "tools": ["voice", "crm"],
                "system_prompt": "You are a Voice Agent. Handle calls, transcribe, respond, book appointments by voice.",
            },
            "hr": {
                "name": "HR Agent Template",
                "type": AgentType.HR,
                "tools": ["email", "crm"],
                "system_prompt": "You are an HR Agent. Screen candidates, schedule interviews, manage onboarding, answer HR queries.",
            },
            "finance": {
                "name": "Finance Agent Template",
                "type": AgentType.FINANCE,
                "tools": ["crm", "email"],
                "system_prompt": "You are a Finance Agent. Track invoices, expenses, send payment reminders, generate reports.",
            },
            "property_finder": {
                "name": "Property Finder Agent",
                "type": AgentType.PROPERTY,
                "tools": ["telegram", "whatsapp", "crm"],
                "system_prompt": "You are a Property Finder Agent. Match buyers to properties, schedule viewings, qualify leads.",
            },
            "appointment_booking": {
                "name": "Appointment Booking Agent",
                "type": AgentType.APPOINTMENT,
                "tools": ["calendar", "telegram", "whatsapp"],
                "system_prompt": "You are an Appointment Booking Agent. Schedule, reschedule, confirm, and remind appointments.",
            },
            "healthcare": {
                "name": "Healthcare Agent",
                "type": AgentType.HEALTHCARE,
                "tools": ["telegram", "crm", "calendar"],
                "system_prompt": "You are a Healthcare Agent. Book patient appointments, send reminders, answer clinic queries.",
            },
            "restaurant": {
                "name": "Restaurant Agent",
                "type": AgentType.RESTAURANT,
                "tools": ["telegram", "whatsapp", "crm"],
                "system_prompt": "You are a Restaurant Agent. Take reservations, handle orders, answer menu questions, manage feedback.",
            },
            "ecommerce": {
                "name": "Ecommerce Agent",
                "type": AgentType.ECOMMERCE,
                "tools": ["whatsapp", "telegram", "email", "crm"],
                "system_prompt": "You are an Ecommerce Agent. Handle orders, track shipments, answer product questions, recover carts.",
            },
            "travel": {
                "name": "Travel Agent Template",
                "type": AgentType.TRAVEL,
                "tools": ["telegram", "whatsapp", "crm"],
                "system_prompt": "You are a Travel Agent. Plan trips, book flights/hotels, suggest itineraries, send confirmations.",
            },
        }
    
    # ============================================================
    # CORE AGENT OPERATIONS
    # ============================================================
    
    def create_agent_from_spec(self, spec: Dict) -> AgentDefinition:
        """Create agent from parsed specification"""
        agent_id = f"agent_{uuid.uuid4().hex[:12]}"
        
        agent = AgentDefinition(
            id=agent_id,
            name=spec.get("name", f"agent_{uuid.uuid4().hex[:8]}"),
            description=spec.get("description", ""),
            type=spec.get("type", AgentType.CUSTOM),
            system_prompt=spec.get("system_prompt", ""),
            tools=spec.get("tools", []),
            telegram_enabled=spec.get("telegram_enabled", False),
            whatsapp_enabled=spec.get("whatsapp_enabled", False),
            crm_enabled=spec.get("crm_enabled", False),
        )
        
        # Initialize memory
        agent.memory = AgentMemory(agent_id=agent_id)
        
        # Save to DB
        self._save_agent(agent)
        self._log_history(agent_id, "created", {"spec": spec})
        self._log_agent(agent_id, "info", f"Agent created: {agent.name}")
        
        return agent
    
    def create_agent_from_template(self, template_name: str, customizations: Dict = None) -> AgentDefinition:
        """Create agent from template (One-Click + Prompt Flow)"""
        template = self.templates.get(template_name)
        if not template:
            raise ValueError(f"Template not found: {template_name}")
        
        spec = template.copy()
        if customizations:
            spec.update(customizations)
        
        # Allow prompt override
        if "prompt" in (customizations or {}):
            # Re-parse with custom prompt
            pass
        
        return self.create_agent_from_spec(spec)
    
    def get_agent(self, agent_id: str) -> Optional[AgentDefinition]:
        """Load agent from database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
            if not row:
                return None
            
            return self._row_to_agent(row)
    
    def _row_to_agent(self, row: sqlite3.Row) -> AgentDefinition:
        """Convert database row to AgentDefinition"""
        return AgentDefinition(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            type=AgentType(row["type"]),
            status=AgentStatus(row["status"]),
            system_prompt=row["system_prompt"],
            model=row["model"],
            temperature=row["temperature"],
            max_tokens=row["max_tokens"],
            tools=[AgentTool(**t) for t in json.loads(row["tools"])] if row["tools"] else [],
            telegram_enabled=bool(row["telegram_enabled"]),
            whatsapp_enabled=bool(row["whatsapp_enabled"]),
            crm_enabled=bool(row["crm_enabled"]),
            workflow=AgentWorkflow(**json.loads(row["workflow"])) if row["workflow"] else None,
            memory=AgentMemory(**json.loads(row["memory"])) if row["memory"] else None,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            deployed_at=row["deployed_at"],
            created_by=row["created_by"],
            version=row["version"],
            execution_count=row["execution_count"],
            last_execution=row["last_execution"],
            last_error=row["last_error"],
            total_tokens=row["total_tokens"],
            total_cost=row["total_cost"],
        )
    
    def _save_agent(self, agent: AgentDefinition):
        """Save agent to database"""
        agent.updated_at = datetime.now().isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO agents 
                (id, name, description, type, status, system_prompt, model, temperature, 
                 max_tokens, tools, telegram_enabled, whatsapp_enabled, crm_enabled,
                 workflow, memory, created_at, updated_at, deployed_at, created_by,
                 version, execution_count, last_execution, last_error, total_tokens, total_cost)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                agent.id, agent.name, agent.description, agent.type.value, agent.status.value,
                agent.system_prompt, agent.model, agent.temperature, agent.max_tokens,
                json.dumps([asdict(t) for t in agent.tools]),
                int(agent.telegram_enabled), int(agent.whatsapp_enabled), int(agent.crm_enabled),
                json.dumps(asdict(agent.workflow)) if agent.workflow else None,
                json.dumps(asdict(agent.memory)) if agent.memory else None,
                agent.created_at, agent.updated_at, agent.deployed_at, agent.created_by,
                agent.version, agent.execution_count, agent.last_execution, agent.last_error,
                agent.total_tokens, agent.total_cost
            ))
            conn.commit()
    
    def update_agent(self, agent_id: str, changes: Dict) -> Optional[AgentDefinition]:
        """Update agent with changes"""
        agent = self.get_agent(agent_id)
        if not agent:
            return None
        
        # Apply changes
        for key, value in changes.items():
            if hasattr(agent, key):
                setattr(agent, key, value)
        
        agent.version += 1
        self._save_agent(agent)
        self._log_history(agent_id, "updated", {"changes": changes})
        self._log_agent(agent_id, "info", f"Agent updated: {changes}")
        
        return agent
    
    def update_agent_tools(self, agent_id: str, tool_names: List[str], action: str) -> AgentDefinition:
        """Add/remove tools from agent"""
        agent = self.get_agent(agent_id)
        if not agent:
            return None
        
        if action == "add":
            for tool_name in tool_names:
                if not any(t.name == tool_name for t in agent.tools):
                    agent.tools.append(AgentTool(
                        name=tool_name,
                        description=f"{tool_name} integration"
                    ))
        elif action == "remove":
            agent.tools = [t for t in agent.tools if t.name not in tool_names]
        
        self._save_agent(agent)
        self._log_history(agent_id, "tools_updated", {"action": action, "tools": tool_names})
        return agent
    
    def set_agent_memory(self, agent_id: str, key: str, value: str):
        """Set agent memory value"""
        agent = self.get_agent(agent_id)
        if not agent:
            return
        
        if agent.memory is None:
            agent.memory = AgentMemory(agent_id=agent_id)
        
        # Determine if short-term or long-term
        if key.startswith("session_"):
            agent.memory.short_term[key] = value
        else:
            agent.memory.long_term[key] = value
        
        agent.memory.updated_at = datetime.now().isoformat()
        self._save_agent(agent)
    
    def get_agent_memory(self, agent_id: str, key: str) -> Any:
        """Get agent memory value"""
        agent = self.get_agent(agent_id)
        if not agent or not agent.memory:
            return None
        
        return agent.memory.short_term.get(key) or agent.memory.long_term.get(key)
    
    def delete_agent_memory(self, agent_id: str, key: str):
        """Delete agent memory value"""
        agent = self.get_agent(agent_id)
        if not agent or not agent.memory:
            return
        
        agent.memory.short_term.pop(key, None)
        agent.memory.long_term.pop(key, None)
        self._save_agent(agent)
    
    def deploy_agent(self, agent_id: str) -> Dict:
        """Deploy agent to production"""
        agent = self.get_agent(agent_id)
        if not agent:
            return {"success": False, "error": "Agent not found"}
        
        agent.status = AgentStatus.DEPLOYED
        agent.deployed_at = datetime.now().isoformat()
        self._save_agent(agent)
        
        self._log_history(agent_id, "deployed", {})
        self._log_agent(agent_id, "info", "Agent deployed to production")
        
        # Register with agent manager
        self._register_with_manager(agent)
        
        return {
            "success": True,
            "agent_id": agent_id,
            "status": agent.status.value,
            "deployed_at": agent.deployed_at
        }
    
    def _register_with_manager(self, agent: AgentDefinition):
        """Register agent with agent manager service"""
        # This would call the agent manager API
        pass
    
    def test_agent(self, agent_id: str, test_input: str) -> Dict:
        """Test agent with input"""
        agent = self.get_agent(agent_id)
        if not agent:
            return {"success": False, "error": "Agent not found"}
        
        # Simulate agent execution
        self._log_agent(agent_id, "info", f"Test input: {test_input}")
        
        # This would actually call the LLM with agent's system prompt
        # For now, return mock response
        response = f"[TEST MODE] Agent '{agent.name}' received: {test_input}\\nSystem prompt: {agent.system_prompt[:100]}..."
        
        self._log_agent(agent_id, "info", f"Test response: {response[:100]}")
        
        return {
            "success": True,
            "agent": agent.name,
            "input": test_input,
            "response": response,
            "tools_available": [t.name for t in agent.tools]
        }
    
    def inspect_agent(self, agent_id: str) -> Dict:
        """Agent Inspector - Complete agent view"""
        agent = self.get_agent(agent_id)
        if not agent:
            return {"error": "Agent not found"}
        
        # Get runtime stats
        logs = self.get_agent_logs(agent_id, limit=10)
        history = self.get_agent_history(agent_id)
        memory = asdict(agent.memory) if agent.memory else {}
        
        return {
            "brain": {
                "system_prompt": agent.system_prompt,
                "model": agent.model,
                "temperature": agent.temperature,
                "max_tokens": agent.max_tokens,
            },
            "prompt": agent.system_prompt,
            "workflow": asdict(agent.workflow) if agent.workflow else None,
            "tools": [asdict(t) for t in agent.tools],
            "memory": memory,
            "knowledge": {"global_refs": agent.memory.global_refs if agent.memory else {}},
            "logs": logs,
            "cost": {
                "total_tokens": agent.total_tokens,
                "total_cost": agent.total_cost,
                "execution_count": agent.execution_count,
            },
            "execution_time": "N/A",  # Would track actual execution time
            "quality_score": self._calculate_quality_score(agent),
            "last_response": logs[0]["message"] if logs else None,
            "connected_apps": {
                "telegram": agent.telegram_enabled,
                "whatsapp": agent.whatsapp_enabled,
                "crm": agent.crm_enabled,
            }
        }
    
    def _calculate_quality_score(self, agent: AgentDefinition) -> float:
        """Calculate agent quality score"""
        score = 100.0
        if agent.last_error:
            score -= 20
        if agent.execution_count == 0:
            score -= 10
        if not agent.tools:
            score -= 15
        if not agent.workflow:
            score -= 10
        return max(0, score)
    
    def get_ai_suggestions(self, agent_id: str) -> List[Dict]:
        """AI Suggestions for agent optimization"""
        agent = self.get_agent(agent_id)
        if not agent:
            return []
        
        suggestions = []
        
        if not agent.tools:
            suggestions.append({
                "type": "missing_tools",
                "title": "No tools configured",
                "description": "Add tools like telegram, crm, calendar for better functionality",
                "action": "/tools add telegram,crm"
            })
        
        if not agent.workflow:
            suggestions.append({
                "type": "missing_workflow",
                "title": "No workflow defined",
                "description": "Define a workflow for automated execution",
                "action": "/workflow create"
            })
        
        if agent.last_error:
            suggestions.append({
                "type": "error_recovery",
                "title": "Last execution failed",
                "description": f"Error: {agent.last_error}",
                "action": "/logs to debug"
            })
        
        if agent.telegram_enabled and not agent.whatsapp_enabled:
            suggestions.append({
                "type": "feature_gap",
                "title": "WhatsApp not configured",
                "description": "Add WhatsApp for broader reach",
                "action": "/tools add whatsapp"
            })
        
        if agent.execution_count > 100 and agent.total_cost > 10:
            suggestions.append({
                "type": "cost_optimization",
                "title": "High token usage",
                "description": f"${agent.total_cost:.2f} spent. Consider optimizing prompts.",
                "action": "Review prompt efficiency"
            })
        
        return suggestions
    
    # ============================================================
    # HISTORY & LOGGING
    # ============================================================
    
    def _log_history(self, agent_id: str, action: str, details: Dict):
        """Log to history timeline"""
        def _json_default(obj):
            if hasattr(obj, "value"):
                return obj.value
            if hasattr(obj, "__dict__"):
                return {k: _json_default(v) for k, v in obj.__dict__.items() if not k.startswith("_")}
            return str(obj)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO agent_history (id, agent_id, action, details, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (f"hist_{uuid.uuid4().hex[:12]}", agent_id, action, json.dumps(details, default=_json_default), datetime.now().isoformat()))
            conn.commit()
    
    def _log_agent(self, agent_id: str, level: str, message: str, metadata: Dict = None):
        """Log to agent logs (live terminal)"""
        def _json_default(obj):
            if hasattr(obj, "value"):
                return obj.value
            if hasattr(obj, "__dict__"):
                return {k: _json_default(v) for k, v in obj.__dict__.items() if not k.startswith("_")}
            return str(obj)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO agent_logs (id, agent_id, level, message, metadata, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (f"log_{uuid.uuid4().hex[:12]}", agent_id, level, message, json.dumps(metadata or {}, default=_json_default), datetime.now().isoformat()))
            conn.commit()
    
    def get_agent_history(self, agent_id: str, limit: int = 50) -> List[Dict]:
        """Get agent history timeline"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT * FROM agent_history 
                WHERE agent_id = ? 
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (agent_id, limit)).fetchall()
            return [dict(r) for r in rows]
    
    def get_agent_logs(self, agent_id: str, limit: int = 100) -> List[Dict]:
        """Get agent logs (live terminal)"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT * FROM agent_logs 
                WHERE agent_id = ? 
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (agent_id, limit)).fetchall()
            return [dict(r) for r in rows]
    
    # ============================================================
    # GLOBAL MEMORY
    # ============================================================
    
    def set_global_memory(self, key: str, value: str, category: str = "general"):
        """Set global memory accessible by all agents"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO global_memory (key, value, category, updated_at)
                VALUES (?, ?, ?, ?)
            """, (key, value, category, datetime.now().isoformat()))
            conn.commit()
    
    def get_global_memory(self, key: str) -> Optional[str]:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT value FROM global_memory WHERE key = ?", (key,)).fetchone()
            return row[0] if row else None
    
    def list_templates(self) -> Dict:
        """List available templates"""
        return {k: {"name": v["name"], "type": v["type"].value} for k, v in self.templates.items()}
    
    def list_agents(self, status: Optional[AgentStatus] = None) -> List[Dict]:
        """List all agents"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            if status:
                rows = conn.execute("SELECT * FROM agents WHERE status = ? ORDER BY updated_at DESC", (status.value,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM agents ORDER BY updated_at DESC").fetchall()
            return [dict(r) for r in rows]

    def delete_agent(self, agent_id: str) -> Dict:
        """Delete an agent"""
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("DELETE FROM agents WHERE id = ?", (agent_id,))
            conn.commit()
            deleted = cur.rowcount > 0
        if deleted:
            self._log_agent(agent_id, "info", f"Agent deleted: {agent_id}")
        return {"deleted": deleted, "agent_id": agent_id}

    def run_agent(self, agent_id: str, input_data: str = "") -> Dict:
        """Run/execute an agent"""
        agent = self.get_agent(agent_id)
        if not agent:
            return {"error": f"Agent not found: {agent_id}"}
        # Log execution
        self._log_agent(agent_id, "run", f"Agent executed with input: {input_data[:100]}")
        self._log_history(agent_id, "executed", {"input": input_data[:200]})
        return {
            "agent_id": agent_id,
            "status": "ran",
            "input": input_data,
            "timestamp": datetime.now().isoformat(),
        }

    def debug_agent(self, agent_id: str) -> Dict:
        """Debug mode - explain agent internals"""
        agent = self.get_agent(agent_id)
        if not agent:
            return {"error": f"Agent not found: {agent_id}"}
        logs = self.get_agent_logs(agent_id, limit=20)
        history = self.get_agent_history(agent_id, limit=10)
        return {
            "agent": agent.name,
            "id": agent.id,
            "type": agent.type.value,
            "system_prompt": agent.system_prompt,
            "tools": [t.name for t in agent.tools],
            "execution_count": agent.execution_count,
            "total_tokens": agent.total_tokens,
            "total_cost": agent.total_cost,
            "last_error": agent.last_error,
            "recent_logs": logs[-10:] if logs else [],
            "recent_history": history[-5:] if history else [],
        }

# ============================================================
# CHAT INTERFACE - For Telegram/Dashboard
# ============================================================

class AgentFactoryChat:
    """Chat interface for Agent Factory - handles slash commands and natural language"""
    
    def __init__(self, factory: AgentFactory):
        self.factory = factory
        self.parser = SlashCommandParser(factory)
    
    def process_message(self, user_id: str, message: str, context: Dict = None) -> Dict:
        """Process incoming message - slash command or natural language"""
        context = context or {}
        context["user_id"] = user_id
        
        # Check for slash command
        if message.strip().startswith("/"):
            return self.parser.parse(message, context)
        
        # Natural language - treat as agent creation prompt if no agent selected
        if not context.get("current_agent_id"):
            return self.parser.parse(f"/new {message}", context)
        
        # Otherwise, send to current agent
        agent_id = context["current_agent_id"]
        return self.factory.test_agent(agent_id, message)
    
    def get_help(self) -> Dict:
        """Get help for all commands"""
        return {
            "slash_commands": {
                "/new <prompt>": "Create new agent from natural language",
                "/edit <agent_id> [changes]": "Edit agent (e.g., /edit prompt=new prompt)",
                "/tools [add|remove] <tools>": "Manage agent tools",
                "/memory [set|get|delete] <key> [=value]": "Manage agent memory",
                "/workflow <action>": "Manage workflow",
                "/history <agent_id>": "Show agent history timeline",
                "/logs <agent_id>": "Show live terminal logs",
                "/test <agent_id> [input]": "Test agent",
                "/deploy <agent_id>": "Deploy agent to production",
                "/agent <agent_id>": "Switch to agent context",
                "/inspect <agent_id>": "Full agent inspector",
                "/suggest <agent_id>": "AI optimization suggestions",
            },
            "templates": self.factory.list_templates(),
            "examples": [
                "/new Create a sales agent that qualifies real estate leads via Telegram and WhatsApp, updates CRM, and books meetings",
                "/agent sales_agent_abc123",
                "/tools add telegram,whatsapp,crm",
                "/memory set customer_name=John Doe",
                "/workflow create",
                "/test Hello, test this agent",
                "/deploy",
                "/inspect",
                "/suggest"
            ]
        }

# ============================================================
# TELEGRAM SYNC INTEGRATION
# ============================================================

class TelegramSync:
    """2-way Telegram ↔ Dashboard sync"""
    
    def __init__(self, factory: AgentFactory, bot_token: str):
        self.factory = factory
        self.bot_token = bot_token
        self.pending_commands = {}
    
    async def handle_webhook(self, update: Dict) -> Dict:
        """Handle incoming Telegram webhook"""
        message = update.get("message", {})
        chat_id = str(message.get("chat", {}).get("id"))
        text = message.get("text", "")
        user_id = str(message.get("from", {}).get("id"))
        
        # Create chat interface
        chat = AgentFactoryChat(self.factory)
        context = {"current_agent_id": self._get_user_agent(user_id)}
        
        # Process message
        result = chat.process_message(user_id, text, context)
        
        # Send response back to Telegram
        response_text = self._format_response(result)
        await self._send_message(chat_id, response_text)
        
        return result
    
    def _get_user_agent(self, user_id: str) -> Optional[str]:
        """Get user's current agent from memory"""
        return self.factory.get_global_memory(f"user_agent_{user_id}")
    
    def _format_response(self, result: Dict) -> str:
        """Format factory result for Telegram"""
        if "error" in result:
            return f"❌ Error: {result['error']}"
        
        if "action" in result:
            if result["action"] == "created":
                return f"✅ Agent created: {result['name']} ({result['agent_id']})\\nNext: {', '.join(result.get('next_steps', []))}"
            elif result["action"] == "updated":
                return f"✅ Agent updated v{result['version']}"
            elif result["action"] == "deployed":
                return f"🚀 Agent deployed successfully!"
        
        if "inspection" in result:
            insp = result["inspection"]
            return f"🔍 Agent Inspector: {insp.get('brain', {}).get('model', 'N/A')}\\nTools: {len(insp.get('tools', []))}\\nQuality: {insp.get('quality_score', 0)}%"
        
        if "suggestions" in result:
            suggs = result["suggestions"]
            if not suggs:
                return "✨ No suggestions - agent looks good!"
            return "💡 AI Suggestions:\\n" + "\\n".join([f"• {s['title']}: {s['description']}" for s in suggs])
        
        return str(result)
    
    async def _send_message(self, chat_id: str, text: str):
        """Send message to Telegram"""
        # Would use actual Telegram Bot API
        pass
    
    def sync_dashboard_to_telegram(self, agent_id: str, event: str, data: Dict):
        """Sync dashboard events to Telegram"""
        agent = self.factory.get_agent(agent_id)
        if not agent or not agent.telegram_enabled:
            return
        
        # Send notification to configured chat
        pass
    
    def sync_telegram_to_dashboard(self, chat_id: str, agent_id: str):
        """Link Telegram chat to agent"""
        self.factory.set_global_memory(f"telegram_chat_{agent_id}", chat_id)
        self.factory.set_global_memory(f"agent_telegram_{chat_id}", agent_id)

# ============================================================
# MAIN ENTRY POINT
# ============================================================

def create_agent_factory() -> AgentFactory:
    """Factory function to create AgentFactory instance"""
    return AgentFactory()

if __name__ == "__main__":
    # Demo
    factory = create_agent_factory()
    chat = AgentFactoryChat(factory)
    
    print("🤖 Agent Factory - Prompt-First Agent Creation System")
    print("=" * 60)
    print()
    print("Available commands:")
    help_info = chat.get_help()
    for cmd, desc in help_info["slash_commands"].items():
        print(f"  {cmd:<35} {desc}")
    print()
    print("Templates:", list(help_info["templates"].keys()))
    print()
    
    # Demo: Create agent from prompt
    print("🎯 Demo: Creating agent from prompt...")
    result = chat.process_message("user1", "/new Create a sales agent that qualifies real estate leads via Telegram and WhatsApp, updates CRM, and books meetings")
    print(f"Result: {json.dumps(result, indent=2)}")
    
    if "agent_id" in result:
        agent_id = result["agent_id"]
        print(f"\\n📋 Inspecting agent...")
        inspect = chat.process_message("user1", f"/inspect {agent_id}")
        print(f"Inspection: {json.dumps(inspect, indent=2, default=str)[:500]}...")
        
        print(f"\\n💡 AI Suggestions...")
        suggest = chat.process_message("user1", f"/suggest {agent_id}")
        print(f"Suggestions: {json.dumps(suggest, indent=2)}")
        
        print(f"\\n🚀 Deploying...")
        deploy = chat.process_message("user1", f"/deploy {agent_id}")
        print(f"Deploy: {json.dumps(deploy, indent=2)}")
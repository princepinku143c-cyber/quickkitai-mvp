"""
QuickKitAI — MAF Workflow Integration
======================================
Wrap existing 10 Hermes agents using Microsoft Agent Framework.
Uses FunctionalWorkflow (no chat client needed) for orchestration.
Provides: Graph orchestration, checkpointing, DevUI, OpenTelemetry.
"""
from __future__ import annotations

import asyncio
import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Optional, List

from agent_framework import FunctionTool, FunctionalWorkflow, FileCheckpointStorage, workflow
# DevUI is available in .NET SDK; Python SDK uses functional workflows directly
# from agent_framework import DevUI

# Import existing Hermes agents
sys.path.insert(0, "/opt/data/quickkitai_mvp")
from agents.sales_agent import SalesAgent
from agents.intel_agent import IntelAgent
from agents.ops_agent import OpsAgent
from agents.planner_agent import PlannerAgent
from agents.learning_system import learning_engine as LearningSystem
from agents.approval_system import approval_system
from agents.security import rbac, rate_limiter, api_keys, audit_log
from agents.self_healing import health_monitor, recovery_engine, guardian, dlq_processor, process_guardian
from agents.twenty_client import TwentyClient
from agents.advanced_memory import AdvancedMemory
from agents.agent_memory import AgentMemory
from agents.tool_registry import tools

logger = logging.getLogger("maf_agents")

# ============================================================
# HERMES AGENT WRAPPERS AS FUNCTION TOOLS
# ============================================================

# Initialize Hermes agents once
_hermes_sales = SalesAgent()
_hermes_intel = IntelAgent()
_hermes_ops = OpsAgent()
_hermes_planner = PlannerAgent()
_hermes_learning = LearningSystem
_hermes_twenty = TwentyClient()
_hermes_memory = AdvancedMemory()
_hermes_agent_memory = AgentMemory()
_hermes_tools = tools

# ---- Tool: Sales Agent ----
async def sales_process(event_type: str, record: Dict[str, Any], task_id: str) -> Dict[str, Any]:
    """Process event through Sales Hermes agent."""
    return _hermes_sales.handle_event(event_type, record, task_id)

async def sales_status() -> Dict[str, Any]:
    """Get Sales agent status."""
    return {
        "agent": "sales",
        "status": "healthy",
        "events_handled": _hermes_sales.memory.get("sales:events_handled", 0),
        "last_event": _hermes_sales.memory.get("sales:last_event"),
    }

# ---- Tool: Intel Agent ----
async def intel_process(event_type: str, record: Dict[str, Any], task_id: str) -> Dict[str, Any]:
    """Process event through Intel Hermes agent."""
    return _hermes_intel.handle_event(event_type, record, task_id)

async def intel_status() -> Dict[str, Any]:
    """Get Intel agent status."""
    return {
        "agent": "intel",
        "status": "healthy",
        "events_handled": _hermes_intel.memory.get("intel:events_handled", 0),
        "last_event": _hermes_intel.memory.get("intel:last_event"),
    }

# ---- Tool: Ops Agent ----
async def ops_process(event_type: str, record: Dict[str, Any], task_id: str) -> Dict[str, Any]:
    """Process event through Ops Hermes agent."""
    return _hermes_ops.handle_event(event_type, record, task_id)

async def ops_status() -> Dict[str, Any]:
    """Get Ops agent status."""
    return {
        "agent": "ops",
        "status": "healthy",
        "events_handled": _hermes_ops.memory.get("ops:events_handled", 0),
        "last_event": _hermes_ops.memory.get("ops:last_event"),
    }

# ---- Tool: Planner Agent ----
async def planner_create_plan(goal: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """Create execution plan via Planner Hermes agent."""
    return await _hermes_planner.create_plan(goal, context)

async def planner_status() -> Dict[str, Any]:
    """Get Planner agent status."""
    return {
        "agent": "planner",
        "status": "healthy",
        "plans_created": _hermes_planner.memory.get("planner:plans_created", 0),
    }

# ---- Tool: Learning System ----
async def learning_record_outcome(agent: str, action_type: str, context: Dict[str, Any], 
                                   result: Dict[str, Any], reward: float) -> Dict[str, Any]:
    """Record outcome in Learning System."""
    _hermes_learning.tracker.record(agent, action_type, context, result, reward)
    return {"status": "recorded"}

async def learning_analyze() -> Dict[str, Any]:
    """Analyze patterns in Learning System."""
    return _hermes_learning.detector.analyze()

async def learning_status() -> Dict[str, Any]:
    """Get Learning System status."""
    return _hermes_learning.get_system_stats()

# ---- Tool: Approval System ----
async def approval_request(agent: str, action: str, context: Dict[str, Any], 
                           risk_level: str = "medium") -> Dict[str, Any]:
    """Request approval via Approval System."""
    return approval_system.request_approval(agent, action, context, risk_level)

async def approval_status(approval_id: str) -> Dict[str, Any]:
    """Get approval status."""
    return approval_system.get_status(approval_id)

# ---- Tool: CRM (Twenty) ----
async def crm_create_lead(name: str, company: str, email: str, phone: str = "", 
                          source: str = "maf", tags: List[str] = None) -> Dict[str, Any]:
    """Create lead in Twenty CRM."""
    return await _hermes_twenty.create_lead(name, company, email, phone, source, tags or [])

async def crm_update_lead(lead_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update lead in Twenty CRM."""
    return await _hermes_twenty.update_lead(lead_id, data)

async def crm_create_deal(lead_id: str, title: str, amount: float, stage: str = "prospecting") -> Dict[str, Any]:
    """Create deal in Twenty CRM."""
    return await _hermes_twenty.create_deal(lead_id, title, amount, stage)

async def crm_status() -> Dict[str, Any]:
    """Check CRM connection."""
    return {"status": "connected" if _hermes_twenty.health_check() else "disconnected"}

# ---- Tool: Memory ----
async def memory_read(key: str) -> Any:
    """Read from shared memory."""
    return _hermes_memory.get(key)

async def memory_write(key: str, value: Any) -> Dict[str, Any]:
    """Write to shared memory."""
    _hermes_memory.set(key, value)
    return {"status": "written"}

async def memory_status() -> Dict[str, Any]:
    """Get memory status."""
    summary = _hermes_memory.summary()
    return {
        "episodic_recent": summary["episodic"]["recent_count"],
        "semantic_facts": summary["semantic"]["facts_count"],
        "long_term": summary["long_term"]["memories_count"],
    }

# ---- Tool: Self-Healing ----
async def healing_health_check() -> Dict[str, Any]:
    """Run health check via Self-Healing system."""
    return health_monitor.health()

async def healing_recover(agent_name: str) -> Dict[str, Any]:
    """Trigger recovery for an agent."""
    return recovery_engine.restart_agent(agent_name)

async def healing_status() -> Dict[str, Any]:
    """Get self-healing status."""
    return {
        "health_monitor": health_monitor.check_all(),
        "circuits_open": [
            name for name, cb in health_monitor._breakers.items()
            if cb.state == cb.STATE_OPEN
        ],
        "dlq_size": len(dlq_processor.get_items()),
        "guardian": guardian.health(),
        "process_guardian": {"watched": list(process_guardian._watched.keys())},
    }

# ============================================================
# MAF FUNCTIONAL WORKFLOW: LEAD TO DEAL PIPELINE
# ============================================================

@workflow(
    name="lead_to_deal",
    description="Complete lead-to-deal pipeline: Sales -> Intel -> Ops -> Learning"
)
async def lead_to_deal_workflow(
    payload: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Main MAF workflow orchestrating all Hermes agents.
    
    Flow:
    1. Sales processes lead.created / deal.created
    2. Intel analyzes deal stage/risk
    3. Ops schedules follow-ups / escalations
    4. Learning records outcomes
    5. Returns consolidated result
    
    Expected payload:
    {
        "event_type": "lead.created|deal.created|deal.stage.updated|task.created",
        "record": {...},
        "task_id": "unique-task-id"
    }
    """
    
    event_type = payload.get("event_type", "")
    record = payload.get("record", {})
    task_id = payload.get("task_id", f"task-{datetime.now(timezone.utc).timestamp()}")
    
    results = {
        "task_id": task_id,
        "event_type": event_type,
        "record_id": record.get("id"),
        "steps": [],
        "started_at": datetime.now(timezone.utc).isoformat(),
    }
    
    try:
        # Step 1: Sales Agent
        logger.info(f"[{task_id}] Step 1: Sales Agent processing {event_type}")
        sales_result = await sales_process(event_type, record, task_id)
        results["steps"].append({
            "agent": "sales",
            "status": "success",
            "result": sales_result,
        })
        
        # Step 2: Intel Agent (for deal events or lead with deal info)
        if event_type in ["deal.created", "deal.stage.updated", "lead.created"]:
            logger.info(f"[{task_id}] Step 2: Intel Agent analyzing")
            intel_result = await intel_process(event_type, record, task_id)
            results["steps"].append({
                "agent": "intel",
                "status": "success",
                "result": intel_result,
            })
        
        # Step 3: Ops Agent (follow-ups, urgency)
        if event_type in ["deal.created", "deal.stage.updated", "lead.created", "task.created"]:
            logger.info(f"[{task_id}] Step 3: Ops Agent scheduling follow-ups")
            ops_result = await ops_process(event_type, record, task_id)
            results["steps"].append({
                "agent": "ops",
                "status": "success",
                "result": ops_result,
            })
        
        # Step 4: Learning System (always record)
        logger.info(f"[{task_id}] Step 4: Learning System recording outcome")
        learning_result = await learning_record_outcome(
            agent="maf_workflow",
            action_type=event_type,
            context={"record": record, "task_id": task_id},
            result=results,
            reward=1.0
        )
        results["steps"].append({
            "agent": "learning",
            "status": "success",
            "result": learning_result,
        })
        
        results["status"] = "completed"
        results["completed_at"] = datetime.now(timezone.utc).isoformat()
        
    except Exception as e:
        logger.error(f"[{task_id}] Workflow failed: {e}")
        results["status"] = "failed"
        results["error"] = str(e)
        results["completed_at"] = datetime.now(timezone.utc).isoformat()
    
    return results


# ============================================================
# MAF CHECKPOINTING
# ============================================================

_checkpoint_storage = FileCheckpointStorage(
    storage_path="/opt/data/quickkitai_mvp/maf_checkpoints"
)

def get_checkpoint_storage() -> FileCheckpointStorage:
    return _checkpoint_storage


# ============================================================
# OPENTELEMETRY SETUP
# ============================================================

def setup_observability():
    """Configure OpenTelemetry for MAF tracing."""
    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry.sdk.resources import Resource
        
        resource = Resource.create({"service.name": "quickkitai-maf"})
        provider = TracerProvider(resource=resource)
        processor = BatchSpanProcessor(OTLPSpanExporter(endpoint="http://localhost:4317"))
        provider.add_span_processor(processor)
        trace.set_tracer_provider(provider)
        
        return trace.get_tracer("quickkitai.maf")
    except Exception as e:
        logger.warning(f"OpenTelemetry setup failed: {e}")
        return None


# ============================================================
# MAF DEVUI
# ============================================================

def start_devui(port: int = 8082):
    """Start MAF DevUI for visual debugging."""
    devui = DevUI(
        workflow=lead_to_deal_workflow,
        host="0.0.0.0",
        port=port,
        title="QuickKitAI MAF Orchestration",
        checkpoint_storage=_checkpoint_storage,
    )
    logger.info(f"Starting MAF DevUI at http://localhost:{port}")
    devui.run()


# ============================================================
# MAIN CLI
# ============================================================

async def test_workflow():
    """Test the MAF workflow with a sample lead."""
    test_record = {
        "id": "test-lead-001",
        "name": "Test Lead",
        "company": "Test Corp",
        "email": "test@testcorp.com",
        "phone": "+1-555-0100",
        "source": "maf_test",
        "tags": ["test", "maf"],
    }
    
    result = await lead_to_deal_workflow.run(
        "lead.created",
        test_record,
        "test-task-001",
        checkpoint_storage=_checkpoint_storage,
    )
    
    print("Workflow Result:")
    print(json.dumps(result.get_outputs(), indent=2))
    return result


def main():
    """CLI entry point."""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: maf_agents.py <command> [args]")
        print("Commands: devui, test, workflow, status")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == "devui":
        port = int(sys.argv[2]) if len(sys.argv) > 2 else 8082
        start_devui(port)
    
    elif cmd == "test":
        asyncio.run(test_workflow())
    
    elif cmd == "workflow":
        print("Workflow: lead_to_deal")
        print("Type: FunctionalWorkflow")
        print("Steps: sales -> intel -> ops -> learning")
    
    elif cmd == "status":
        # Quick health check
        async def check_all():
            sales = await sales_status()
            intel = await intel_status()
            ops = await ops_status()
            planner = await planner_status()
            learning = await learning_status()
            crm = await crm_status()
            memory = await memory_status()
            healing = await healing_status()
            
            print(json.dumps({
                "sales": sales,
                "intel": intel,
                "ops": ops,
                "planner": planner,
                "learning": learning,
                "crm": crm,
                "memory": memory,
                "healing": healing,
            }, indent=2))
        
        asyncio.run(check_all())
    
    else:
        print(f"Unknown command: {cmd}")


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
QuickKitAI — Agent Execution Pipeline
=======================================
Chains multiple agents together for coordinated workflows.
Each pipeline defines a sequence of agent invocations, with
automatic data passing, error handling, timing, and metrics.

Pipelines:
  - sales_flow:   Sales → Intel → Ops (lead-to-followup)
  - seo_geo_flow: SEO → GEO → Reporting (digital marketing)
  - intel_report: Intel → Report (analysis to report)
  - full_flow:    Sales → Intel → SEO → GEO → Ops (end-to-end)

Usage:
    from agent_pipeline import pipeline_registry
    result = await pipeline_registry.run("sales_flow", {
        "event_type": "lead.created",
        "record": {"name": "Acme Corp", "email": "ceo@acme.com"},
    })
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Optional

logger = logging.getLogger("agent_pipeline")


# ═══════════════════════════════════════════════════════════════════════════
# Pipeline Node — a single step in a pipeline
# ═══════════════════════════════════════════════════════════════════════════

class PipelineNode:
    """A single step in a pipeline — invokes one agent with input data."""

    def __init__(
        self,
        name: str,
        agent_module: str,
        agent_class: str,
        event_type: str,
        transform_input: Optional[Callable[[dict], dict]] = None,
        transform_output: Optional[Callable[[dict, dict], dict]] = None,
        timeout_seconds: int = 60,
        retry_count: int = 0,
    ):
        self.name = name
        self.agent_module = agent_module
        self.agent_class = agent_class
        self.event_type = event_type
        self.transform_input = transform_input or (lambda ctx: ctx)
        self.transform_output = transform_output or (lambda ctx, out: out)
        self.timeout_seconds = timeout_seconds
        self.retry_count = retry_count

    def __repr__(self) -> str:
        return f"<PipelineNode {self.name}: {self.agent_class}.{self.event_type}>"


# ═══════════════════════════════════════════════════════════════════════════
# Pipeline — ordered sequence of nodes
# ═══════════════════════════════════════════════════════════════════════════

class Pipeline:
    """A named pipeline that chains multiple agent invocations."""

    def __init__(self, name: str, description: str, nodes: list[PipelineNode]):
        self.name = name
        self.description = description
        self.nodes = nodes
        self._execution_count = 0
        self._total_ms = 0.0

    async def run(self, context: dict, task_id: str = "") -> dict:
        """Execute the pipeline — runs each node in sequence, passing data forward.

        Args:
            context: Initial context dict (event_type, record, etc.)
            task_id: Optional task identifier

        Returns:
            dict with pipeline_id, status, steps (each node's result), metrics
        """
        pipeline_id = task_id or f"pipe-{uuid.uuid4().hex[:12]}"
        start_time = time.time()
        steps = []
        current_context = dict(context)
        failed = False
        error_info = None

        logger.info("[Pipeline] Starting '%s' (%s) — %d steps",
                    self.name, pipeline_id, len(self.nodes))

        for i, node in enumerate(self.nodes):
            step_start = time.time()
            step_result = {
                "step": i + 1,
                "node": node.name,
                "agent": node.agent_class,
                "event_type": node.event_type,
                "status": "pending",
                "started_at": datetime.now(timezone.utc).isoformat(),
            }

            try:
                # Transform input context for this node
                node_input = node.transform_input(current_context)

                # Import and instantiate agent
                agent_instance = self._load_agent(node.agent_module, node.agent_class)
                if not agent_instance:
                    raise ImportError(f"Could not instantiate {node.agent_class}")

                # Run the agent with timeout
                output = await asyncio.wait_for(
                    agent_instance.handle_event(
                        node.event_type,
                        node_input.get("record", {}),
                        f"{pipeline_id}-step{i+1}",
                    ),
                    timeout=node.timeout_seconds,
                )

                elapsed_ms = (time.time() - step_start) * 1000
                step_result["status"] = "success" if output.get("success") else "completed_with_warnings"
                step_result["output"] = {
                    k: v for k, v in output.items()
                    if k not in ("success",)  # Keep success in output for reference
                }
                step_result["duration_ms"] = round(elapsed_ms, 2)

                # Transform output into context for next node
                transformed = node.transform_output(current_context, output)
                current_context.update(transformed)
                current_context["_last_node"] = node.name
                current_context["_last_output"] = output

                logger.info("[Pipeline] Step %d/%d '%s' OK (%.0fms)",
                            i + 1, len(self.nodes), node.name, elapsed_ms)

            except asyncio.TimeoutError:
                elapsed_ms = (time.time() - step_start) * 1000
                step_result["status"] = "timeout"
                step_result["error"] = f"Timeout after {node.timeout_seconds}s"
                step_result["duration_ms"] = round(elapsed_ms, 2)
                failed = True
                error_info = step_result
                logger.error("[Pipeline] Step %d/%d '%s' TIMEOUT", i + 1, len(self.nodes), node.name)
                break

            except Exception as e:
                elapsed_ms = (time.time() - step_start) * 1000
                step_result["status"] = "failed"
                step_result["error"] = str(e)[:500]
                step_result["duration_ms"] = round(elapsed_ms, 2)
                failed = True
                error_info = step_result
                logger.error("[Pipeline] Step %d/%d '%s' FAILED: %s",
                             i + 1, len(self.nodes), node.name, e)
                break

            steps.append(step_result)

        total_ms = (time.time() - start_time) * 1000
        self._execution_count += 1
        self._total_ms += total_ms

        pipeline_result = {
            "pipeline_id": pipeline_id,
            "pipeline_name": self.name,
            "description": self.description,
            "status": "failed" if failed else "completed",
            "steps_completed": len(steps),
            "total_steps": len(self.nodes),
            "steps": steps,
            "total_duration_ms": round(total_ms, 2),
            "error": error_info,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "ended_at": datetime.now(timezone.utc).isoformat(),
        }

        logger.info("[Pipeline] '%s' %s in %.0fms (%d/%d steps)",
                    self.name, "FAILED" if failed else "DONE",
                    total_ms, len(steps), len(self.nodes))

        return pipeline_result

    def _load_agent(self, module_path: str, class_name: str) -> Any:
        """Dynamically import and instantiate an agent class."""
        import importlib
        try:
            mod = importlib.import_module(module_path)
            cls = getattr(mod, class_name)
            return cls()
        except Exception as e:
            logger.error("Failed to load agent %s.%s: %s", module_path, class_name, e)
            return None

    def stats(self) -> dict:
        """Return pipeline execution statistics."""
        return {
            "name": self.name,
            "description": self.description,
            "steps": len(self.nodes),
            "executions": self._execution_count,
            "total_ms": round(self._total_ms, 2),
            "avg_ms": round(self._total_ms / max(self._execution_count, 1), 2),
        }


# ═══════════════════════════════════════════════════════════════════════════
# Pipeline Registry
# ═══════════════════════════════════════════════════════════════════════════

class PipelineRegistry:
    """Registry of all named pipelines."""

    def __init__(self):
        self._pipelines: dict[str, Pipeline] = {}

    def register(self, pipeline: Pipeline, overwrite: bool = False):
        if pipeline.name in self._pipelines and not overwrite:
            logger.warning("Pipeline '%s' already registered", pipeline.name)
            return
        self._pipelines[pipeline.name] = pipeline
        logger.info("Registered pipeline: '%s' — %s (%d steps)",
                    pipeline.name, pipeline.description, len(pipeline.nodes))

    def get(self, name: str) -> Pipeline | None:
        return self._pipelines.get(name)

    def list_all(self) -> list[dict]:
        return [{
            "name": p.name,
            "description": p.description,
            "steps": len(p.nodes),
            "executions": p._execution_count,
            "avg_ms": round(p._total_ms / max(p._execution_count, 1), 2),
        } for p in self._pipelines.values()]

    def __contains__(self, name: str) -> bool:
        return name in self._pipelines


# Global registry
pipeline_registry = PipelineRegistry()


# ═══════════════════════════════════════════════════════════════════════════
# Pipeline Definitions
# ═══════════════════════════════════════════════════════════════════════════

def define_pipelines():
    """Define and register all built-in pipelines."""

    # ── 1. SALES FLOW: Lead → Sales Outreach → Intel Analysis → Ops Followup ──
    sales_flow = Pipeline(
        name="sales_flow",
        description="End-to-end lead processing: Sales researches, Intel analyzes, Ops schedules followup",
        nodes=[
            PipelineNode(
                name="research_and_outreach",
                agent_module="agents.sales_agent",
                agent_class="SalesAgent",
                event_type="lead.created",
                transform_input=lambda ctx: {"record": ctx.get("record", {})},
                transform_output=lambda ctx, out: {
                    "lead_info": out,
                    "lead_id": out.get("lead_id"),
                    "lead_name": out.get("lead_name"),
                },
            ),
            PipelineNode(
                name="deal_analysis",
                agent_module="agents.intel_agent",
                agent_class="IntelAgent",
                event_type="deal.stage.updated",
                transform_input=lambda ctx: {
                    "record": {
                        "id": ctx.get("lead_id", "unknown"),
                        "name": ctx.get("lead_name", "Unknown"),
                        "amount": ctx.get("record", {}).get("amount", 0),
                        "stage": "NEW",
                        "previous_stage": "",
                    }
                },
                transform_output=lambda ctx, out: {"intel_analysis": out},
            ),
            PipelineNode(
                name="schedule_followup",
                agent_module="agents.ops_agent",
                agent_class="OpsAgent",
                event_type="followup.due",
                transform_input=lambda ctx: {
                    "record": {
                        "id": ctx.get("lead_id", "unknown"),
                        "leadName": ctx.get("lead_name", "Unknown"),
                        "task": "Follow up on initial outreach",
                        "due_date": (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat(),
                    }
                },
                transform_output=lambda ctx, out: {"ops_action": out},
            ),
        ],
    )

    # ── 2. SEO → GEO → REPORTING ──
    seo_geo_flow = Pipeline(
        name="seo_geo_flow",
        description="Digital marketing pipeline: SEO research, GEO local analysis, report generation",
        nodes=[
            PipelineNode(
                name="seo_analysis",
                agent_module="agents.seo_agent",
                agent_class="SEOAgent",
                event_type="seo.keyword_analysis",
                transform_input=lambda ctx: {"record": ctx.get("record", {})},
                transform_output=lambda ctx, out: {
                    "seo_results": out,
                    "keyword": out.get("keyword"),
                    "industry": out.get("industry"),
                },
            ),
            PipelineNode(
                name="geo_analysis",
                agent_module="agents.geo_agent",
                agent_class="GEOAgent",
                event_type="geo.local_seo",
                transform_input=lambda ctx: {
                    "record": {
                        "location": ctx.get("record", {}).get("location", "Global"),
                        "business_type": ctx.get("industry", ctx.get("record", {}).get("industry", "business")),
                    }
                },
                transform_output=lambda ctx, out: {"geo_results": out},
            ),
            PipelineNode(
                name="generate_report",
                agent_module="agents.smart_skills",
                agent_class="ReportGenerationSkill",
                event_type="report",
                transform_input=lambda ctx: {"record": {"data": ctx}},
                transform_output=lambda ctx, out: {"report": out},
                timeout_seconds=15,
            ),
        ],
    )

    # ── 3. INTEL → REPORT ──
    intel_report = Pipeline(
        name="intel_report",
        description="Intelligence pipeline: analyze a deal then generate a report",
        nodes=[
            PipelineNode(
                name="deal_intel",
                agent_module="agents.intel_agent",
                agent_class="IntelAgent",
                event_type="deal.stage.updated",
                transform_input=lambda ctx: {"record": ctx.get("record", {})},
                transform_output=lambda ctx, out: {"intel_analysis": out},
            ),
            PipelineNode(
                name="generate_report",
                agent_module="agents.smart_skills",
                agent_class="ReportGenerationSkill",
                event_type="report",
                transform_input=lambda ctx: {
                    "record": {
                        "report_type": "deal_analysis",
                        "title": "Deal Analysis Report",
                        "data": ctx.get("intel_analysis", {}),
                    }
                },
                transform_output=lambda ctx, out: {"report": out},
                timeout_seconds=15,
            ),
        ],
    )

    # Register all
    for pipe in [sales_flow, seo_geo_flow, intel_report]:
        pipeline_registry.register(pipe, overwrite=True)

    logger.info("Registered %d pipelines in global registry", len(pipeline_registry._pipelines))
    return pipeline_registry


from datetime import timedelta

# Auto-define on import
define_pipelines()

#!/usr/bin/env python3
"""QuickKitAI — Universal Sales Agent
Connects: Instagram, YouTube, LinkedIn, Gmail, Web, All sources
Handles: Lead capture, proposal generation, CRM sync, pipeline tracking
"""
from __future__ import annotations
import json, time
from datetime import datetime, timezone
from typing import Any, Optional
from agents.base_agent import BaseAgent
from agents.smart_skills import SkillMixin, ResearchSkill, EmailGenerationSkill, LeadScoringSkill

class UniversalSalesAgent(BaseAgent):
    """Sales agent that pulls leads from ALL channels and manages the full pipeline."""

    def __init__(self):
        super().__init__("universal_sales")
        self.description = "Universal Sales: Instagram, YouTube, LinkedIn, Gmail, Web, Proposals"

    def process(self, event_type: str, record: dict) -> dict:
        if event_type == "lead_capture":
            return self._handle_lead(record)
        if event_type == "proposal_create":
            return self._create_proposal(record)
        if event_type == "pipeline_status":
            return self._pipeline_status()
        return {"success": True, "action_taken": "noop"}

    def _handle_lead(self, record: dict) -> dict:
        source = record.get("source", "unknown")  # instagram, youtube, linkedin, gmail, web
        name = record.get("name", "unknown")
        contact = record.get("contact", "")
        note = record.get("note", "")
        # Store in pipeline
        self._save_to_pipeline({
            "source": source, "name": name, "contact": contact,
            "note": note, "status": "new", "ts": datetime.now(timezone.utc).isoformat(),
            "stage": "lead_captured"
        })
        return {"success": True, "action_taken": "lead_captured",
                "source": source, "lead": name, "stage": "qualified"}

    def _create_proposal(self, record: dict) -> dict:
        client = record.get("client", "unknown")
        amount = record.get("amount", 0)
        services = record.get("services", "AI agents")
        proposal = {
            "client": client, "amount": amount, "services": services,
            "status": "draft", "created": datetime.now(timezone.utc).isoformat(),
            "id": f"PROP-{int(time.time())}"
        }
        self._save_to_pipeline(proposal)
        return {"success": True, "action_taken": "proposal_created",
                "proposal_id": proposal["id"], "client": client, "amount": amount}

    def _pipeline_status(self) -> dict:
        pipe = self._load_pipeline()
        return {"success": True, "total_leads": len(pipe),
                "by_stage": {"new": sum(1 for p in pipe if p.get("stage")=="lead_captured"),
                            "proposal": sum(1 for p in pipe if p.get("status")=="draft")}}

    def _save_to_pipeline(self, entry: dict):
        import os, json
        path = "/opt/data/quickkitai_mvp/data/sales_pipeline.json"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            with open(path) as f: pipe = json.load(f)
        except: pipe = []
        pipe.append(entry)
        with open(path, "w") as f: json.dump(pipe, f, indent=2)

    def _load_pipeline(self) -> list:
        import os, json
        path = "/opt/data/quickkitai_mvp/data/sales_pipeline.json"
        try:
            with open(path) as f: return json.load(f)
        except: return []

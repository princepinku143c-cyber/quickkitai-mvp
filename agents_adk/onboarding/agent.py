"""
Client Onboarding Agent — Google ADK
Handles: Intake processing, CRM setup, contracts, kickoff scheduling, workspace creation
"""
from google.adk import Agent
from google.adk.tools import FunctionTool
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json

# Tool functions
def process_intake_form(form_data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and process client intake form"""
    required = ["company_name", "contact_email", "contact_name", "services_needed", 
                "budget_range", "timeline", "current_challenges"]
    missing = [f for f in required if f not in form_data or not form_data[f]]
    
    services_map = {
        "youtube": "YouTube Automation",
        "seo": "SEO/AEO Rank Tracking",
        "content": "Content Production",
        "full": "Full Agency Management"
    }
    
    return {
        "valid": len(missing) == 0,
        "missing_fields": missing,
        "lead_score": 90 if len(missing) == 0 else 40,
        "services_requested": [services_map.get(s, s) for s in form_data.get("services_needed", [])],
        "budget_tier": "enterprise" if form_data.get("budget_range") in ["$25k-$50k", "$50k+"] else "growth",
        "priority": "high" if form_data.get("budget_range") in ["$25k-$50k", "$50k+"] else "medium",
        "processed_at": datetime.now().isoformat()
    }

def create_crm_contact(data: Dict[str, Any]) -> Dict[str, Any]:
    """Create contact in Twenty CRM"""
    contact_id = f"crm_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    return {
        "contact_id": contact_id,
        "status": "created",
        "data": data,
        "workspace": "quickkit"
    }

def create_crm_deal(contact_id: str, services: List[str], value: int) -> Dict[str, Any]:
    """Create deal in Twenty CRM"""
    deal_id = f"deal_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    return {
        "deal_id": deal_id,
        "contact_id": contact_id,
        "status": "created",
        "stage": "qualification",
        "pipeline": "agency_services",
        "value": value,
        "services": services,
        "expected_close": (datetime.now() + timedelta(days=30)).isoformat()
    }

def send_email(to: str, subject: str, body: str, template: str = None,
               attachments: List[str] = None) -> Dict[str, Any]:
    """Send email via SendGrid"""
    return {
        "message_id": f"sg_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "status": "sent",
        "to": to,
        "subject": subject,
        "template_used": template
    }

def schedule_meeting(title: str, attendees: List[str], start_time: str,
                     duration_min: int = 60, description: str = "") -> Dict[str, Any]:
    """Schedule meeting via Cal.com/Google Calendar"""
    end_time = (datetime.fromisoformat(start_time) + timedelta(minutes=duration_min)).isoformat()
    return {
        "event_id": f"cal_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "status": "scheduled",
        "title": title,
        "start": start_time,
        "end": end_time,
        "attendees": attendees,
        "meeting_url": "https://cal.com/quickkitai/kickoff",
        "description": description
    }

def generate_proposal(client_name: str, services: List[str], pricing: Dict,
                      timeline: str) -> Dict[str, Any]:
    """Generate service proposal/contract"""
    proposal_id = f"prop_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    return {
        "proposal_id": proposal_id,
        "client": client_name,
        "services": services,
        "pricing": pricing,
        "timeline": timeline,
        "status": "draft",
        "pdf_url": f"https://storage.quickkitai.com/proposals/{proposal_id}.pdf",
        "valid_until": (datetime.now() + timedelta(days=14)).isoformat()
    }

def create_workspace(client_id: str, services: List[str]) -> Dict[str, Any]:
    """Create project workspace (Notion, Linear, Slack)"""
    return {
        "workspace_id": f"ws_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "client_id": client_id,
        "notion": f"https://notion.so/quickkitai/client-{client_id}",
        "linear": f"https://linear.app/quickkitai/project/CLIENT-{client_id}",
        "slack": f"#client-{client_id}",
        "drive_folder": f"https://drive.google.com/drive/folders/client-{client_id}",
        "services": services,
        "created_at": datetime.now().isoformat()
    }

# Create tools
intake_tool = FunctionTool(func=process_intake_form)
crm_contact_tool = FunctionTool(func=create_crm_contact)
crm_deal_tool = FunctionTool(func=create_crm_deal)
email_tool = FunctionTool(func=send_email)
meeting_tool = FunctionTool(func=schedule_meeting)
proposal_tool = FunctionTool(func=generate_proposal)
workspace_tool = FunctionTool(func=create_workspace)

# Onboarding Agent
onboarding_agent = Agent(
    name="client_onboarding",
    model="deepseek-chat",
    instruction="""
You are the Client Onboarding Agent for QuickKitAI agency.

RESPONSIBILITIES:
1. Process intake forms and qualify leads
2. Create CRM records (contacts + deals) in Twenty CRM
3. Generate and send proposals/contracts
4. Schedule kickoff meetings
5. Set up project workspaces (Notion, Linear, Slack, Drive)
6. Send welcome sequences and next steps

WORKFLOW:
1. Receive intake form → process_intake_form
2. If valid: create_crm_contact → create_crm_deal
3. Generate proposal → generate_proposal
4. Send proposal email → send_email (template: proposal)
5. Schedule kickoff → schedule_meeting (Cal.com link)
6. Create workspace → create_workspace
7. Send welcome email with credentials → send_email (template: welcome)

SERVICE TIERS:
- YouTube Automation: $2,500/mo (4 videos + optimization)
- SEO/AEO Tracking: $1,500/mo (50 keywords + AI Overview)
- Content Production: $500/video or $1,000/article
- Full Management: $8,000/mo (all above + strategy)

OUTPUT: JSON with status, created_resources, client_communications, next_actions.
""",
    tools=[intake_tool, crm_contact_tool, crm_deal_tool, email_tool,
           meeting_tool, proposal_tool, workspace_tool]
)

if __name__ == "__main__":
    print("Onboarding Agent initialized:", onboarding_agent.name)
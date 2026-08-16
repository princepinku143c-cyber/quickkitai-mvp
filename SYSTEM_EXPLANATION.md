QuickKitAI — SYSTEM EXPLANATION (Text + Prompt, No Video)
==========================================================
Generated: 2026-07-27 | Owner: Prince Pinku

═══════════════════════════════════════════════════
PART 1: FILE-BY-FILE — HAR FILE KYA KARTI HAI
═══════════════════════════════════════════════════

📁 /opt/data/quickkitai_mvp/

1. agent_manager.py  (PORT 8087)
   - Sab agents ka "control room"
   - API deta hai: /api/agents (list), /start, /stop, /health, /metrics
   - Jab tu "sales agent start karo" bolta hai → ye file agent ko run karti hai
   - Prometheus metrics bhi yahan se aati hai (monitoring)

2. agents/base_agent.py
   - Har agent ki "parent class" (template)
   - Isme common cheezein hain: retry logic, CRM access, memory, monitoring
   - Naya agent banayega to isse inherit karega: class SalesAgent(BaseAgent)

3. agents/swarm_coordinator.py
   - MAIN coordinator (main hoon)
   - Goal sunta hai → plan banata hai → agents ko route karta hai
   - Ye hi tujhe reply deta hai

4. agents/sales_agent.py, intel_agent.py, seo_agent.py, geo_agent.py,
   ops_agent.py, planner_agent.py
   - Har ek alag kaam ka agent (code level pe)
   - sales = leads, intel = research, seo = ranking, etc.

5. agents/smart_skills.py  (59KB — SABSE BADI)
   - "Reusable tools" ka collection
   - 8 skills: Research, Email, SEO, GEO, DataAnalysis, LeadScore, Content, Report
   - Koi bhi agent inhe use kar sakta hai (repeated code na likhna pade)

6. agents/event_bus.py
   - "Post office" — events (jaise lead_created) ko sahi agent tak bhejta hai
   - Agent A ne kaam kiya → event bus se Agent B ko signal jata hai

7. agents/task_queue.py
   - "To-do manager" — saare pending tasks queue mein rakhta hai
   - Agents sequentially ya parallel process karte hain

8. agents/agent_registry.py
   - "Directory" — kaun se agents available hain, unki status kya hai

9. agents/agent_monitor.py
   - "CCTV" — har agent ka health check karta hai, error pakadta hai

10. agents/twenty_client.py
    - Twenty CRM se connect karta hai (leads, companies, people)

11. agents/tool_registry.py
    - External tools (email, whatsapp, calendar) register karne ka jagah

12. agents/learning_system.py, advanced_memory.py, agent_memory.py
    - Agents apna past experience yahan store karte hain (self-improve)

═════════════════════════════════════════════════
PART 2: EK BAAR GOAL DO → SYSTEM KAISA CHALTA HAI
═════════════════════════════════════════════════

FLOW (step by step):
  Tu: "Real estate vertical banana hai"
    ↓
  [swarm_coordinator.py] goal sunta hai
    ↓
  [planner_agent.py] plan banata hai (steps break karta hai)
    ↓
  [agent_registry.py] dekhta hai konsa agent chahiye
    ↓
  [task_queue.py] tasks queue mein daalta hai
    ↓
  [sales_agent / marketing_agent etc] apna kaam karte hain
    ↓
  [smart_skills.py] se tools use karte hain (research, email, etc)
    ↓
  [event_bus.py] events forward karta hai (lead → crm_sync → email)
    ↓
  [n8n :5678] workflows trigger hote hain
    ↓
  [twenty_client.py] CRM update hoti hai
    ↓
  [agent_monitor.py] sab monitor hota hai
    ↓
  [agent_manager.py] result tujhe bhejta hai

RESET-SAFE: Goal vault/GOAL.md mein save → model switch par bhi yaad rahega

═════════════════════════════════════════════════
PART 3: PROMPT (Tu Isse Use Kar Sakta Hai)
═════════════════════════════════════════════════

PROMPT (copy-paste for video/explainer generation if needed later):
---
"Create an animated explainer video showing QuickKitAI's multi-agent
architecture. Start with Swarm Coordinator at top. Show 10 profile agents
(sales, marketing, lead_intake, crm_sync, analytics, intel, ops, support,
core, swarm). Then code-level agents (sales_agent, intel_agent, seo_agent,
geo_agent, planner_agent) connected via event_bus and task_queue.
Show smart_skills.py providing 8 reusable skills (research, email, seo, geo,
data, leadscore, content, report). Show n8n + Twenty CRM + Qdrant executing.
End with reset-safe layer (vault, 6h backup, auto-heal). Use dark blue theme,
neon accents, Hindi voiceover by Edge Madhur."
---

TEXT PROMPT (for documentation):
"Explain QuickKitAI agent system file-by-file: agent_manager.py (control
room :8087), base_agent.py (parent class), swarm_coordinator.py (orchestrator),
smart_skills.py (8 reusable skills), event_bus.py (event router), task_queue.py
(async tasks), agent_registry.py (directory), agent_monitor.py (health). Show
how one goal becomes autonomous execution across all agents."

═══════════════════════════════════════════════════
PART 4: PERMANENT DOC (locked)
══════════════════════════════════════════════════
vault/ARCHITECTURE_SPEC.md — full spec (already saved, reset-safe)

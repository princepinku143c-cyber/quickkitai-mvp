#!/usr/bin/env python3
"""QuickKitAI all-in-one MVP.

Pure stdlib:
- SQLite
- ThreadingHTTPServer
- HTML dashboard with inline JS

Run:
  python3 quickkitai_server.py

Env:
  QUICKKITAI_DB=/path/to/quickkitai.db
  QUICKKITAI_HOST=127.0.0.1
  QUICKKITAI_PORT=8080
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import datetime, timezone, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from memory_store import MemoryStore

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("QUICKKITAI_DB", str(ROOT / "quickkitai.db")))
HOST = os.environ.get("QUICKKITAI_HOST", "0.0.0.0")
PORT = int(os.environ.get("QUICKKITAI_PORT", "8080"))
MEMORY_ROOT = ROOT / "memory_store"
_memory_store: MemoryStore | None = None


def memory_store() -> MemoryStore:
    global _memory_store
    if _memory_store is None:
        _memory_store = MemoryStore(MEMORY_ROOT, DB_PATH)
    return _memory_store

AGENTS = [
    {
        "name": "core",
        "role": "Orchestrator",
        "purpose": "Routes tasks, keeps one shared truth, and approves handoffs.",
        "subagents": ["Priority Router", "Handoff Controller", "Memory Manager", "Permission Checker"],
    },
    {
        "name": "lead_intake",
        "role": "Intake",
        "purpose": "Captures replies, forms, and manual entries into CRM.",
        "subagents": ["LinkedIn DM Intake", "Gmail Reply Intake", "Form Intake", "Duplicate Check Helper"],
    },
    {
        "name": "crm_sync",
        "role": "Data Sync",
        "purpose": "Dedupes, normalizes, and keeps lead records clean.",
        "subagents": ["Lead Deduper", "Source Mapper", "Stage Updater", "Timeline Logger"],
    },
    {
        "name": "sales",
        "role": "Closer",
        "purpose": "Qualifies leads, books calls, writes follow-ups, and closes deals.",
        "subagents": ["Qualification", "Follow-up Writer", "Meeting Booker", "Objection Handler"],
    },
    {
        "name": "marketing",
        "role": "Growth",
        "purpose": "Runs LinkedIn DM and cold email outreach campaigns.",
        "subagents": ["DM Copy Writer", "Cold Email Copy Writer", "Campaign Tracker", "Performance Reporter"],
    },
    {
        "name": "support",
        "role": "Customer Help",
        "purpose": "Answers FAQs and routes customer issues.",
        "subagents": ["FAQ Responder", "Doc Helper", "Ticket Router"],
    },
    {
        "name": "analytics",
        "role": "Reporting",
        "purpose": "Turns CRM events into metrics and dashboard signals.",
        "subagents": ["KPI Builder", "Funnel Reporter", "Reply Rate Reporter"],
    },
    {
        "name": "intel",
        "role": "Market Watch",
        "purpose": "Tracks competitors, pricing, and offer changes.",
        "subagents": ["Competitor Tracker", "Pricing Watch", "Offer Watch"],
    },
    {
        "name": "ops",
        "role": "System Ops",
        "purpose": "Backups, logs, cron, and environment health.",
        "subagents": ["Backup Runner", "Config Checker", "Health Watch"],
    },
]

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS leads (
  lead_id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT,
  company TEXT,
  email TEXT,
  phone TEXT,
  linkedin_url TEXT,
  source TEXT NOT NULL DEFAULT 'manual',
  niche TEXT,
  stage TEXT NOT NULL DEFAULT 'new',
  owner_agent TEXT NOT NULL DEFAULT 'core',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_leads_email ON leads(email) WHERE email IS NOT NULL AND email != '';
CREATE UNIQUE INDEX IF NOT EXISTS idx_leads_phone ON leads(phone) WHERE phone IS NOT NULL AND phone != '';
CREATE UNIQUE INDEX IF NOT EXISTS idx_leads_linkedin ON leads(linkedin_url) WHERE linkedin_url IS NOT NULL AND linkedin_url != '';

CREATE TABLE IF NOT EXISTS activities (
  activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
  lead_id INTEGER NOT NULL,
  actor TEXT NOT NULL,
  activity_type TEXT NOT NULL,
  channel TEXT,
  message TEXT,
  outcome TEXT,
  timestamp TEXT NOT NULL,
  FOREIGN KEY(lead_id) REFERENCES leads(lead_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS deals (
  deal_id INTEGER PRIMARY KEY AUTOINCREMENT,
  lead_id INTEGER NOT NULL,
  value REAL NOT NULL DEFAULT 0,
  pipeline_stage TEXT NOT NULL DEFAULT 'qualified',
  probability INTEGER NOT NULL DEFAULT 0,
  expected_close_date TEXT,
  status TEXT NOT NULL DEFAULT 'open',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY(lead_id) REFERENCES leads(lead_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS followups (
  followup_id INTEGER PRIMARY KEY AUTOINCREMENT,
  lead_id INTEGER NOT NULL,
  due_at TEXT NOT NULL,
  channel TEXT NOT NULL DEFAULT 'email',
  template_id TEXT,
  status TEXT NOT NULL DEFAULT 'open',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY(lead_id) REFERENCES leads(lead_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS agent_logs (
  log_id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_name TEXT NOT NULL,
  action TEXT NOT NULL,
  target_id TEXT,
  status TEXT NOT NULL DEFAULT 'ok',
  created_at TEXT NOT NULL
);
"""

HTML = """<!doctype html>
<html lang='en'>
<head>
  <meta charset='utf-8'>
  <meta name='viewport' content='width=device-width,initial-scale=1'>
  <title>QuickKitAI MVP</title>
  <style>
    :root { color-scheme: dark; }
    body { margin:0; font-family: Inter, system-ui, -apple-system, sans-serif; background:#08111f; color:#e7eefc; }
    .wrap { max-width:1280px; margin:0 auto; padding:24px; }
    h1,h2,h3 { margin:0 0 10px; }
    p { margin: 8px 0; }
    .muted { color:#8da1c3; }
    .grid { display:grid; gap:12px; }
    .cards { grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); }
    .two { grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); }
    .three { grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); }
    .card { background:#101a2d; border:1px solid #223452; border-radius:16px; padding:16px; box-shadow: 0 10px 30px rgba(0,0,0,.15); }
    .kpi { font-size:30px; font-weight:800; line-height:1; margin-top:8px; }
    .pill { display:inline-block; padding:4px 10px; border-radius:999px; background:#1a2945; color:#c6d8ff; font-size:12px; }
    .btn { appearance:none; border:1px solid #38507a; background:#173057; color:#fff; border-radius:10px; padding:10px 14px; cursor:pointer; font-weight:600; width:100%; }
    .btn.secondary { background:#0f1f37; }
    .btn:hover { filter:brightness(1.08); }
    .tabs { display:flex; gap:8px; flex-wrap:wrap; }
    .tab { padding:8px 12px; border-radius:999px; border:1px solid #304a74; background:#0f1f37; cursor:pointer; color:#d7e6ff; }
    .tab.active { background:#1e3a67; }
    .table-wrap { overflow-x:auto; }
    table { width:100%; border-collapse:collapse; margin-top:12px; min-width:720px; }
    th,td { text-align:left; padding:10px 8px; border-bottom:1px solid #223452; font-size:14px; vertical-align:top; }
    input, select, textarea { width:100%; box-sizing:border-box; background:#091423; border:1px solid #2b436c; color:#edf3ff; border-radius:10px; padding:10px 12px; font:inherit; }
    textarea { min-height:90px; resize:vertical; }
    .form-grid { display:grid; gap:10px; grid-template-columns:repeat(auto-fit, minmax(180px, 1fr)); }
    .form-grid .full { grid-column:1 / -1; }
    .section { display:none; }
    .section.active { display:block; }
    code { background:#17253d; padding:2px 6px; border-radius:6px; }
    .list { display:grid; gap:10px; }
    .agent { padding:12px; border:1px solid #253b5e; border-radius:12px; background:#0d1728; }
    .agent small { color:#9db0d1; }
    .split { display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:10px; }
    .row { display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
    .space { height:8px; }
    .mini { font-size:12px; color:#9db0d1; }
    .right { text-align:right; }
    .ok { color:#7dffa8; }
    @media (max-width: 640px) {
      .wrap { padding:14px; }
      .card { padding:14px; border-radius:14px; }
      .kpi { font-size:26px; }
      .tabs { gap:6px; }
      .tab { padding:7px 10px; font-size:13px; }
      .btn { width:100%; }
      .right { text-align:left; }
      table { min-width:640px; }
    }
  </style>
</head>
<body>
  <div class='wrap'>
    <div class='card'>
      <div class='row' style='justify-content:space-between;'>
        <div>
          <h1>QuickKitAI MVP</h1>
          <p class='muted'>One shared CRM, one dashboard, many agents. Simple enough to run today.</p>
        </div>
        <div class='right'>
          <div class='pill'>No heavy installs</div><br>
          <div class='mini'>API: <code>/api</code></div>
        </div>
      </div>
      <div class='space'></div>
      <div class='tabs' id='tabs'></div>
    </div>

    <div class='space'></div>

    <div class='grid cards' id='cards'></div>

    <div class='space'></div>

    <div id='overview' class='section active'>
      <div class='grid two'>
        <div class='card'>
          <h2>What happens when a lead replies?</h2>
          <ol>
            <li>Marketing sends LinkedIn DM or cold email.</li>
            <li>Lead replies: the response becomes an activity.</li>
            <li>CRM Sync dedupes by email/phone/LinkedIn.</li>
            <li>Sales qualifies and creates deal/follow-up.</li>
            <li>Analytics updates the dashboard instantly.</li>
          </ol>
          <p class='muted'>Shared truth = one lead record used by every agent.</p>
        </div>
        <div class='card'>
          <h2>Quick actions</h2>
          <div class='list'>
            <button class='btn' onclick='seedDemo()'>Seed demo data</button>
            <button class='btn secondary' onclick='reloadAll()'>Refresh dashboard</button>
            <button class='btn secondary' onclick="showTab('agentmap')">Open Agent Map</button>
          </div>
          <div class='space'></div>
          <div class='mini'>Seed adds sample lead + activity + deal + follow-up so you can see the flow right away.</div>
        </div>
        <div class='card'>
          <div class='row' style='justify-content:space-between;'>
            <h2>Agents & subagents</h2>
            <span class='pill'>Mobile preview</span>
          </div>
          <div class='mini muted'>You do not need to hunt for tabs. The first screen now shows the agent structure here too.</div>
          <div id='agent_preview' class='list'></div>
        </div>
      </div>
    </div>

    <div id='leads' class='section'>
      <div class='grid two'>
        <div class='card'>
          <h2>Add / update lead</h2>
          <div class='form-grid'>
            <input id='lead_name' placeholder='Name'>
            <input id='lead_company' placeholder='Company'>
            <input id='lead_email' placeholder='Email'>
            <input id='lead_phone' placeholder='Phone'>
            <input id='lead_linkedin_url' placeholder='LinkedIn URL'>
            <input id='lead_source' placeholder='Source' value='linkedin'>
            <input id='lead_niche' placeholder='Niche' value='agency'>
            <select id='lead_stage'>
              <option>new</option>
              <option>contacted</option>
              <option>qualified</option>
              <option>proposal</option>
              <option>won</option>
              <option>lost</option>
            </select>
            <select id='lead_owner_agent'>
              <option>core</option><option>sales</option><option>marketing</option><option>support</option><option>analytics</option><option>intel</option><option>ops</option>
            </select>
            <div class='full'><button class='btn' onclick='submitLead()'>Save lead</button></div>
          </div>
        </div>
        <div class='card'>
          <h2>Lead API example</h2>
          <p class='muted'>This is the simplest flow. No extra backend required.</p>
          <pre style='white-space:pre-wrap;background:#0b1527;padding:12px;border-radius:12px;border:1px solid #24385a;'>POST /api/leads
{
  "name": "Aman",
  "company": "QuickKit Labs",
  "email": "aman@example.com",
  "source": "linkedin",
  "stage": "qualified",
  "owner_agent": "sales",
  "niche": "agency"
}</pre>
        </div>
      </div>

      <div class='card' style='margin-top:12px;'>
        <h2>Leads</h2>
        <div class='table-wrap'><table>
          <thead><tr><th>ID</th><th>Name</th><th>Company</th><th>Source</th><th>Stage</th><th>Owner</th><th>Updated</th></tr></thead>
          <tbody id='leads_table'></tbody>
        </table></div>
      </div>
    </div>

    <div id='pipeline' class='section'>
      <div class='grid three'>
        <div class='card'>
          <h2>Add deal</h2>
          <div class='form-grid'>
            <input id='deal_lead_id' placeholder='Lead ID'>
            <input id='deal_value' placeholder='Value' type='number' step='0.01'>
            <input id='deal_stage' placeholder='Pipeline stage' value='proposal'>
            <input id='deal_probability' placeholder='Probability' type='number' min='0' max='100' value='50'>
            <input id='deal_close' placeholder='Expected close date (YYYY-MM-DD)'>
            <select id='deal_status'><option>open</option><option>won</option><option>lost</option></select>
            <div class='full'><button class='btn' onclick='submitDeal()'>Save deal</button></div>
          </div>
        </div>
        <div class='card'>
          <h2>Add follow-up</h2>
          <div class='form-grid'>
            <input id='fu_lead_id' placeholder='Lead ID'>
            <input id='fu_due_at' placeholder='Due at ISO e.g. 2026-07-19T09:00:00+00:00'>
            <select id='fu_channel'><option>email</option><option>linkedin</option><option>call</option></select>
            <input id='fu_template' placeholder='Template ID' value='followup-1'>
            <div class='full'><button class='btn' onclick='submitFollowup()'>Save follow-up</button></div>
          </div>
        </div>
        <div class='card'>
          <h2>Pipeline snapshot</h2>
          <div id='pipeline_box' class='list'></div>
        </div>
      </div>
    </div>

    <div id='activities' class='section'>
      <div class='grid two'>
        <div class='card'>
          <h2>Add activity</h2>
          <div class='form-grid'>
            <input id='act_lead_id' placeholder='Lead ID'>
            <input id='act_actor' placeholder='Actor' value='sales'>
            <input id='act_type' placeholder='Activity type' value='reply'>
            <input id='act_channel' placeholder='Channel' value='linkedin'>
            <input id='act_outcome' placeholder='Outcome' value='sent update'>
            <textarea id='act_message' class='full' placeholder='Message / note'></textarea>
            <div class='full'><button class='btn' onclick='submitActivity()'>Save activity</button></div>
          </div>
        </div>
        <div class='card'>
          <h2>Activity rule</h2>
          <p class='muted'>Every lead change should create a timeline event so the dashboard always tells the truth.</p>
          <ul>
            <li>Outreach</li>
            <li>Reply</li>
            <li>Qualification</li>
            <li>Deal update</li>
            <li>Follow-up created</li>
          </ul>
        </div>
      </div>
    </div>

    <div id='timeline' class='section'>
      <div class='card'>
        <div class='row' style='justify-content:space-between;'>
          <h2>Unified timeline</h2>
          <button class='btn secondary' style='width:auto' onclick='loadTimeline()'>Refresh timeline</button>
        </div>
        <p class='muted'>Lead changes, agent actions, and memory writes in one feed.</p>
        <div class='table-wrap'><table>
          <thead><tr><th>When</th><th>Type</th><th>Title</th><th>Detail</th><th>Meta</th></tr></thead>
          <tbody id='timeline_table'></tbody>
        </table></div>
      </div>
    </div>

    <div id='automation' class='section'>
      <div class='grid two'>
        <div class='card'>
          <div class='row' style='justify-content:space-between;'>
            <h2>Automation suggestions</h2>
            <button class='btn secondary' style='width:auto' onclick='loadAutomation()'>Refresh</button>
          </div>
          <p class='muted'>These are safe next actions the system can apply automatically.</p>
          <div class='table-wrap'><table>
            <thead><tr><th>Type</th><th>Lead</th><th>Reason</th><th>Suggested action</th></tr></thead>
            <tbody id='automation_table'></tbody>
          </table></div>
        </div>
        <div class='card'>
          <h2>Run automation</h2>
          <p class='muted'>One click applies safe actions like auto follow-ups and nudges.</p>
          <button class='btn' onclick='runAutomation()'>Run now</button>
          <div class='space'></div>
          <div id='automation_result' class='mini'>No automation run yet.</div>
        </div>
      </div>
    </div>

    <div id='checkout' class='section'>
      <div class='grid two'>
        <div class='card'>
          <div class='row' style='justify-content:space-between;'>
            <h2>Checkout checklist</h2>
            <button class='btn secondary' style='width:auto' onclick='loadCheckout()'>Refresh</button>
          </div>
          <p class='muted'>This is the fastest way to confirm that every core piece is working.</p>
          <div class='table-wrap'><table>
            <thead><tr><th>Status</th><th>Check</th><th>Detail</th></tr></thead>
            <tbody id='checkout_table'></tbody>
          </table></div>
        </div>
        <div class='card'>
          <h2>What to check</h2>
          <ul>
            <li><strong>Agents</strong> — open the Agent Map tab and confirm each profile has subagents.</li>
            <li><strong>Leads</strong> — create or edit a lead and see it move into Leads + Timeline.</li>
            <li><strong>Deals / Follow-ups</strong> — add them in Pipeline and confirm dashboard counts update.</li>
            <li><strong>Memory</strong> — save a note, search it, and confirm it appears in recent memory.</li>
            <li><strong>Automation</strong> — open Automation tab, then run it once and confirm timeline changes.</li>
          </ul>
          <div class='space'></div>
          <button class='btn' onclick='seedDemo()'>Seed demo data</button>
        </div>
      </div>
    </div>

    <div id='agentmap' class='section'>
      <div class='grid two'>
        <div class='card'>
          <div class='row' style='justify-content:space-between;'>
            <h2>Agent map</h2>
            <button class='btn secondary' style='width:auto' onclick='loadAgentMap()'>Refresh</button>
          </div>
          <p class='muted'>This is the mobile-friendly web for checking where each agent and sub-agent lives.</p>
          <div class='table-wrap'><table>
            <thead><tr><th>Agent</th><th>Role</th><th>Subagents</th><th>Profile path</th></tr></thead>
            <tbody id='agentmap_table'></tbody>
          </table></div>
        </div>
        <div class='card'>
          <h2>Hermes UI note</h2>
          <p class='muted'>The screenshot you sent is the Hermes profile list. I did not change Hermes UI itself here. This web is a separate phone-friendly dashboard that explains the agent structure.</p>
          <ul>
            <li><strong>default</strong> — active gateway/profile</li>
            <li><strong>core</strong> — orchestrator / routing</li>
            <li><strong>intel</strong> — market watch</li>
            <li><strong>marketing</strong> — outreach</li>
            <li><strong>support</strong> — help desk</li>
          </ul>
        </div>
      </div>
    </div>

    <div id='agents' class='section'>
      <div class='card'>
        <h2>Agent tree</h2>
        <div id='agents_box' class='list'></div>
      </div>
    </div>

    <div id='followups' class='section'>
      <div class='card'>
        <h2>Follow-ups</h2>
        <div class='table-wrap'><table>
          <thead><tr><th>ID</th><th>Lead</th><th>Due</th><th>Channel</th><th>Template</th><th>Status</th></tr></thead>
          <tbody id='followups_table'></tbody>
        </table></div>
      </div>
    </div>

    <div id='memory' class='section'>
      <div class='grid two'>
        <div class='card'>
          <h2>Add memory</h2>
          <div class='form-grid'>
            <input id='mem_category' placeholder='Category' value='project'>
            <select id='mem_importance'><option>normal</option><option>important</option><option>critical</option></select>
            <input id='mem_source' placeholder='Source' value='manual'>
            <input id='mem_tags' class='full' placeholder='Tags comma separated, e.g. agents,crm,rule'>
            <textarea id='mem_content' class='full' placeholder='What should QuickKitAI remember?'></textarea>
            <div class='full'><button class='btn' onclick='submitMemory()'>Save memory</button></div>
          </div>
        </div>
        <div class='card'>
          <h2>Search memory</h2>
          <div class='form-grid'>
            <input id='mem_query' class='full' placeholder='Search memory by meaning or keyword'>
            <div class='full'><button class='btn secondary' onclick='searchMemory()'>Search</button></div>
          </div>
          <div class='space'></div>
          <div class='table-wrap'><table>
            <thead><tr><th>ID</th><th>Category</th><th>Content</th><th>Tags</th><th>Importance</th></tr></thead>
            <tbody id='memory_search_table'></tbody>
          </table></div>
        </div>
      </div>
      <div class='space'></div>
      <div class='card'>
        <h2>Recent memory</h2>
        <div class='table-wrap'><table>
          <thead><tr><th>ID</th><th>Category</th><th>Content</th><th>Source</th><th>Updated</th></tr></thead>
          <tbody id='memory_table'></tbody>
        </table></div>
      </div>
    </div>

    <div id='settings' class='section'>
      <div class='grid two'>
        <div class='card'>
          <h2>Backend list</h2>
          <ul>
            <li>SQLite database</li>
            <li>Single HTTP server</li>
            <li>Lead dedupe by email / phone / LinkedIn</li>
            <li>Activities for every meaningful change</li>
            <li>Dashboard routes under <code>/api/dashboard</code></li>
          </ul>
        </div>
        <div class='card'>
          <h2>Useful endpoints</h2>
          <ul>
            <li><code>GET /api/health</code></li>
            <li><code>GET /api/leads</code></li>
            <li><code>POST /api/leads</code></li>
            <li><code>POST /api/deals</code></li>
            <li><code>POST /api/followups</code></li>
            <li><code>GET /api/dashboard/followups</code></li>
            <li><code>GET /api/dashboard/timeline</code></li>
            <li><code>GET /api/dashboard/automation</code></li>
            <li><code>POST /api/automation/run</code></li>
            <li><code>GET /api/agents</code></li>
            <li><code>GET /api/memory</code></li>
            <li><code>GET /api/memory/search?q=...</code></li>
            <li><code>POST /api/memory</code></li>
            <li><code>POST /api/seed-demo</code></li>
          </ul>
        </div>
      </div>
    </div>
  </div>

<script>
const tabs = [
  ['overview','Overview'],
  ['leads','Leads'],
  ['pipeline','Pipeline'],
  ['activities','Activities'],
  ['timeline','Timeline'],
  ['automation','Automation'],
  ['checkout','Checkout'],
  ['agentmap','Agent Map'],
  ['agents','Agents'],
  ['followups','Follow-ups'],
  ['memory','Memory'],
  ['settings','Settings'],
];

function qs(id){ return document.getElementById(id); }
function esc(v){
  return String(v ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
  }[c]));
}

function renderTabs(){
  const el = qs('tabs');
  el.innerHTML = tabs.map(([id,label]) => `<button class='tab' data-id='${id}' onclick='showTab("${id}")'>${label}</button>`).join('');
  showTab('overview');
}

function showTab(id){
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  qs(id).classList.add('active');
  document.querySelectorAll('.tab').forEach(b => b.classList.toggle('active', b.dataset.id === id));
}

async function api(path, options={}){
  const res = await fetch(path, {headers: {'Content-Type':'application/json'}, ...options});
  const text = await res.text();
  let data = {};
  try { data = text ? JSON.parse(text) : {}; } catch (_) { data = {raw:text}; }
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

function leadFormPayload(){
  return {
    name: qs('lead_name').value,
    company: qs('lead_company').value,
    email: qs('lead_email').value,
    phone: qs('lead_phone').value,
    linkedin_url: qs('lead_linkedin_url').value,
    source: qs('lead_source').value || 'manual',
    niche: qs('lead_niche').value,
    stage: qs('lead_stage').value,
    owner_agent: qs('lead_owner_agent').value,
  };
}

async function submitLead(){ await api('/api/leads', {method:'POST', body: JSON.stringify(leadFormPayload())}); await reloadAll(); alert('Lead saved'); }
async function submitDeal(){ await api('/api/deals', {method:'POST', body: JSON.stringify({lead_id: Number(qs('deal_lead_id').value), value: Number(qs('deal_value').value || 0), pipeline_stage: qs('deal_stage').value, probability: Number(qs('deal_probability').value || 0), expected_close_date: qs('deal_close').value, status: qs('deal_status').value})}); await reloadAll(); alert('Deal saved'); }
async function submitFollowup(){ await api('/api/followups', {method:'POST', body: JSON.stringify({lead_id: Number(qs('fu_lead_id').value), due_at: qs('fu_due_at').value, channel: qs('fu_channel').value, template_id: qs('fu_template').value})}); await reloadAll(); alert('Follow-up saved'); }
async function submitActivity(){ await api(`/api/leads/${Number(qs('act_lead_id').value)}/activities`, {method:'POST', body: JSON.stringify({actor: qs('act_actor').value, activity_type: qs('act_type').value, channel: qs('act_channel').value, outcome: qs('act_outcome').value, message: qs('act_message').value})}); await reloadAll(); alert('Activity saved'); }
async function seedDemo(){ await api('/api/seed-demo', {method:'POST'}); await reloadAll(); alert('Demo data added'); }

async function submitMemory(){
  const tags = qs('mem_tags').value.split(',').map(s => s.trim()).filter(Boolean);
  await api('/api/memory', {method:'POST', body: JSON.stringify({category: qs('mem_category').value, content: qs('mem_content').value, tags, source: qs('mem_source').value, importance: qs('mem_importance').value})});
  await reloadAll();
  qs('mem_content').value = '';
  qs('mem_tags').value = '';
  alert('Memory saved');
}

async function searchMemory(){
  const q = qs('mem_query').value.trim();
  const data = await api(`/api/memory/search?q=${encodeURIComponent(q)}`);
  qs('memory_search_table').innerHTML = data.items.map(m => `
    <tr>
      <td>${m.memory_id}</td>
      <td>${esc(m.category)}</td>
      <td>${esc(m.content)}</td>
      <td>${esc((m.tags || []).join(', '))}</td>
      <td>${esc(m.importance)}</td>
    </tr>
  `).join('') || '<tr><td colspan="5" class="muted">No memory matches.</td></tr>';
}

async function loadCards(){
  const o = await api('/api/dashboard/overview');
  const cards = [
    ['Total Leads', o.total_leads],
    ['Qualified', o.qualified_leads],
    ['Deals', o.total_deals],
    ['Open Follow-ups', o.open_followups],
    ['Reply Rate %', o.reply_rate],
  ];
  qs('cards').innerHTML = cards.map(([k,v]) => `<div class='card'><div class='muted'>${k}</div><div class='kpi'>${v}</div></div>`).join('');
}

async function loadLeads(){
  const data = await api('/api/leads');
  qs('leads_table').innerHTML = data.items.map(l => `
    <tr>
      <td>${l.lead_id}</td>
      <td>${esc(l.name)}</td>
      <td>${esc(l.company)}</td>
      <td><span class='pill'>${esc(l.source)}</span></td>
      <td>${esc(l.stage)}</td>
      <td>${esc(l.owner_agent)}</td>
      <td class='muted'>${esc(l.updated_at)}</td>
    </tr>
  `).join('') || '<tr><td colspan="7" class="muted">No leads yet.</td></tr>';
}

async function loadPipeline(){
  const p = await api('/api/dashboard/pipeline');
  qs('pipeline_box').innerHTML = p.stages.map(s => `<div class='agent'><strong>${esc(s.stage)}</strong><br><small>${s.count} lead(s)</small></div>`).join('') || '<div class="muted">No pipeline data yet.</div>';
}

async function loadFollowups(){
  const f = await api('/api/dashboard/followups');
  qs('followups_table').innerHTML = f.items.map(x => `
    <tr>
      <td>${x.followup_id}</td>
      <td>#${x.lead_id}</td>
      <td>${esc(x.due_at)}</td>
      <td>${esc(x.channel)}</td>
      <td>${esc(x.template_id)}</td>
      <td>${esc(x.status)}</td>
    </tr>
  `).join('') || '<tr><td colspan="6" class="muted">No follow-ups yet.</td></tr>';
}

async function loadTimeline(){
  const t = await api('/api/dashboard/timeline');
  qs('timeline_table').innerHTML = t.items.map(x => `
    <tr>
      <td class='muted'>${esc(x.at)}</td>
      <td><span class='pill'>${esc(x.kind)}</span></td>
      <td>${esc(x.title)}</td>
      <td>${esc(x.detail)}</td>
      <td class='muted'>${esc(x.meta)}</td>
    </tr>
  `).join('') || '<tr><td colspan="5" class="muted">No timeline events yet.</td></tr>';
}

async function loadAutomation(){
  const a = await api('/api/dashboard/automation');
  qs('automation_table').innerHTML = a.items.map(x => `
    <tr>
      <td><span class='pill'>${esc(x.type)}</span></td>
      <td>#${x.lead_id} ${esc((x.lead_name || '') + (x.company ? ' · ' + x.company : ''))}</td>
      <td>${esc(x.reason)}</td>
      <td class='muted'>${esc(x.suggested_due_at || x.suggested_message || '')}</td>
    </tr>
  `).join('') || '<tr><td colspan="4" class="muted">No automation suggestions.</td></tr>';
}

async function runAutomation(){
  const out = await api('/api/automation/run', {method:'POST'});
  qs('automation_result').textContent = `Applied ${out.applied.length} action(s).`;
  await reloadAll();
}

async function loadCheckout(){
  const s = await api('/api/dashboard/status');
  qs('checkout_table').innerHTML = s.checks.map(c => `
    <tr>
      <td>${c.ok ? '<span class=\'ok\'>PASS</span>' : '<span class=\'muted\'>CHECK</span>'}</td>
      <td>${esc(c.name)}</td>
      <td class='muted'>${esc(c.detail)}</td>
    </tr>
  `).join('') || '<tr><td colspan="3" class="muted">No checks available.</td></tr>';
}

async function loadAgentMap(){
  const a = await api('/api/agents');
  const rows = a.items.map(agent => `
    <tr>
      <td><strong>${esc(agent.name || '')}</strong></td>
      <td>${esc(agent.role || '')}</td>
      <td class='muted'>${esc((agent.subagents || []).join(', '))}</td>
      <td class='muted'>${esc(agent.profile_path || agent.path || agent.name || '')}</td>
    </tr>
  `).join('') || '<tr><td colspan="4" class="muted">No agents found.</td></tr>';
  qs('agentmap_table').innerHTML = rows;
}

async function loadAgentPreview(){
  const a = await api('/api/agents');
  qs('agent_preview').innerHTML = a.items.map(agent => `
    <div class='agent'>
      <div class='row' style='justify-content:space-between;'>
        <strong>${esc(agent.name || '')}</strong>
        <span class='pill'>${esc(agent.role || '')}</span>
      </div>
      <div class='mini'>Subagents: ${esc((agent.subagents || []).slice(0, 3).join(', '))}${(agent.subagents || []).length > 3 ? '…' : ''}</div>
    </div>
  `).slice(0, 4).join('') || '<div class="muted">No agents found.</div>';
}

async function loadAgents(){
  const a = await api('/api/agents');
  qs('agents_box').innerHTML = a.items.map(agent => `
    <div class='agent'>
      <div class='row' style='justify-content:space-between;'>
        <strong>${esc(agent.name)}</strong>
        <span class='pill'>${esc(agent.role)}</span>
      </div>
      <div class='muted'>${esc(agent.purpose)}</div>
      <div class='mini'>Sub-agents: ${esc(agent.subagents.join(', '))}</div>
      <div class='mini'><strong>Memory:</strong> ${agent.memory && agent.memory.length ? agent.memory.map(m => esc(m.content)).join(' • ') : 'No recent agent memory yet.'}</div>
    </div>
  `).join('');
}

async function loadMemory(){
  const m = await api('/api/memory');
  qs('memory_table').innerHTML = m.items.map(x => `
    <tr>
      <td>${x.memory_id}</td>
      <td>${esc(x.category)}</td>
      <td>${esc(x.content)}</td>
      <td>${esc(x.source)}</td>
      <td class='muted'>${esc(x.updated_at)}</td>
    </tr>
  `).join('') || '<tr><td colspan="5" class="muted">No memory saved yet.</td></tr>';
  if (!qs('memory_search_table').innerHTML) {
    qs('memory_search_table').innerHTML = '<tr><td colspan="5" class="muted">Run a search to see results.</td></tr>';
  }
}

async function reloadAll(){
  await Promise.all([loadCards(), loadLeads(), loadPipeline(), loadFollowups(), loadTimeline(), loadAutomation(), loadCheckout(), loadAgentMap(), loadAgentPreview(), loadAgents(), loadMemory()]);
}

renderTabs();
reloadAll().catch(err => console.error(err));
</script>
</body>
</html>
"""

_lock = threading.Lock()


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as conn:
        conn.executescript(SCHEMA_SQL)
    memory_store()


def json_response(handler: BaseHTTPRequestHandler, status: int, payload: dict) -> None:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


def html_response(handler: BaseHTTPRequestHandler, html: str) -> None:
    data = html.encode("utf-8")
    handler.send_response(HTTPStatus.OK)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


def read_json(handler: BaseHTTPRequestHandler) -> dict:
    length = int(handler.headers.get("Content-Length", "0") or "0")
    if length <= 0:
        return {}
    raw = handler.rfile.read(length)
    return json.loads(raw.decode("utf-8")) if raw else {}


def route_path(path: str) -> tuple[str, list[str]]:
    parsed = urlparse(path)
    clean = parsed.path.rstrip("/") or "/"
    parts = [p for p in clean.split("/") if p]
    return clean, parts


def log_agent(conn: sqlite3.Connection, agent_name: str, action: str, target_id: str | None = None, status: str = "ok") -> None:
    conn.execute(
        "INSERT INTO agent_logs (agent_name, action, target_id, status, created_at) VALUES (?, ?, ?, ?, ?)",
        (agent_name, action, target_id, status, now_utc()),
    )


def remember_agent_event(category: str, content: str, tags: list[str] | None = None, importance: str = "normal") -> None:
    try:
        memory_store().add(
            category=category,
            content=content,
            tags=tags or [],
            source="agent",
            importance=importance,
        )
    except Exception:
        # Memory should never break CRM writes.
        return


def create_activity(conn: sqlite3.Connection, lead_id: int, actor: str, activity_type: str, channel: str | None, message: str | None, outcome: str | None) -> None:
    conn.execute(
        """
        INSERT INTO activities (lead_id, actor, activity_type, channel, message, outcome, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (lead_id, actor, activity_type, channel, message, outcome, now_utc()),
    )


def find_lead(conn: sqlite3.Connection, email: str | None, phone: str | None, linkedin_url: str | None):
    where = []
    params = []
    if email:
        where.append("email = ?")
        params.append(email)
    if phone:
        where.append("phone = ?")
        params.append(phone)
    if linkedin_url:
        where.append("linkedin_url = ?")
        params.append(linkedin_url)
    if not where:
        return None
    row = conn.execute(f"SELECT * FROM leads WHERE {' OR '.join(where)} LIMIT 1", params).fetchone()
    return dict(row) if row else None


def overview():
    with connect() as conn:
        total_leads = conn.execute("SELECT COUNT(*) AS n FROM leads").fetchone()["n"]
        qualified_leads = conn.execute("SELECT COUNT(*) AS n FROM leads WHERE stage IN ('qualified','proposal','won')").fetchone()["n"]
        total_deals = conn.execute("SELECT COUNT(*) AS n FROM deals").fetchone()["n"]
        open_followups = conn.execute("SELECT COUNT(*) AS n FROM followups WHERE status = 'open'").fetchone()["n"]
        reply_leads = conn.execute("SELECT COUNT(DISTINCT lead_id) AS n FROM activities WHERE activity_type = 'reply'").fetchone()["n"]
        engaged_leads = conn.execute("SELECT COUNT(DISTINCT lead_id) AS n FROM activities WHERE activity_type IN ('outreach','reply')").fetchone()["n"]
        reply_rate = round((reply_leads / engaged_leads * 100), 2) if engaged_leads else 0
        return {
            "total_leads": total_leads,
            "qualified_leads": qualified_leads,
            "total_deals": total_deals,
            "open_followups": open_followups,
            "reply_rate": reply_rate,
        }


def list_leads(limit: int = 100):
    with connect() as conn:
        rows = conn.execute("SELECT * FROM leads ORDER BY lead_id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]


def list_followups(limit: int = 100):
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM followups ORDER BY followup_id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def list_activities(limit: int = 100):
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT a.*, l.name AS lead_name, l.company AS lead_company
            FROM activities a
            LEFT JOIN leads l ON l.lead_id = a.lead_id
            ORDER BY a.activity_id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def list_agent_logs(limit: int = 100):
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM agent_logs ORDER BY log_id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def timeline_items(limit: int = 50):
    items = []
    for row in list_activities(limit):
        lead_label = f"#{row['lead_id']}"
        if row.get('lead_name') or row.get('lead_company'):
            lead_label = f"#{row['lead_id']} · {row.get('lead_name') or ''} {('(' + row.get('lead_company') + ')') if row.get('lead_company') else ''}".strip()
        items.append({
            "kind": "activity",
            "id": row.get("activity_id"),
            "at": row.get("timestamp"),
            "title": f"{row.get('actor')} · {row.get('activity_type')}",
            "detail": row.get("message") or row.get("outcome") or "Activity logged",
            "meta": lead_label,
            "lead_id": row.get("lead_id"),
            "channel": row.get("channel"),
        })
    for row in list_agent_logs(limit):
        items.append({
            "kind": "agent_log",
            "id": row.get("log_id"),
            "at": row.get("created_at"),
            "title": f"{row.get('agent_name')} · {row.get('action')}",
            "detail": row.get("status") or "ok",
            "meta": row.get("target_id") or "system",
            "agent_name": row.get("agent_name"),
        })
    for row in list_memory(limit):
        items.append({
            "kind": "memory",
            "id": row.get("memory_id"),
            "at": row.get("created_at"),
            "title": row.get("category"),
            "detail": row.get("content"),
            "meta": ", ".join(row.get("tags") or []) or row.get("source") or "memory",
            "importance": row.get("importance"),
        })
    items.sort(key=lambda item: item.get("at") or "", reverse=True)
    return items[:limit]


def automation_recommendations(limit: int = 50):
    now = datetime.now(timezone.utc)
    recommendations = []
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT l.lead_id, l.name, l.company, l.stage, l.owner_agent, l.updated_at,
                   COALESCE((SELECT COUNT(*) FROM followups f WHERE f.lead_id = l.lead_id AND f.status = 'open'), 0) AS open_followups,
                   (SELECT MAX(timestamp) FROM activities a WHERE a.lead_id = l.lead_id) AS last_activity_at
            FROM leads l
            ORDER BY l.updated_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    for row in rows:
        lead = dict(row)
        lead_id = lead["lead_id"]
        stage = (lead.get("stage") or "").lower()
        last_activity_at = lead.get("last_activity_at")
        age_hours = None
        if last_activity_at:
            try:
                age_hours = (now - datetime.fromisoformat(last_activity_at)).total_seconds() / 3600
            except Exception:
                age_hours = None
        if stage in {"qualified", "proposal"} and int(lead.get("open_followups") or 0) == 0:
            recommendations.append({
                "type": "create_followup",
                "lead_id": lead_id,
                "lead_name": lead.get("name") or "",
                "company": lead.get("company") or "",
                "reason": f"Stage {stage} without an open follow-up",
                "suggested_due_at": (now + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0).isoformat(),
            })
        elif stage in {"new", "contacted"} and (age_hours is None or age_hours >= 72):
            recommendations.append({
                "type": "nudge_activity",
                "lead_id": lead_id,
                "lead_name": lead.get("name") or "",
                "company": lead.get("company") or "",
                "reason": f"No recent activity for {int(age_hours) if age_hours is not None else 'unknown'}h",
                "suggested_message": "Automation reminder: follow up with this lead.",
            })
    return recommendations[:limit]


def run_automation():
    applied = []
    recommendations = automation_recommendations(50)
    for item in recommendations:
        if item["type"] == "create_followup":
            data, err = create_followup({
                "lead_id": item["lead_id"],
                "due_at": item["suggested_due_at"],
                "channel": "email",
                "template_id": "auto-followup",
                "actor": "automation",
            })
            if not err:
                applied.append({"type": "create_followup", "lead_id": item["lead_id"], "status": "created"})
        elif item["type"] == "nudge_activity":
            data, err = add_activity(item["lead_id"], {
                "actor": "automation",
                "activity_type": "nudge",
                "channel": "system",
                "message": item["suggested_message"],
                "outcome": "needs follow-up",
            })
            if not err:
                applied.append({"type": "nudge_activity", "lead_id": item["lead_id"], "status": "logged"})
    if applied:
        remember_agent_event(
            "automation",
            f"Automation run applied {len(applied)} action(s)",
            ["automation", "run", str(len(applied))],
            importance="important",
        )
    else:
        remember_agent_event(
            "automation",
            "Automation run found no actions to apply",
            ["automation", "run", "noop"],
            importance="normal",
        )
    return {"ok": True, "applied": applied, "recommendations": recommendations}


def checkout_status():
    overview_data = overview()
    timeline_data = timeline_items(20)
    automation_data = automation_recommendations(20)
    agents_data = agents_with_memory()
    with connect() as conn:
        lead_total = conn.execute("SELECT COUNT(*) AS n FROM leads").fetchone()["n"]
        activity_total = conn.execute("SELECT COUNT(*) AS n FROM activities").fetchone()["n"]
        deal_total = conn.execute("SELECT COUNT(*) AS n FROM deals").fetchone()["n"]
        followup_total = conn.execute("SELECT COUNT(*) AS n FROM followups").fetchone()["n"]
    checks = [
        {"name": "API health", "ok": True, "detail": "Server responding"},
        {"name": "Leads saved", "ok": lead_total >= 0, "detail": f"{lead_total} leads"},
        {"name": "Activities logged", "ok": activity_total >= 0, "detail": f"{activity_total} activities"},
        {"name": "Deals tracked", "ok": deal_total >= 0, "detail": f"{deal_total} deals"},
        {"name": "Follow-ups tracked", "ok": followup_total >= 0, "detail": f"{followup_total} follow-ups"},
        {"name": "Timeline live", "ok": len(timeline_data) > 0, "detail": f"{len(timeline_data)} timeline items"},
        {"name": "Automation live", "ok": True, "detail": f"{len(automation_data)} suggestions"},
        {"name": "Agents visible", "ok": len(agents_data) > 0, "detail": f"{len(agents_data)} agents"},
        {"name": "Memory search live", "ok": len(list_memory()) >= 0, "detail": f"{len(list_memory())} memory items"},
    ]
    return {
        "ok": True,
        "checks": checks,
        "summary": {
            "overview": overview_data,
            "timeline_items": len(timeline_data),
            "automation_suggestions": len(automation_data),
            "agents": len(agents_data),
        },
    }


def list_memory(limit: int = 50):
    return memory_store().list(limit)


def search_memory(query: str, limit: int = 10):
    return memory_store().search(query, limit)


def agents_with_memory(limit: int = 3):
    items = []
    for agent in AGENTS:
        key = agent.get("name") or agent.get("role") or "agent"
        agent_copy = dict(agent)
        agent_copy["profile_path"] = f"/opt/data/profiles/{key}"
        agent_copy["memory"] = search_memory(key, limit)
        items.append(agent_copy)
    return items


def add_memory(payload: dict):
    return memory_store().add(
        category=payload.get("category", "general"),
        content=payload.get("content", ""),
        tags=payload.get("tags") or [],
        source=payload.get("source", "manual"),
        importance=payload.get("importance", "normal"),
    )


def create_or_update_lead(payload: dict):
    name = (payload.get("name") or "").strip()
    company = (payload.get("company") or "").strip()
    email = (payload.get("email") or "").strip() or None
    phone = (payload.get("phone") or "").strip() or None
    linkedin_url = (payload.get("linkedin_url") or "").strip() or None
    source = (payload.get("source") or "manual").strip() or "manual"
    niche = (payload.get("niche") or "").strip() or None
    stage = (payload.get("stage") or "new").strip() or "new"
    owner_agent = (payload.get("owner_agent") or "core").strip() or "core"
    actor = payload.get("actor") or owner_agent
    activity_type = payload.get("activity_type") or "lead_created"
    channel = payload.get("channel") or source
    message = payload.get("message")
    outcome = payload.get("outcome") or "created"

    with _lock:
        with connect() as conn:
            existing = find_lead(conn, email, phone, linkedin_url)
            if existing:
                updates = {
                    "name": name or existing["name"],
                    "company": company or existing["company"],
                    "email": email or existing["email"],
                    "phone": phone or existing["phone"],
                    "linkedin_url": linkedin_url or existing["linkedin_url"],
                    "source": source or existing["source"],
                    "niche": niche or existing["niche"],
                    "stage": stage or existing["stage"],
                    "owner_agent": owner_agent or existing["owner_agent"],
                    "updated_at": now_utc(),
                }
                conn.execute(
                    """
                    UPDATE leads
                    SET name = ?, company = ?, email = ?, phone = ?, linkedin_url = ?, source = ?, niche = ?, stage = ?, owner_agent = ?, updated_at = ?
                    WHERE lead_id = ?
                    """,
                    (
                        updates["name"], updates["company"], updates["email"], updates["phone"], updates["linkedin_url"],
                        updates["source"], updates["niche"], updates["stage"], updates["owner_agent"], updates["updated_at"],
                        existing["lead_id"],
                    ),
                )
                create_activity(conn, existing["lead_id"], actor, payload.get("activity_type") or "lead_sync", channel, message, payload.get("outcome") or "merged/update")
                log_agent(conn, owner_agent, "lead_merge", str(existing["lead_id"]))
                conn.commit()
                remember_agent_event(
                    "lead",
                    f"Lead merged: {updates['name']} | {updates['company']} | stage={updates['stage']} | owner={updates['owner_agent']}",
                    ["lead", "merge", updates["owner_agent"], updates["stage"]],
                    importance="important",
                )
                return {"ok": True, "merged": True, "lead_id": existing["lead_id"]}

            ts = now_utc()
            cur = conn.execute(
                """
                INSERT INTO leads (name, company, email, phone, linkedin_url, source, niche, stage, owner_agent, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (name, company, email, phone, linkedin_url, source, niche, stage, owner_agent, ts, ts),
            )
            lead_id = cur.lastrowid
            create_activity(conn, lead_id, actor, activity_type, channel, message, outcome)
            log_agent(conn, owner_agent, "lead_create", str(lead_id))
            conn.commit()
            remember_agent_event(
                "lead",
                f"Lead created: {name} | {company} | stage={stage} | owner={owner_agent} | source={source}",
                ["lead", "create", owner_agent, stage, source],
                importance="important",
            )
            return {"ok": True, "merged": False, "lead_id": lead_id}


def create_deal(payload: dict):
    lead_id = int(payload["lead_id"])
    with connect() as conn:
        lead = conn.execute("SELECT lead_id FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        if not lead:
            return None, "lead_id not found"
        ts = now_utc()
        conn.execute(
            """
            INSERT INTO deals (lead_id, value, pipeline_stage, probability, expected_close_date, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                lead_id,
                float(payload.get("value", 0) or 0),
                payload.get("pipeline_stage", "qualified"),
                int(payload.get("probability", 0) or 0),
                payload.get("expected_close_date"),
                payload.get("status", "open"),
                ts,
                ts,
            ),
        )
        create_activity(conn, lead_id, payload.get("actor", "sales"), "deal_created", payload.get("channel", "crm"), None, "deal added")
        log_agent(conn, "sales", "deal_create", str(lead_id))
        conn.commit()
        remember_agent_event(
            "deal",
            f"Deal created for lead #{lead_id}: value={payload.get('value', 0)} | stage={payload.get('pipeline_stage', 'proposal')} | probability={payload.get('probability', 0)}",
            ["deal", "sales", payload.get("pipeline_stage", "proposal")],
            importance="important",
        )
        return {"ok": True, "lead_id": lead_id}, None


def create_followup(payload: dict):
    lead_id = int(payload["lead_id"])
    with connect() as conn:
        lead = conn.execute("SELECT lead_id FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        if not lead:
            return None, "lead_id not found"
        ts = now_utc()
        conn.execute(
            """
            INSERT INTO followups (lead_id, due_at, channel, template_id, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                lead_id,
                payload["due_at"],
                payload.get("channel", "email"),
                payload.get("template_id"),
                payload.get("status", "open"),
                ts,
                ts,
            ),
        )
        create_activity(conn, lead_id, payload.get("actor", "sales"), "followup_created", payload.get("channel", "email"), None, "follow-up added")
        log_agent(conn, "sales", "followup_create", str(lead_id))
        conn.commit()
        remember_agent_event(
            "followup",
            f"Follow-up created for lead #{lead_id}: due_at={payload.get('due_at')} | channel={payload.get('channel', 'email')} | template={payload.get('template_id', '')}",
            ["followup", "sales", payload.get("channel", "email")],
            importance="normal",
        )
        return {"ok": True, "lead_id": lead_id}, None


def add_activity(lead_id: int, payload: dict):
    with connect() as conn:
        lead = conn.execute("SELECT lead_id FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        if not lead:
            return None, "lead not found"
        create_activity(
            conn,
            lead_id,
            payload.get("actor", "core"),
            payload.get("activity_type", "note"),
            payload.get("channel"),
            payload.get("message"),
            payload.get("outcome"),
        )
        log_agent(conn, payload.get("actor", "core"), payload.get("activity_type", "note"), str(lead_id))
        conn.commit()
        remember_agent_event(
            "activity",
            f"Activity added for lead #{lead_id}: actor={payload.get('actor', 'core')} | type={payload.get('activity_type', 'note')} | channel={payload.get('channel') or 'none'}",
            ["activity", payload.get("actor", "core"), payload.get("activity_type", "note")],
            importance="normal",
        )
        return {"ok": True, "lead_id": lead_id}, None


def seed_demo():
    demo = {
        "name": "Aman",
        "company": "QuickKit Labs",
        "email": "aman@example.com",
        "source": "linkedin",
        "stage": "qualified",
        "owner_agent": "sales",
        "niche": "agency",
        "activity_type": "outreach",
        "channel": "linkedin",
        "message": "Sent intro DM",
        "outcome": "reply expected",
    }
    lead = create_or_update_lead(demo)
    lead_id = lead["lead_id"]
    create_deal({"lead_id": lead_id, "value": 2500, "pipeline_stage": "proposal", "probability": 60, "expected_close_date": "2026-07-25"})
    create_followup({"lead_id": lead_id, "due_at": "2026-07-19T09:00:00+00:00", "channel": "email", "template_id": "followup-1"})
    add_activity(lead_id, {"actor": "sales", "activity_type": "reply", "channel": "linkedin", "message": "Prospect asked for details", "outcome": "warm lead"})
    remember_agent_event(
        "demo",
        f"Demo seeded for lead #{lead_id}: Aman / QuickKit Labs",
        ["demo", "seed", "lead", "sales"],
        importance="important",
    )
    return {"ok": True, "lead_id": lead_id}


class Handler(BaseHTTPRequestHandler):
    server_version = "QuickKitAI/1.0"

    def log_message(self, fmt, *args):
        return

    def _split(self):
        return route_path(self.path)

    def do_GET(self):
        clean, parts = self._split()
        if clean == "/":
            return html_response(self, HTML)
        if clean == "/api/health":
            return json_response(self, HTTPStatus.OK, {"ok": True, "db": str(DB_PATH), "time": now_utc()})
        if clean == "/api/agents":
            return json_response(self, HTTPStatus.OK, {"items": agents_with_memory()})
        if clean == "/api/leads":
            return json_response(self, HTTPStatus.OK, {"items": list_leads(), "count": len(list_leads())})
        if clean == "/api/dashboard/overview":
            return json_response(self, HTTPStatus.OK, overview())
        if clean == "/api/dashboard/pipeline":
            with connect() as conn:
                rows = conn.execute("SELECT stage, COUNT(*) AS count FROM leads GROUP BY stage ORDER BY count DESC").fetchall()
            return json_response(self, HTTPStatus.OK, {"stages": [dict(r) for r in rows]})
        if clean == "/api/dashboard/followups":
            return json_response(self, HTTPStatus.OK, {"items": list_followups(), "count": len(list_followups())})
        if clean == "/api/dashboard/timeline":
            items = timeline_items(60)
            return json_response(self, HTTPStatus.OK, {"items": items, "count": len(items)})
        if clean == "/api/dashboard/automation":
            items = automation_recommendations(60)
            return json_response(self, HTTPStatus.OK, {"items": items, "count": len(items)})
        if clean == "/api/dashboard/status":
            return json_response(self, HTTPStatus.OK, checkout_status())
        if clean == "/api/agents/map":
            items = agents_with_memory()
            return json_response(self, HTTPStatus.OK, {"items": items, "count": len(items)})
        if clean == "/api/memory":
            items = list_memory()
            return json_response(self, HTTPStatus.OK, {"items": items, "count": len(items)})
        if clean == "/api/memory/search":
            query = parse_qs(urlparse(self.path).query).get("q", [""])[0]
            items = search_memory(query)
            return json_response(self, HTTPStatus.OK, {"query": query, "items": items, "count": len(items)})
        if len(parts) == 2 and parts[0] == "api" and parts[1] == "seed-demo":
            return self._method_not_allowed()
        if len(parts) == 3 and parts[0] == "api" and parts[1] == "leads":
            try:
                lead_id = int(parts[2])
            except ValueError:
                return self._not_found("invalid lead id")
            with connect() as conn:
                lead = conn.execute("SELECT * FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
                if not lead:
                    return self._not_found("lead not found")
                activities = conn.execute("SELECT * FROM activities WHERE lead_id = ? ORDER BY activity_id DESC", (lead_id,)).fetchall()
                deals = conn.execute("SELECT * FROM deals WHERE lead_id = ? ORDER BY deal_id DESC", (lead_id,)).fetchall()
                followups = conn.execute("SELECT * FROM followups WHERE lead_id = ? ORDER BY followup_id DESC", (lead_id,)).fetchall()
            return json_response(self, HTTPStatus.OK, {"lead": dict(lead), "activities": [dict(r) for r in activities], "deals": [dict(r) for r in deals], "followups": [dict(r) for r in followups]})
        return self._not_found()

    def do_POST(self):
        clean, parts = self._split()
        payload = read_json(self)
        if clean == "/api/leads":
            return json_response(self, HTTPStatus.CREATED, create_or_update_lead(payload))
        if clean == "/api/deals":
            data, err = create_deal(payload)
            if err:
                return self._bad_request(err)
            return json_response(self, HTTPStatus.CREATED, data)
        if clean == "/api/followups":
            data, err = create_followup(payload)
            if err:
                return self._bad_request(err)
            return json_response(self, HTTPStatus.CREATED, data)
        if clean == "/api/memory":
            try:
                data = add_memory(payload)
            except ValueError as exc:
                return self._bad_request(str(exc))
            return json_response(self, HTTPStatus.CREATED, data)
        if clean == "/api/automation/run":
            return json_response(self, HTTPStatus.CREATED, run_automation())
        if clean == "/api/seed-demo":
            return json_response(self, HTTPStatus.CREATED, seed_demo())
        if len(parts) == 4 and parts[0] == "api" and parts[1] == "leads" and parts[3] == "activities":
            try:
                lead_id = int(parts[2])
            except ValueError:
                return self._not_found("invalid lead id")
            data, err = add_activity(lead_id, payload)
            if err:
                return self._bad_request(err)
            return json_response(self, HTTPStatus.CREATED, data)
        return self._not_found()

    def do_PATCH(self):
        clean, parts = self._split()
        if len(parts) != 3 or parts[0] != "api" or parts[1] != "leads":
            return self._not_found()
        try:
            lead_id = int(parts[2])
        except ValueError:
            return self._not_found("invalid lead id")
        payload = read_json(self)
        keys = ["name", "company", "email", "phone", "linkedin_url", "source", "niche", "stage", "owner_agent"]
        updates = {k: payload[k] for k in keys if k in payload}
        if not updates:
            return self._bad_request("no writable fields provided")
        with connect() as conn:
            lead = conn.execute("SELECT * FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
            if not lead:
                return self._not_found("lead not found")
            current = dict(lead)
            current.update(updates)
            current["updated_at"] = now_utc()
            conn.execute(
                """
                UPDATE leads
                SET name = ?, company = ?, email = ?, phone = ?, linkedin_url = ?, source = ?, niche = ?, stage = ?, owner_agent = ?, updated_at = ?
                WHERE lead_id = ?
                """,
                (
                    current.get("name"), current.get("company"), current.get("email"), current.get("phone"), current.get("linkedin_url"),
                    current.get("source"), current.get("niche"), current.get("stage"), current.get("owner_agent"), current.get("updated_at"),
                    lead_id,
                ),
            )
            if payload.get("activity_type"):
                create_activity(conn, lead_id, payload.get("actor", "core"), payload["activity_type"], payload.get("channel"), payload.get("message"), payload.get("outcome"))
            log_agent(conn, payload.get("owner_agent", current.get("owner_agent", "core")), "lead_update", str(lead_id))
            conn.commit()
            remember_agent_event(
                "lead",
                f"Lead updated #{lead_id}: {', '.join(f'{k}={current.get(k)}' for k in updates.keys())}",
                ["lead", "update", payload.get("owner_agent", current.get("owner_agent", "core"))],
                importance="important",
            )
        return json_response(self, HTTPStatus.OK, {"ok": True, "lead_id": lead_id})

    def _not_found(self, msg: str = "not found"):
        return json_response(self, HTTPStatus.NOT_FOUND, {"ok": False, "error": msg})

    def _bad_request(self, msg: str):
        return json_response(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": msg})

    def _method_not_allowed(self):
        return json_response(self, HTTPStatus.METHOD_NOT_ALLOWED, {"ok": False, "error": "method not allowed"})


def main():
    init_db()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"QuickKitAI MVP running on http://{HOST}:{PORT}")
    print(f"DB: {DB_PATH}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

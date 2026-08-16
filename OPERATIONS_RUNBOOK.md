# QuickKitAI Operations Runbook
**Version:** 1.0 | **Date:** 2026-07-19 | **For:** Avi (Operations)  
**System:** 10-Level Autonomous Multi-Agent Enterprise System  
**Status:** ✅ Production Ready (L1-L10 verified ~244/244 tests passed)

---

## 🎯 QUICK REFERENCE

| What | Where | URL / Command |
|------|-------|---------------|
| **CRM Data (Customers, Deals, Leads)** | Twenty CRM | https://twenty-mrsx.srv1836609.hstgr.cloud |
| **System Health / Agent Metrics** | QuickKitAI Dashboard | http://localhost:9090/health |
| **Live Metrics API** | QuickKitAI Dashboard | http://localhost:9090/api/metrics |
| **Webhook Endpoint (Twenty → Agents)** | Tunnel | https://short-otter-26.loca.lt/webhook/twenty |
| **Agent Logs** | Server | `/opt/data/quickkitai_mvp/logs/` |
| **Config Files** | Server | `/opt/data/quickkitai_mvp/agents/*.py` |

---

## 📊 WHERE TO LOOK FOR WHAT (CRM vs Dashboard)

### **Twenty CRM** → **Business Data**
```
https://twenty-mrsx.srv1836609.hstgr.cloud
```
| Data Type | Location in CRM |
|-----------|-----------------|
| Leads / Contacts | Objects → People / Companies |
| Deals / Opportunities | Objects → Deals |
| Activities (emails, calls, meetings) | Timeline on each record |
| Custom Fields (QuickKitAI tags) | Settings → Objects → Fields |
| Webhook Events Received | Settings → MCP & APIs → Webhooks → "QuickKitAI Agent Integration" |

**Use CRM for:** Customer 360, deal pipeline, sales activity history, manual data entry.

---

### **QuickKitAI Dashboard (Port 9090)** → **System/Operational Data**
```
http://localhost:9090          # Main Dashboard UI
http://localhost:9090/health   # Health check (JSON)
http://localhost:9090/api/metrics  # Live metrics (JSON)
```

| Metric | What It Tells You |
|--------|-------------------|
| `total_agents` | Registered agents count (should be 4: sales, intel, ops, swarm) |
| `approvals_pending` | Human approvals waiting (should be 0 in normal ops) |
| `events_processed_total` | Total events routed through EventBus |
| `tasks_queued` | Tasks waiting in TaskQueue |
| `circuit_breakers` | Status of all circuit breakers (closed=healthy) |
| `learning_patterns` | Patterns detected by Learning System |
| `agent_heartbeats` | Last heartbeat per agent (check for staleness) |

**Use Dashboard for:** Real-time system health, agent status, approval queues, debugging failures, capacity planning.

---

## 🚀 DAILY OPERATIONS

### **Morning Checklist (5 min)**
```bash
# 1. Dashboard health
curl -s http://localhost:9090/health | jq .

# 2. Key metrics
curl -s http://localhost:9090/api/metrics | jq '.total_agents, .approvals_pending, .circuit_breakers'

# 3. CRM webhook test (send test lead)
curl -X POST https://short-otter-26.loca.lt/webhook/twenty \
  -H "Content-Type: application/json" \
  -d '{"event":"lead.created","data":{"name":"Test Lead","email":"test@example.com"}}'

# 4. Check agent heartbeats
curl -s http://localhost:9090/api/metrics | jq '.agent_heartbeats'
```

**Expected:** All green, `total_agents: 4`, `approvals_pending: 0`, all circuit breakers `closed`.

---

### **Weekly Checklist (15 min)**
| Task | Command / Action |
|------|------------------|
| Review audit logs | `python3 -c "from agents.security import query_audit_log; print(query_audit_log(limit=50))"` |
| Check learning insights | `python3 -c "from agents.learning_system import learning_engine; print(learning_engine.get_insights())"` |
| Verify DLQ empty | `python3 -c "from agents.self_healing import dlq_processor; print(dlq_processor.get_items())"` |
| Rotate API keys (if needed) | `python3 -c "from agents.security import api_keys; api_keys.rotate_expired()"` |
| Backup Twenty CRM data | CRM UI → Settings → Export |

---

## 🔧 COMMON OPERATIONS

### **Start/Stop System**
```bash
# Start all (dashboard + webhook listener)
cd /opt/data/quickkitai_mvp
python3 dashboard_server.py &        # Port 9090
python3 webhook_receiver.py &        # Port 9000 (tunnel: short-otter-26)

# Stop
pkill -f dashboard_server.py
pkill -f webhook_receiver.py
```

### **Restart Single Agent (via RecoveryEngine)**
```python
from agents.self_healing import recovery_engine
recovery_engine.restart_agent("sales")   # or "intel", "ops"
```

### **Force Circuit Breaker Reset**
```python
from agents.self_healing import CircuitBreaker
cb = CircuitBreaker("sales_api", failure_threshold=5, recovery_timeout=30)
cb.state = "closed"   # Force close
cb.failure_count = 0
```

### **Clear Dead Letter Queue**
```python
from agents.self_healing import dlq_processor
dlq_processor.retry_all()    # Retry all failed events
# OR
dlq_processor.clear()        # Discard all
```

### **Approve Pending Request**
```bash
# Check pending
curl -s http://localhost:9090/api/metrics | jq '.approvals_pending'

# Approve via API (if dashboard has approve endpoint)
# Or via Python:
from agents.approval_system import approval_system
approval_system.approve("request_id_here", "avi_ops")
```

### **Add/Remove Agent**
```python
from agents.agent_registry import AgentRegistry
reg = AgentRegistry()

# Add
reg.register("new_agent", ["lead.created"], "New Agent", priority=5)

# Remove
reg.unregister("new_agent")
```

---

## 🚨 TROUBLESHOOTING GUIDE

| Symptom | Check | Fix |
|---------|-------|-----|
| Dashboard `/health` = unhealthy | `curl localhost:9090/health` | Restart `dashboard_server.py` |
| No events reaching agents | Check tunnel: `curl https://short-otter-26.loca.lt/webhook/twenty` | Restart tunnel / webhook_receiver |
| Agent not processing | `curl localhost:9090/api/metrics | jq '.agent_heartbeats'` | `recovery_engine.restart_agent("agent_name")` |
| Approvals stuck pending | Dashboard shows `approvals_pending > 0` | Manual approve or check `approval_system.get_status(id)` |
| Circuit breaker OPEN | Dashboard `circuit_breakers` shows `open` | Auto-recovers in 30s, or force close (see above) |
| DLQ growing | `dlq_processor.get_items()` returns items | `dlq_processor.retry_all()` or investigate root cause |
| CRM webhook 401/403 | Check API key in webhook config | Regenerate key in CRM → Settings → MCP & APIs |
| Learning not working | `learning_engine.get_insights()` empty | Check `learning_engine.tracker.count()` > 0 |

---

## 🔐 CREDENTIALS & ACCESS

| System | Access | Notes |
|--------|--------|-------|
| **Twenty CRM** | https://twenty-mrsx.srv1836609.hstgr.cloud | Login: princekaada19@gmail.com |
| **CRM API Key** | Settings → MCP & APIs → API → "QuickKitAI Agent Integration" | **Key starts with `eyJhbGciOiJFUzI1Ni...`** — only shown once at creation! Regenerate if lost. |
| **Dashboard** | http://localhost:9090 | No auth (internal network) |
| **Server SSH** | Hostinger VPS (200.97.174.111) | Root access |

---

## 📈 SCALING / CAPACITY

| Trigger | Action |
|---------|--------|
| `tasks_queued > 100` | Increase `max_concurrent` in AgentRegistry for busy agents |
| `approvals_pending > 10` | Review approval thresholds in `approval_system.py` (risk_level) |
| Circuit breakers frequently OPEN | Increase `failure_threshold` or `recovery_timeout` in CircuitBreaker config |
| Learning patterns stagnant | Check `learning_engine.tracker.count()` — need more outcome data |

---

## 📝 CHANGE LOG

| Date | Change | By |
|------|--------|----|
| 2026-07-19 | Initial runbook created (L1-L10 production verified) | Swarm Coordinator |

---

## 🆘 ESCALATION

| Level | Contact | When |
|-------|---------|------|
| **L1 - Ops (Avi)** | This runbook | Daily ops, restarts, approvals |
| **L2 - Dev (You)** | Telegram: roster Gamer | Config changes, new agents, bugs |
| **L3 - CRM Admin** | princekaada19@gmail.com | CRM schema changes, webhook issues, API key regen |

---

## ✅ QUICK VERIFICATION COMMANDS (Copy-Paste)

```bash
# Full health check (run weekly)
curl -s http://localhost:9090/health && echo "---" && \
curl -s http://localhost:9090/api/metrics | jq '{agents: .total_agents, pending: .approvals_pending, circuits: .circuit_breakers, heartbeats: .agent_heartbeats}'

# Test end-to-end flow
curl -X POST https://short-otter-26.loca.lt/webhook/twenty \
  -H "Content-Type: application/json" \
  -d '{"event":"lead.created","data":{"name":"HealthCheck","email":"health@check.com"}}' && \
sleep 3 && \
curl -s http://localhost:9090/api/metrics | jq '.events_processed_total'

# Check learning
python3 -c "from agents.learning_system import learning_engine; print('Patterns:', learning_engine.detector.analyze().get('patterns_found')); print('Insights:', len(learning_engine.get_insights()))"

# Check DLQ
python3 -c "from agents.self_healing import dlq_processor; items = dlq_processor.get_items(); print(f'DLQ items: {len(items)}')"
```

---

**End of Runbook** — Save this file, share with Avi. All system data locations clarified above: **CRM = business data**, **Dashboard (9090) = system/ops data**.
# MULTI-VPS + MULTI-ACCOUNT ARCHITECTURE (Future Mission - 10 days)
# Status: RESEARCH ONLY. No implementation now (user: "10 din baad karunga").

## CURRENT STATE (1 VPS)
- This machine runs: dashboard-full (:8803), qkai-agentmgr (:8087), n8n, Twenty CRM, postgres, redis, qdrant
- PM2 + Docker + Cloudflare tunnel (dashboard.quickkitai.com)
- Auth: SINGLE admin login (Prince pinku). "Client 1" is just a VIEW switch, not real auth.
- Foundation ALREADY BUILT (from gaps work):
  - client_scope field in agents (P3.3) ✓
  - JWT isolation ✓
  - NHI per-agent ID (Gap#9) ✓
  - Multi-tenant billing (Gap#13) ✓
  - Data residency (Gap#6) ✓
  - Consent record (Gap#7) ✓
  - client_vps_setup.sh template exists (Docker+PM2+CF+n8n+Twenty) ✓

## MULTI-VPS (Scale)
Goal: split load across N VPS so 1000 clients don't kill 1 box.

### Who does what:
| Layer | VPS | Runs | Set up by |
|-------|-----|------|-----------|
| Gateway | VPS-0 | Dashboard + API + Cloudflare tunnel | Hermes via client_vps_setup.sh |
| Agents | VPS-1..N | qkai-agentmgr per region/client | Hermes |
| Data | VPS-DB | postgres/redis/qdrant (shared or per-client) | Hermes |
| CRM/n8n | VPS-INT | Twenty + n8n | Hermes |
| Monitor | any | Uptime Kuma :3001, node-exporter, cadvisor | already running |

### How:
- Each VPS: Docker + PM2 + uv + Cloudflare named tunnel (template ready)
- Traefik (already in containers) or Cloudflare Load Balancer routes by client_id
- agent_manager on each VPS registers to central dashboard via API
- Monitoring: Uptime Kuma already deployed (:3001), node-exporter, cadvisor running

## MULTI-ACCOUNT (Per-Client Login)
Vision: har client ka apna ID/pass, alag login, sirf apna data live dekhe.

### Changes needed (incremental, 70% done):
1. **Real auth table**: users(client_id, password_hash, role, parent_admin)
   - Now: single admin. Need: per-client rows.
2. **Login returns JWT scoped to client_id**
   - Backend: add /api/auth/client_login
3. **All API filter by client_id**
   - agent_manager already has client_scope — extend to query filter
4. **Frontend shows only client's agents/tasks/logs**
   - "Client 1" dropdown → real login switch
5. **Per-client VPS** (optional): client_vps_setup.sh already templates this
6. **Agreement sign on first login** → wire consent_record (Gap#7) to UI

### Feasibility: YES
- 70% foundation exists (client_scope, JWT, NHI, billing, residency, consent)
- Only need: auth table + JWT scoping + frontend filtering
- client_vps_setup.sh already does VPS spawn

## TIMELINE
- Now: explain only (this doc)
- +10 days: implement multi-account (auth + JWT + filter)
- Later: multi-VPS scale-out via template

## RISKS
- Cross-client data leak if filter missed → use client_scope everywhere (already in safety rules doc 4,26)
- Password storage → hash + NHI (Gap#9)
- Session mgmt → JWT expiry + rotate

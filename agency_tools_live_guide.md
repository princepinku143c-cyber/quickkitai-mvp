# QuickKitAI Agency — Live Tool Examples (From Tonbi Scan)

Har tool kya karta hai + live example + humare agency mein fayda.

---

## 1. ✅ HERMES AGENT (Already Installed)
**Kya karta:** AI agent runtime — 34 agents chal rahe hain
**Live Example:**
```
hermes --version
# → v0.20.0 (hamara swarm)
```
**Agency Fayda:** Core engine. Har client agent isi pe banega.

---

## 2. ✅ KANBAN MULTI-AGENT (Already Running)
**Kya karta:** Agents ko board pe organize karta hai (todo/in-progress/done)
**Live Example:**
```
# Hamare 34 agents swarm profile pe healthy hain
curl -s http://127.0.0.1:8087/api/agents | python3 -c "import sys,json; print(len(json.load(sys.stdin)),'agents')"
# → 34 agents
```
**Agency Fayda:** Client delivery tracking. Har project = ek kanban board.

---

## 3. ⬜ GBRAIN (Second Brain) — INSTALL: `pip install gbrain` (free)
**Kya karta:** Agent ko long-term memory deta hai (emails, docs, context)
**Live Example (after install):**
```python
from gbrain import GBrain
gb = GBrain()
gb.remember("Client A prefers Hinglish, no billing ever")
# Agent next session:
gb.recall("Client A preferences")  # → returns above
```
**Agency Fayda:** Har client ka alag memory vault. Agent bhoolta nahi.
**Humne already kiya:** `/opt/data/quickkitai_mvp/client_vaults/demo_client.json` (lightweight version)

---

## 4. ✅ WEBHOOKS (n8n Running)
**Kya karta:** External event → agent trigger
**Live Example:**
```
n8n URL: http://200.97.174.111:5678
# Form fill → n8n webhook → Hermes agent runs prompt
```
**Agency Fayda:** Client ke website se lead aaya → agent auto-reply.

---

## 5. ✅ DESKTOP + REMOTE TUNNEL (laptop-cdp in progress)
**Kya karta:** Laptop se VPS control
**Live Example:**
```
URL: https://laptop-cdp.quickkitai.com
# Laptop Hermes Desktop → Remote gateway → Sign in → Connected
```
**Agency Fayda:** Tu kahin bhi VPS control kar sakta.

---

## 6. ⭐ TOKEN COST -85% (Technique, no install)
**Kya karta:** Background tasks = cheap model, premium = only when needed
**Live Example:**
```python
# Background scraping
agent.run(model="deepseek-v4-flash-free", task="scrape 1000 URLs")
# Premium analysis
agent.run(model="nous-hy3", task="analyze results")
```
**Agency Fayda:** Client bill kam, margin zyada.

---

## 7. ⬜ HYPERFRAMES / REMOTION (Free Video) — INSTALL: `npm i -g remotion` (free)
**Kya karta:** Code se video generate (no paid tools)
**Live Example (Remotion):**
```bash
npx remotion render MyVideo out.mp4
```
**Agency Fayda:** Client promo videos free. (Hamare paas FLUX3 bhi hai — `bfl_flux3_text_to_video`)

---

## 8. ✅ SKILLS SYSTEM (50+ Loaded)
**Kya karta:** Reusable workflows
**Live Example:**
```
/skill_view name='quickkitai-full-test'
```
**Agency Fayda:** Client-specific skills banaye jaise Tonbi `/goal`, `/wayfinder`.

---

## 9. ⬜ BITWARDEN CLI (Key Rotation) — INSTALL: `npm i -g @bitwarden/cli` (free)
**Kya karta:** Scoped API keys per client
**Live Example:**
```bash
bw get item "client-a-openai-key"  # → returns scoped key
```
**Agency Fayda:** Har client ka alag key, leak hone pe rotate karo.

---

## 10. ⬜ TAILSCALE (Alt Tunnel) — INSTALL: `curl -fsSL https://tailscale.com/install.sh` (free)
**Kya karta:** Encrypted private network (VPS ↔ laptop)
**Live Example:**
```bash
tailscale up  # → gives 100.x.x.x IP
# Hermes Desktop → Remote URL: http://100.x.x.x:9119
```
**Agency Fayda:** Cloudflare alternative, simpler for some clients.

---

## 11. ⬜ OBSIDIAN (Knowledge Base) — INSTALL: `snap install obsidian` (free)
**Kya karta:** Client docs/vaults in markdown
**Live Example:**
```
# Agent writes client strategy to Obsidian vault
# Human reviews in Obsidian app
```
**Agency Fayda:** Client-facing docs, agent + human dono edit karte.

---

## 12. ⬜ HONCHO (Multi-Agent Identity) — INSTALL: `pip install honcho` (free)
**Kya karta:** Har agent ko unique identity/role boundary
**Live Example:**
```python
from honcho import Agent
scout = Agent(name="Scout", role="research-only")
scout.run("build dashboard")  # → "talk to Jeff, he's dev"
```
**Agency Fayda:** Agents apna role cross nahi karte (Tonbi ka pattern).

---

## 📊 SUMMARY TABLE
| Tool | Status | Install | Fayda |
|---|---|---|---|
| Hermes | ✅ | — | Core engine |
| Kanban | ✅ | — | 34 agents organized |
| GBrain | ⬜ | pip | Client memory |
| Webhooks | ✅ | — | Auto-trigger |
| Desktop Tunnel | 🔧 | — | Remote control |
| Token Save | ✅ | — | 85% cost |
| HyperFrames | ⬜ | npm | Free video |
| Skills | ✅ | — | Reuse workflows |
| Bitwarden | ⬜ | npm | Key rotation |
| Tailscale | ⬜ | curl | Alt tunnel |
| Obsidian | ⬜ | snap | KB sync |
| Honcho | ⬜ | pip | Agent roles |

**Bhai, bol — kya install karun pehle? GBrain + Honcho (memory+roles) ya HyperFrames (video)?**

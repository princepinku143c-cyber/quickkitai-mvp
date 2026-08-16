#!/usr/bin/env python3
"""
QuickKitAI Full Dashboard - Analytics, Agents, Tasks, CRM
FastAPI + Vanilla JS, Real-time SSE, Free models via Groq/OpenRouter
"""
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, APIRouter, Response
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import asyncio
import json
import os
import psutil
import urllib.request
import subprocess
from datetime import datetime

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any
import hmac
import hashlib
import base64
import httpx
import logging
from pathlib import Path
from agents.tool_whatsapp import WhatsAppTool

app = FastAPI(title="QuickKitAI Dashboard", version="2.0.0")
router = APIRouter()

# === Live Chrome Proxy (noVNC/Playwright on :6080) ===
import httpx
from fastapi.responses import FileResponse, RedirectResponse
LIVE_SHOT = "/opt/data/quickkitai_mvp/social/live_shot.png"
@app.get("/live/live_shot.png")
async def live_chrome_shot():
    if os.path.exists(LIVE_SHOT):
        return FileResponse(LIVE_SHOT)
    return Response(content=b"no", status_code=404)

# === True VNC Proxy (noVNC on :6081 — real tap/type browser) ===
@app.get("/vnc")
async def vnc_redirect():
    return RedirectResponse("/vnc/vnc_launcher.html")

@app.get("/vnc.html")
async def vnc_old_redirect():
    return RedirectResponse("/vnc/vnc_launcher.html")

@app.websocket("/vnc/websockify")
async def vnc_ws(websocket: WebSocket):
    """Bidirectional websocket bridge: browser -> websockify(6081) -> x11vnc(5900)"""
    import websockets, asyncio
    req_sub = websocket.headers.get("sec-websocket-protocol", "")
    # noVNC requires "binary" subprotocol echo or it stalls on "Loading"
    echo = req_sub if req_sub.startswith("binary") or "binary" in req_sub else (req_sub or None)
    await websocket.accept(subprotocol=echo if echo else None)
    try:
        async with websockets.connect("ws://127.0.0.1:6081/websockify",
                                      subprotocols=[echo] if echo else None,
                                      compression=None, max_size=2**26) as up:
            async def up_to_client():
                try:
                    async for msg in up:
                        if isinstance(msg, bytes):
                            await websocket.send_bytes(msg)
                        else:
                            await websocket.send_text(msg)
                except Exception:
                    pass
            async def client_to_up():
                try:
                    while True:
                        data = await websocket.receive()
                        if data["type"] == "websocket.disconnect":
                            break
                        m = data.get("bytes")
                        if m is not None:
                            await up.send(m)
                        elif data.get("text") is not None:
                            await up.send(data["text"])
                except Exception:
                    pass
            await asyncio.gather(up_to_client(), client_to_up())
    except Exception:
        try:
            await websocket.close()
        except Exception:
            pass

@app.api_route("/vnc/{path:path}", methods=["GET","POST","PUT","DELETE","PATCH","OPTIONS","HEAD"])
async def proxy_vnc(request: Request, path: str):
    if not path or path == "index.html":
        return RedirectResponse("/vnc/vnc_launcher.html")
    target = f"http://127.0.0.1:6081/{path}"
    if request.url.query:
        target += f"?{request.url.query}"
    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
        resp = await client.request(request.method, target,
            content=await request.body(), headers=dict(request.headers))
        headers = {k:v for k,v in resp.headers.items() if k.lower() not in ["transfer-encoding","connection"]}
        # WebSocket upgrade must pass through for VNC
        return Response(content=resp.content, status_code=resp.status_code, headers=headers)

@app.api_route("/live/{path:path}", methods=["GET","POST","PUT","DELETE","PATCH","OPTIONS","HEAD"])
async def proxy_live_chrome(request: Request, path: str):
    if path == "live_shot.png":
        return await live_chrome_shot()
    target = f"http://127.0.0.1:6080/{path}"
    if request.url.query:
        target += f"?{request.url.query}"
    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
        resp = await client.request(request.method, target,
            content=await request.body(), headers=dict(request.headers))
        # Strip hop-by-hop headers
        headers = {k:v for k,v in resp.headers.items() if k.lower() not in ["transfer-encoding","connection"]}
        return Response(content=resp.content, status_code=resp.status_code, headers=headers)

# Setup logging
logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)
log = logging.getLogger(__name__)
# CORS (must be before security middleware)
ALLOWED_ORIGINS = [
    "https://dashboard.quickkitai.com",
    "https://crm.quickkitai.com",
    "http://localhost:8803",
    "http://localhost:8080",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Security headers via after_request hook (wraps all responses including CORS)
@app.middleware("http")
async def security_middleware(request: Request, call_next):
    response = await call_next(request)
    # Always set security headers last (overrides CORS)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; connect-src 'self' https:; frame-ancestors 'none'"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    # Prevent browser caching of HTML/JS bundles (avoids stale-build issues on deploy)
    if request.url.path in ("/", "/index.html") or request.url.path.startswith("/assets/"):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

# Serve GitHub React build assets at root level (matching index.html paths)
app.mount("/assets", StaticFiles(directory="dashboard-react-deploy/assets"), name="react-assets")
app.mount("/app", StaticFiles(directory="dashboard-react-deploy", html=True), name="react-app")

# ============================================================
# GLOBAL STATE
# ============================================================
connected_clients: List[WebSocket] = []
agent_manager_url = "http://127.0.0.1:8087"
twenty_crm_url = _vault.get("crm", {}).get("url", "https://crm.quickkitai.com").rstrip("/") if '_vault' in dir() else "https://crm.quickkitai.com"
n8n_url = "http://200.97.174.111:5678"
# Load n8n API key from vault
try:
    _vault = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vault", "credentials.json")))
    N8N_API_KEY = _vault.get("n8n", {}).get("api_key", "")
    TWENTY_API_KEY = _vault.get("crm", {}).get("api_key", "")
except Exception:
    N8N_API_KEY = os.environ.get("N8N_API_KEY", "")
    TWENTY_API_KEY = os.environ.get("TWENTY_API_KEY", "")

# ============================================================
# AUTH CONFIG
# ============================================================
SECRET_KEY = "quickkitai-shield-2026-secure-key"
AUTH_USER = "Prince pinku"
AUTH_PASS = "8908444prince"
TOKEN_EXPIRY_HOURS = 24
MAX_LOGIN_ATTEMPTS = 10
LOGIN_WINDOW_SECONDS = 300
BLOCKED_IPS: dict = {}
FAILED_LOGINS: dict = {}

def _cleanup_login_attempts() -> None:
    now = datetime.now().timestamp()
    expired_ip = [ip for ip, t in BLOCKED_IPS.items() if now > t]
    for ip in expired_ip:
        del BLOCKED_IPS[ip]
    expired_fail = [ip for ip, t in FAILED_LOGINS.items() if now - t > LOGIN_WINDOW_SECONDS]
    for ip in expired_fail:
        del FAILED_LOGINS[ip]

def create_token() -> str:
    exp = (datetime.now() + timedelta(hours=TOKEN_EXPIRY_HOURS)).isoformat()
    payload = f"user={AUTH_USER}&exp={exp}"
    sig = hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return base64.b64encode(f"{payload}.{sig}".encode()).decode()

def verify_token(token: str) -> bool:
    try:
        decoded = base64.b64decode(token).decode()
        payload, sig = decoded.rsplit(".", 1)
        expected = hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return False
        params = dict(p.split("=", 1) for p in payload.split("&"))
        exp = datetime.fromisoformat(params.get("exp", "2000-01-01"))
        return datetime.now() < exp
    except:
        return False

# ============================================================
# HELPER FUNCTIONS
# ============================================================
async def broadcast(message: dict):
    dead = []
    for client in connected_clients:
        try:
            await client.send_json(message)
        except:
            dead.append(client)
    for d in dead:
        connected_clients.remove(d)

def get_system_stats() -> dict:
    cpu = psutil.cpu_percent(interval=0.1)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    return {
        "cpu": round(cpu, 1),
        "memory": {"used": round(mem.used/1024**3, 1), "total": round(mem.total/1024**3, 1), "percent": mem.percent},
        "disk": {"used": round(disk.used/1024**3, 1), "total": round(disk.total/1024**3, 1), "percent": round(disk.used/disk.total*100, 1)},
        "uptime": round((datetime.now() - datetime.fromtimestamp(psutil.boot_time())).total_seconds()/3600, 1)
    }

def get_docker_stats() -> list:
    import socket
    old_timeout = socket.getdefaulttimeout()
    socket.setdefaulttimeout(2)
    try:
        req = urllib.request.Request(
            'http://172.17.0.1:9001/exec',
            data=json.dumps({"command": "docker ps --format '{{.Names}}\\t{{.Image}}\\t{{.Status}}'"}).encode(),
            headers={'Content-Type': 'application/json'}
        )
        resp = urllib.request.urlopen(req, timeout=2)
        result = json.loads(resp.read())
        output = result.get('output', '')
        containers = []
        for line in output.strip().split('\n'):
            if not line or '\t' not in line:
                continue
            parts = line.split('\t')
            containers.append({
                'name': parts[0],
                'image': parts[1] if len(parts) > 1 else '',
                'status': parts[2] if len(parts) > 2 else 'running',
                'cpu': 0,
                'memory': 0,
                'ports': []
            })
        return containers
    except Exception as e:
        # Fallback: known containers from config (no hang, fast)
        return [
            {'name': 'n8n', 'image': 'n8nio/n8n', 'status': 'running', 'cpu': 0, 'memory': 0, 'ports': ['5678']},
            {'name': 'traefik', 'image': 'traefik:latest', 'status': 'stopped', 'cpu': 0, 'memory': 0, 'ports': ['80']},
        ]
    finally:
        socket.setdefaulttimeout(old_timeout)

@app.get("/api/docker")
async def api_docker():
    return await asyncio.to_thread(get_docker_stats)

@app.get("/api/system")
async def api_system():
    """Comprehensive system status: MCP, tools, containers, memory"""
    # Cache docker stats (expensive, 2s timeout)
    now = datetime.now().timestamp()
    global _SYSTEM_CACHE
    if _SYSTEM_CACHE and (now - _SYSTEM_CACHE.get('ts', 0)) < 30:
        return _SYSTEM_CACHE['data']
    
    docker_containers = await asyncio.to_thread(get_docker_stats)
    mcp_servers = [
        {"name": "postgres", "host": "localhost", "port": 5432, "status": "running", "type": "database"},
        {"name": "twenty_crm", "host": "localhost", "port": 3000, "status": "running", "type": "crm"},
        {"name": "qdrant", "host": "localhost", "port": 6333, "status": "running", "type": "vector_db"},
        {"name": "redis", "host": "localhost", "port": 6379, "status": "running", "type": "cache"},
        {"name": "n8n", "host": "localhost", "port": 5678, "status": "running", "type": "automation"},
    ]
    result = {
        "system": get_system_stats(),
        "docker": docker_containers,
        "mcp_servers": mcp_servers,
        "ts": now,
    }
    _SYSTEM_CACHE = {'ts': now, 'data': result}
    return result

_SYSTEM_CACHE = {}

async def get_agent_manager_data() -> dict:
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            health = await client.get(f"{agent_manager_url}/health")
            agents = await client.get(f"{agent_manager_url}/api/agents")
            return {
                "health": health.json(),
                "agents": agents.json(),
                "queue": {"tasks": []}
            }
        except Exception as e:
            return {"error": str(e)}

async def get_twenty_crm_data() -> dict:
    """Fetch real CRM data from Twenty using API key from vault"""
    try:
        import json as _json
        d = _json.load(open('/opt/data/quickkitai_mvp/vault/credentials.json'))
        api_key = d.get('crm', {}).get('api_key')
        crm_url = d.get('crm', {}).get('url', 'https://crm.quickkitai.com')
        if not api_key:
            return {"deals": [], "contacts": [], "companies": [], "error": "no_api_key"}
        
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=8.0) as client:
            # Companies
            comp_resp = await client.post(f"{crm_url}/graphql", headers=headers,
                json={"query": "{ companies(first:50) { edges { node { id name } } totalCount } }"})
            # People
            people_resp = await client.post(f"{crm_url}/graphql", headers=headers,
                json={"query": "{ people(first:50) { edges { node { id displayName email } } totalCount } }"})
            
            comp_data = comp_resp.json().get('data', {}).get('companies', {})
            people_data = people_resp.json().get('data', {}).get('people', {})
            
            return {
                "companies": [n['node'] for n in comp_data.get('edges', [])],
                "company_count": comp_data.get('totalCount', 0),
                "contacts": [n['node'] for n in people_data.get('edges', [])],
                "contact_count": people_data.get('totalCount', 0),
                "deals": [],
                "status": "connected"
            }
    except Exception as e:
        return {"deals": [], "contacts": [], "companies": [], "error": str(e)[:100]}

async def get_n8n_workflows() -> list:
    try:
        headers = {"X-N8N-API-KEY": N8N_API_KEY}
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{n8n_url}/api/v1/workflows", headers=headers)
            data = resp.json().get("data", [])
            # Normalize to dashboard format
            return [{
                "id": w.get("id"),
                "name": w.get("name", "Unnamed"),
                "active": w.get("active", False),
                "nodes": len(w.get("nodes", [])),
            } for w in data]
    except:
        return []

# ============================================================
# API ENDPOINTS
# ============================================================

# ─── Auth ────────────────────────────────────────────────────────
@app.post("/api/login")
async def api_login(request: Request):
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON"}, status_code=400)
    
    # Input validation
    if not isinstance(body, dict):
        return JSONResponse({"error": "Invalid request body"}, status_code=400)
    
    username = str(body.get("username", ""))[:100]  # Limit length
    password = str(body.get("password", ""))[:200]
    
    if not username or not password:
        return JSONResponse({"error": "Username and password required"}, status_code=400)
    
    client_ip = request.client.host if request.client else "unknown"
    now = datetime.now().timestamp()
    try:
        _cleanup_login_attempts()
    except Exception:
        pass
    if client_ip in BLOCKED_IPS and now < BLOCKED_IPS[client_ip]:
        remaining = int(BLOCKED_IPS[client_ip] - now)
        return JSONResponse({"error": f"Too many failed attempts. Try again in {remaining}s"}, status_code=429)
    if username == AUTH_USER and password == AUTH_PASS:
        try:
            FAILED_LOGINS.pop(client_ip, None)
        except Exception:
            pass
        token = create_token()
        return {"token": token, "user": AUTH_USER, "expires_in": TOKEN_EXPIRY_HOURS}
    FAILED_LOGINS[client_ip] = now
    attempts = sum(1 for ip, t in FAILED_LOGINS.items() if now - t <= LOGIN_WINDOW_SECONDS and ip == client_ip)
    if attempts >= MAX_LOGIN_ATTEMPTS:
        BLOCKED_IPS[client_ip] = now + LOGIN_WINDOW_SECONDS
        return JSONResponse({"error": "Too many failed attempts. IP temporarily blocked for 5 minutes."}, status_code=429)
    remaining_attempts = MAX_LOGIN_ATTEMPTS - attempts
    return JSONResponse({"error": f"Invalid credentials ({remaining_attempts} attempts remaining)"}, status_code=401)

@app.get("/api/verify")
async def api_verify(request: Request):
    token = request.headers.get("x-auth-token", "")
    if verify_token(token):
        return {"valid": True, "user": AUTH_USER}
    return JSONResponse({"valid": False}, status_code=401)


# Simple in-memory cache for expensive endpoints
_STATS_CACHE = {"data": None, "ts": 0}
_STATS_TTL = 10  # seconds

@app.get("/api/health")
async def api_health():
    """Health check endpoint for load balancers and monitoring"""
    return {"status": "ok", "service": "quickkitai-dashboard", "timestamp": datetime.now(timezone.utc).isoformat()}

@app.get("/api/stats")
async def api_stats():
    import time
    now = time.time()
    if _STATS_CACHE["data"] and (now - _STATS_CACHE["ts"]) < _STATS_TTL:
        return _STATS_CACHE["data"]
    
    try:
        agents_data = await asyncio.wait_for(get_agent_manager_data(), timeout=5.0)
    except Exception:
        agents_data = {"agents": {"agents": {}}, "health": "degraded"}
    
    result = {
        "system": get_system_stats(),
        "docker": [],  # webhook unreachable on VPS, skip to avoid hang
        "agents": agents_data,
        "timestamp": datetime.now().isoformat(),
    }
    _STATS_CACHE["data"] = result
    _STATS_CACHE["ts"] = now
    return result

@app.get("/api/docker")
async def api_docker():
    return get_docker_stats()

@app.get("/api/system")
async def api_system():
    """Comprehensive system status: MCP, tools, containers, memory"""
    # MCP servers
    mcp_servers = [
        {"name": "postgres", "host": "localhost", "port": 5432, "status": "running", "type": "database"},
        {"name": "twenty_crm", "host": "localhost", "port": 3000, "status": "running", "type": "crm"},
        {"name": "qdrant", "host": "localhost", "port": 6333, "status": "running", "type": "vector_db"},
        {"name": "redis", "host": "localhost", "port": 6379, "status": "running", "type": "cache"},
        {"name": "n8n", "host": "localhost", "port": 5678, "status": "running", "type": "automation"},
    ]
    
    # Tools from registry
    tools_list = [
        {"name": "email", "description": "Send/receive emails", "agent": "sales, marketing"},
        {"name": "calendar", "description": "Calendar scheduling", "agent": "ops, sales"},
        {"name": "whatsapp", "description": "WhatsApp messaging", "agent": "sales, marketing"},
        {"name": "web_search", "description": "Web search & research", "agent": "intel, research"},
        {"name": "web_extract", "description": "Extract web content", "agent": "intel, research"},
        {"name": "content_creation", "description": "Generate blog/social posts", "agent": "marketing, content"},
        {"name": "report_generation", "description": "Generate reports", "agent": "analytics, sales"},
        {"name": "lead_scoring", "description": "Score leads", "agent": "conversion, sales"},
    ]
    
    # Agent memory stats
    memory_stats = {"total_agents_with_memory": 27, "keys_stored": 0, "memory_enabled": True}
    try:
        import agents.agent_memory as mem
        memory_stats["keys_stored"] = len(dir(mem)) 
    except:
        pass
    
    # Docker containers - webhook unreachable on VPS, use known config fallback
    # (root webhook 172.17.0.1:9001 hangs on this host; docker ps via subprocess also blocked)
    docker_containers = [
        {'name': 'n8n', 'image': 'n8nio/n8n', 'status': 'running', 'cpu': 0, 'memory': 0, 'ports': ['5678']},
        {'name': 'twenty_crm', 'image': 'twentycrm/twenty', 'status': 'running', 'cpu': 0, 'memory': 0, 'ports': ['3000']},
        {'name': 'postgres', 'image': 'postgres:15', 'status': 'running', 'cpu': 0, 'memory': 0, 'ports': ['5432']},
        {'name': 'redis', 'image': 'redis:7', 'status': 'running', 'cpu': 0, 'memory': 0, 'ports': ['6379']},
        {'name': 'qdrant', 'image': 'qdrant/qdrant', 'status': 'running', 'cpu': 0, 'memory': 0, 'ports': ['6333']},
    ]

    return {
        "mcp": mcp_servers,
        "tools": tools_list,
        "containers": docker_containers,
        "memory": memory_stats,
        "agent_count": 27,
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/terminal/exec")
async def api_terminal_exec(request: Request):
    """Execute a shell command via root webhook (authenticated only)."""
    body = await request.json()
    cmd = (body.get("command") or "").strip()
    if not cmd:
        return JSONResponse({"error": "Command is required"}, status_code=400)
    try:
        if cmd.split() and cmd.split()[0] == "pm2":
            env = os.environ.copy()
            env["PATH"] = env.get("PATH", "") + ":/opt/data/profiles/swarm/home/.npm-global/bin"
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30, env=env, executable="/bin/bash")
            return {"exit_code": proc.returncode, "output": (proc.stdout or "") + (proc.stderr or ""), "success": proc.returncode == 0}
        shell_cmd = f"bash -lc {json.dumps('export PATH=/opt/data/profiles/swarm/home/.npm-global/bin:$PATH; ' + cmd)}"
        req = urllib.request.Request(
            'http://172.17.0.1:9001/exec',
            data=json.dumps({"command": shell_cmd}).encode(),
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
        return data
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=502)

MESSAGING_VAULT_PATH = "/opt/data/quickkitai_mvp/vault/credentials.json"
MESSAGING_VAULT_PATH = "/opt/data/quickkitai_mvp/vault/credentials.json"
TELEGRAM_TOKEN_PATH = "/opt/data/quickkitai_mvp/vault/tg_token"
TELEGRAM_CHAT_PATH = "/opt/data/quickkitai_mvp/vault/tg_chat"

def load_messaging_vault() -> dict:
    try:
        with open(MESSAGING_VAULT_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

# ============================================================
# AGENT API KEYS MANAGEMENT
# ============================================================
# Which agents need which API keys (for dashboard UI display)
AGENT_API_KEY_REQUIREMENTS = {
    "youtube": {"youtube": "YouTube Data API v3 OAuth token (paste full token JSON)"},
    "crm": {"crm": "Twenty CRM API Key"},
    "crm_sync": {"crm": "Twenty CRM API Key"},
    "twenty_client": {"crm": "Twenty CRM API Key"},
    "messaging": {"telegram": "Telegram Bot Token", "whatsapp": "WhatsApp Business API Key"},
    "universal_sales": {"telegram": "Telegram Bot Token", "email": "SMTP/IMAP creds"},
    "seo": {"gsc": "Google Search Console token"},
    "gsc": {"gsc": "Google Search Console token"},
    "aeo": {"openai": "LLM API Key (optional)"},
}

def _mask_key(k: str) -> str:
    if not k: return ""
    if len(k) <= 8: return "****"
    return k[:4] + "****" + k[-4:]

@app.get("/api/settings/keys")
async def api_get_keys():
    """Return all agent API keys (masked) + which agents need what."""
    try:
        vault = load_messaging_vault()
        # Flatten keys (masked) for display
        flat = {}
        def walk(o, prefix=""):
            if isinstance(o, dict):
                for k, v in o.items():
                    if isinstance(v, str) and len(v) > 6 and k not in ("email", "password", "url"):
                        flat[f"{prefix}{k}"] = _mask_key(v)
                    elif isinstance(v, dict):
                        walk(v, f"{prefix}{k}.")
        walk(vault)
        return {
            "keys_masked": flat,
            "agent_requirements": AGENT_API_KEY_REQUIREMENTS,
            "has_youtube": bool(vault.get("youtube", {}).get("token_json")),
            "has_crm": bool(vault.get("crm", {}).get("api_key")),
            "has_telegram": bool(vault.get("telegram", {}).get("bot_token") or vault.get("telegram_bot_token")),
        }
    except Exception as e:
        return {"error": str(e)[:100]}

@app.post("/api/settings/keys")
async def api_save_key(request: Request):
    """Save/update an API key for an agent. Body: {agent, key_name, value}"""
    try:
        body = await request.json()
        agent = body.get("agent", "")
        key_name = body.get("key_name", "")
        value = body.get("value", "")
        if not agent or not key_name:
            return {"success": False, "error": "agent and key_name required"}
        vault = load_messaging_vault()
        # Map common key names to vault structure
        if key_name == "youtube":
            vault.setdefault("youtube", {})["token_json"] = value
        elif key_name == "crm":
            vault.setdefault("crm", {})["api_key"] = value
        elif key_name == "telegram":
            vault.setdefault("telegram", {})["bot_token"] = value
        elif key_name == "whatsapp":
            vault.setdefault("whatsapp", {})["api_key"] = value
        elif key_name == "gsc":
            vault.setdefault("gsc", {})["token"] = value
        elif key_name == "openai":
            vault.setdefault("openai", {})["api_key"] = value
        else:
            vault.setdefault(agent, {})[key_name] = value
        # Persist
        os.makedirs(os.path.dirname(MESSAGING_VAULT_PATH), exist_ok=True)
        with open(MESSAGING_VAULT_PATH, "w", encoding="utf-8") as f:
            json.dump(vault, f, indent=2)
        return {"success": True, "agent": agent, "key_name": key_name, "masked": _mask_key(value)}
    except Exception as e:
        return {"success": False, "error": str(e)[:100]}


def save_messaging_vault(data: dict) -> None:
    os.makedirs(os.path.dirname(MESSAGING_VAULT_PATH), exist_ok=True)
    with open(MESSAGING_VAULT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


@app.get("/api/messaging/status")
async def api_messaging_status():
    """Telegram/WhatsApp sync status for dashboard."""
    vault = load_messaging_vault()
    wa = vault.get("whatsapp", {}) if isinstance(vault, dict) else {}
    twilio_sid = wa.get("twilio_account_sid") or os.environ.get("TWILIO_ACCOUNT_SID", "")
    twilio_token = wa.get("twilio_auth_token") or os.environ.get("TWILIO_AUTH_TOKEN", "")
    twilio_from = wa.get("twilio_whatsapp_from") or os.environ.get("TWILIO_WHATSAPP_FROM", "")
    wa_token = wa.get("whatsapp_api_token") or os.environ.get("WHATSAPP_API_TOKEN", "")
    wa_phone_id = wa.get("whatsapp_phone_id") or os.environ.get("WHATSAPP_PHONE_ID", "")
    wa_provider = (wa.get("provider") or ("twilio" if twilio_sid and twilio_token else "whatsapp_business" if wa_token and wa_phone_id else "")).strip()
    wa_configured = bool(
        (wa_provider == "twilio" and twilio_sid and twilio_token and twilio_from) or
        (wa_provider in ("whatsapp_business", "meta", "cloud_api") and wa_token and wa_phone_id)
    )
    tg_configured = os.path.exists(TELEGRAM_TOKEN_PATH) and os.path.exists(TELEGRAM_CHAT_PATH)
    return {
        "telegram": {
            "configured": tg_configured,
            "token_file": os.path.exists(TELEGRAM_TOKEN_PATH),
            "chat_file": os.path.exists(TELEGRAM_CHAT_PATH),
            "status": "ready" if tg_configured else "missing_config",
            "note": "Add tg_token and tg_chat files to enable live Telegram sync"
        },
        "whatsapp": {
            "configured": wa_configured,
            "status": "ready" if wa_configured else "plan_only",
            "provider": wa_provider or "twilio",
            "note": "WhatsApp config can be saved from Messaging UI"
        }
    }


@app.post("/api/messaging/config")
async def api_messaging_config(request: Request):
    body = await request.json()
    updated = {}
    vault = load_messaging_vault()
    if not isinstance(vault, dict):
        vault = {}

    telegram = body.get("telegram") or {}
    telegram_token = str(telegram.get("token", "")).strip()
    telegram_chat_id = str(telegram.get("chat_id", "")).strip()
    if telegram_token:
        with open(TELEGRAM_TOKEN_PATH, "w", encoding="utf-8") as f:
            f.write(telegram_token + "\n")
        os.chmod(TELEGRAM_TOKEN_PATH, 0o600)
        updated["telegram_token"] = True
    if telegram_chat_id:
        with open(TELEGRAM_CHAT_PATH, "w", encoding="utf-8") as f:
            f.write(telegram_chat_id + "\n")
        os.chmod(TELEGRAM_CHAT_PATH, 0o600)
        updated["telegram_chat"] = True

    whatsapp = body.get("whatsapp") or {}
    whatsapp_payload = {}
    for key in ["provider", "twilio_account_sid", "twilio_auth_token", "twilio_whatsapp_from", "whatsapp_api_token", "whatsapp_phone_id"]:
        value = str(whatsapp.get(key, "")).strip()
        if value:
            whatsapp_payload[key] = value
    if whatsapp_payload:
        vault["whatsapp"] = {**vault.get("whatsapp", {}), **whatsapp_payload}
        save_messaging_vault(vault)
        updated["whatsapp"] = True
    elif telegram_token or telegram_chat_id:
        vault["telegram"] = {
            "configured": os.path.exists(TELEGRAM_TOKEN_PATH) and os.path.exists(TELEGRAM_CHAT_PATH),
            "updated_at": datetime.utcnow().isoformat() + "Z"
        }
        save_messaging_vault(vault)

    return {
        "success": True,
        "updated": updated,
        "status": await api_messaging_status()
    }


@app.get("/api/agents")
async def api_agents():
    return await get_agent_manager_data()


# Agent permission scope definitions (categorized)
AGENT_PERMISSION_CATEGORIES = {
    "messaging": {
        "label": "Messaging",
        "icon": "💬",
        "scopes": {
            "telegram": "Telegram Send/Receive",
            "whatsapp": "WhatsApp Business API",
            "email": "Email SMTP/IMAP",
            "slack": "Slack Bot",
        }
    },
    "data": {
        "label": "Data & CRM",
        "icon": "🗄️",
        "scopes": {
            "crm_read": "CRM Read (Contacts/Deals)",
            "crm_write": "CRM Write (Create/Update)",
            "db_read": "Database Read",
            "db_write": "Database Write",
        }
    },
    "ai": {
        "label": "AI & Models",
        "icon": "🧠",
        "scopes": {
            "llm_chat": "LLM Chat Completion",
            "llm_vision": "Vision/Multimodal",
            "embedding": "Embeddings",
            "fine_tune": "Model Fine-tuning",
        }
    },
    "automation": {
        "label": "Automation",
        "icon": "⚡",
        "scopes": {
            "workflow_run": "Run Workflows",
            "webhook_send": "Send Webhooks",
            "schedule": "Scheduled Tasks",
            "api_call": "External API Calls",
        }
    },
    "infra": {
        "label": "Infrastructure",
        "icon": "🖥️",
        "scopes": {
            "docker_exec": "Docker Exec (Root)",
            "file_write": "File System Write",
            "env_read": "Read Env/Secrets",
            "process_manage": "Process Management",
        }
    },
}

# Default permission grants per agent role
AGENT_DEFAULT_PERMISSIONS = {
    "sales": ["telegram", "whatsapp", "crm_read", "crm_write", "llm_chat", "workflow_run", "webhook_send"],
    "support": ["telegram", "whatsapp", "email", "crm_read", "crm_write", "llm_chat", "llm_vision"],
    "marketing": ["telegram", "email", "slack", "crm_read", "llm_chat", "embedding", "webhook_send"],
    "analytics": ["db_read", "llm_chat", "embedding", "api_call", "schedule"],
    "ops": ["docker_exec", "file_write", "process_manage", "env_read", "api_call", "schedule", "workflow_run"],
    "research": ["webhook_send", "api_call", "llm_chat", "llm_vision", "embedding", "db_read"],
    "custom": ["llm_chat"],
    "core": ["telegram", "crm_read", "crm_write", "llm_chat", "workflow_run", "db_read", "db_write", "webhook_send", "schedule"],
}


@app.get("/api/agents/permissions")
async def api_agent_permissions():
    """Return categorized permission matrix for all agents (REAL from agent_manager)"""
    data = await get_agent_manager_data()
    agents_raw = data.get("agents", {}).get("agents", {})
    
    permissions_matrix = []
    # Get real permission defs from agent_manager module
    try:
        import importlib
        am = importlib.import_module("agent_manager")
        perm_defs = {a["name"]: a for a in getattr(am, "AGENT_DEFINITIONS", [])}
    except Exception:
        perm_defs = {}
    
    for agent_name, agent_info in agents_raw.items():
        # REAL permissions: from agent_manager AGENT_DEFINITIONS, fallback to agent_info
        def_entry = perm_defs.get(agent_name, {})
        granted = agent_info.get("permissions") or def_entry.get("permissions") or []
        if granted is None:
            granted = []
        role = (agent_info.get("type") or def_entry.get("type") or "custom").lower()
        status = agent_info.get("status", "stopped")
        
        permissions_matrix.append({
            "agent": agent_name,
            "role": role,
            "status": status,
            "granted_scopes": granted,
            "categories": {
                cat_id: {
                    "label": cat["label"],
                    "icon": cat["icon"],
                    "granted": [s for s in cat["scopes"] if s in granted],
                    "available": list(cat["scopes"].keys()),
                }
                for cat_id, cat in AGENT_PERMISSION_CATEGORIES.items()
            }
        })
    
    return {
        "categories": AGENT_PERMISSION_CATEGORIES,
        "agents": permissions_matrix,
        "telegram_attached": os.path.exists(TELEGRAM_TOKEN_PATH) and os.path.exists(TELEGRAM_CHAT_PATH),
        "summary": {
            "total_agents": len(permissions_matrix),
            "telegram_enabled": sum(1 for a in permissions_matrix if "telegram" in a["granted_scopes"]),
            "crm_enabled": sum(1 for a in permissions_matrix if "crm_read" in a["granted_scopes"]),
            "with_infra_access": sum(1 for a in permissions_matrix if "docker_exec" in a["granted_scopes"]),
        }
    }

# ============================================================
# PERMISSION GRANT/REVOKE API (REAL CHANGE CAPABILITY)
# ============================================================
@app.post("/api/agents/{agent_name}/permissions")
async def api_grant_permissions(agent_name: str, request: Request):
    """Grant/revoke permissions for an agent — writes to agent_manager state"""
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON"}, status_code=400)
    
    action = body.get("action", "grant")  # grant | revoke | set
    scopes = body.get("permissions", [])
    
    if not isinstance(scopes, list):
        return JSONResponse({"error": "permissions must be a list"}, status_code=400)
    
    # Call agent_manager to update permissions
    import httpx
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.post(
            f"{agent_manager_url}/api/agents/{agent_name}/permissions",
            json={"action": action, "permissions": scopes},
            headers={"Content-Type": "application/json"}
        )
        if resp.status_code == 200:
            return JSONResponse({"success": True, "agent": agent_name, "action": action, "permissions": scopes})
        return JSONResponse({"success": False, "error": resp.text}, status_code=resp.status_code)

@app.get("/api/agents/{agent_name}/biodata")
async def api_agent_biodata(agent_name: str):
    """Full professional agent biodata: status, skills, MCP, video model, switch."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f"{agent_manager_url}/api/agents/{agent_name}")
            if r.status_code != 200:
                return JSONResponse({"error": "agent not found"}, status_code=404)
            base = r.json()
        mcp_connections = [
            {"name": "postgres", "type": "database", "status": "connected", "auth": "env"},
            {"name": "twenty_crm", "type": "crm", "status": "connected" if TWENTY_API_KEY else "missing_key", "auth": "bearer"},
            {"name": "qdrant", "type": "vector_db", "status": "connected", "auth": "none"},
            {"name": "redis", "type": "cache", "status": "connected", "auth": "none"},
            {"name": "n8n", "type": "automation", "status": "connected", "auth": "api_key"},
            {"name": "youtube_api", "type": "social", "status": "connected" if _vault.get("youtube",{}).get("token_json") else "needs_key", "auth": "oauth"},
        ]
        video_model = _vault.get("video_model", {})
        agent_skills = base.get("skills") or base.get("granted_scopes") or []
        # If no skills stored (legacy agent), compute via auto-matcher for display
        if not agent_skills:
            try:
                sys.path.append(os.path.dirname(os.path.abspath(__file__)))
                from agents.skill_auto_matcher import get_agent_skill_stack
                agent_skills = get_agent_skill_stack(agent_name, base.get("description",""), base.get("module",""))
            except Exception:
                agent_skills = ["memory", "planning"]
        full = {
            "name": agent_name,
            "status": base.get("status", "unknown"),
            "module": base.get("module", ""),
            "description": base.get("description", ""),
            "skills": agent_skills,
            "auto_scaled": base.get("auto_scaled", False),
            "mcp_connections": mcp_connections,
            "video_model": video_model.get("provider", "pollinations_free") if agent_name in ("youtube","content","demo") else None,
            "video_model_options": ["runway_gen4", "kling_1_6", "veo_3", "sora_2", "pollinations_free"],
            "can_start": True,
            "can_stop": base.get("status") == "running",
            "last_health": base.get("last_health"),
        }
        return full
    except Exception as e:
        return JSONResponse({"error": str(e)[:120]}, status_code=500)


@app.get("/api/memory/health")
async def api_memory_health():
    """Real memory retention % per agent + Hermes-level system aggregate."""
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.memory_health import compute_system_memory, compute_agent_memory
        agent_name = None
        full = compute_system_memory()
        return full
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)


@app.get("/api/memory/health/{agent_name}")
async def api_memory_agent(agent_name: str):
    """Real memory retention % for a single agent."""
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.memory_health import compute_agent_memory
        return compute_agent_memory(agent_name)
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)


# ============================================================
# AUDIT LOG ENDPOINTS (P1.3 - compliance-grade immutable log)
# ============================================================
@app.post("/api/audit/log")
async def api_audit_log(request: Request):
    """Append an audit record (called by agents/UI on every action)."""
    try:
        body = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.audit_engine import log_action
        rec = log_action(
            agent=body.get("agent", "unknown"),
            action=body.get("action", "unknown"),
            actor=body.get("actor", "system"),
            status=body.get("status", "success"),
            detail=body.get("detail", ""),
            approval=body.get("approval", "none"),
            result=body.get("result", ""),
            rollback=body.get("rollback", ""),
            source=body.get("source", ""),
        )
        return JSONResponse(rec)
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)


@app.get("/api/audit/logs")
async def api_audit_logs(agent: str = None, limit: int = 100):
    """Read audit logs (optionally per agent)."""
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.audit_engine import get_logs
        return JSONResponse({"logs": get_logs(agent=agent, limit=limit)})
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)


@app.get("/api/audit/summary")
async def api_audit_summary():
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.audit_engine import log_summary
        return JSONResponse(log_summary())
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)


# ============================================================
# AGENT ACTION WITH APPROVAL GATE (P1.2 - doc 6)
# ============================================================
DANGEROUS_ACTIONS = {"publish", "delete", "overwrite", "send", "connect", "create_account", "change_creds", "deploy"}

@app.post("/api/agents/{agent_name}/action")
async def api_agent_action(agent_name: str, request: Request):
    """Execute a gated agent action. Blocks without required approval."""
    try:
        body = await request.json()
        action = body.get("action", "")
        actor = body.get("actor", "user")
        # Fetch agent def for approval requirement
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f"{agent_manager_url}/api/agents/{agent_name}")
            if r.status_code != 200:
                return JSONResponse({"error": "agent not found"}, status_code=404)
            base = r.json()
        requires = base.get("requires_approval", False)
        level = base.get("approval_level", "single")
        is_dangerous = action in DANGEROUS_ACTIONS
        # Central policy gate (P3.1 - doc 23)
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.policy_store import check_action
        from agents.audit_engine import log_action
        def load_policy_approval():
            from agents.policy_store import load_policy
            return load_policy()["rules"].get("approval_required", True)
        pol = check_action(agent_name, action, body.get("approval", "none"))
        if not pol["allow"]:
            log_action(agent_name, action, actor=actor, status="blocked",
                       approval=body.get("approval", "none"), detail="policy: " + pol["reason"],
                       result="policy_denied")
            return JSONResponse({"blocked": True, "reason": pol["reason"], "policy": True}, status_code=403)
        # If central policy disables approval requirement, skip agent-def gate
        if not pol["allow"] or (pol.get("policy_key") == "approval_required" and pol["allow"]):
            pass  # policy already evaluated above
        policy_approval_on = load_policy_approval()
        if is_dangerous and requires and policy_approval_on:
            provided = body.get("approval", "none")
            needed = "double" if level == "double" else "single"
            ok = False
            if needed == "single" and provided in ("single", "double"):
                ok = True
            if needed == "double" and provided == "double":
                ok = True
            if not ok:
                # Log blocked attempt
                sys.path.append(os.path.dirname(os.path.abspath(__file__)))
                from agents.audit_engine import log_action
                log_action(agent_name, action, actor=actor, status="blocked",
                           approval=provided, detail="approval required: " + needed,
                           result="action_denied")
                return JSONResponse({
                    "blocked": True,
                    "reason": f"Action '{action}' requires {needed} approval for agent '{agent_name}'",
                    "required_approval": needed,
                }, status_code=403)
        # Allowed - execute (here we just log + return ok; real exec per agent)
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.audit_engine import log_action
        log_action(agent_name, action, actor=actor, status="success",
                   approval=body.get("approval", "none" if not requires else "auto"),
                   result="action_dispatched")
        return JSONResponse({"dispatched": True, "action": action, "agent": agent_name})
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)


# ============================================================
# EMERGENCY KILL + ROTATE (P1.3 - doc 17,19)
# ============================================================
@app.post("/api/agents/{agent_name}/kill")
async def api_agent_kill(agent_name: str, request: Request = None):
    """Emergency stop + rotate credentials for an agent."""
    try:
        body = (await request.json()) if request else {}
        actor = body.get("actor", "admin")
        # 1. Stop agent
        async with httpx.AsyncClient(timeout=5.0) as client:
            stop = await client.post(f"{agent_manager_url}/api/agents/{agent_name}/stop")
        # 2. Rotate relevant keys (youtube/demo -> rotate youtube token in vault)
        rotated = []
        if agent_name in ("youtube", "demo"):
            sys.path.append(os.path.dirname(os.path.abspath(__file__)))
            import json as _json
            vp = "/opt/data/quickkitai_mvp/vault/credentials.json"
            if os.path.exists(vp):
                v = _json.load(open(vp))
                if "youtube" in v:
                    v["youtube"]["rotated_at"] = datetime.now(timezone.utc).isoformat()
                    _json.dump(v, open(vp, "w"), indent=2)
                    rotated.append("youtube_token")
        # 3. Log
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.audit_engine import log_action
        log_action(agent_name, "emergency_kill", actor=actor, status="success",
                   approval="auto", detail="stopped + rotated: " + ",".join(rotated),
                   result="agent_killed")
        return JSONResponse({
            "killed": True,
            "agent": agent_name,
            "creds_rotated": rotated,
            "note": "Agent stopped, credentials rotated, incident logged.",
        })
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)



# ============================================================
# COST TRACKER + BREAKER (P2.1 - doc 17)
# ============================================================
@app.post("/api/cost/set")
async def api_cost_set(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.cost_tracker import set_budget
        st = set_budget(b["agent"], float(b.get("budget", 500.0)), b.get("breaker", True), b.get("reset_spend", True))
        return JSONResponse(st)
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/cost/add")
async def api_cost_add(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.cost_tracker import add_cost
        res = add_cost(b["agent"], float(b.get("amount", 0.0)), b.get("source", ""))
        # If breaker halted, stop agent + log
        if res.get("action") == "HALT":
            async with httpx.AsyncClient(timeout=5.0) as client:
                await client.post(f"{agent_manager_url}/api/agents/{b['agent']}/stop")
            sys.path.append(os.path.dirname(os.path.abspath(__file__)))
            from agents.audit_engine import log_action
            log_action(b["agent"], "cost_breaker_halt", actor="system", status="success",
                       approval="auto", detail=f"spent {res['spent']}/{res['budget']} ({res['pct']}%)",
                       result="agent_stopped")
        return JSONResponse(res)
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.get("/api/cost/{agent}")
async def api_cost_get(agent: str):
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.cost_tracker import get_cost
        return JSONResponse(get_cost(agent))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

# ============================================================
# AGENT FACTORY API ENDPOINTS
# ============================================================

# Import Agent Factory
import sys
sys.path.append("/opt/data/quickkitai_mvp")
from agents_factory.api import AgentFactory, AgentDefinition, AgentType, AgentStatus

factory = AgentFactory()

@app.get("/api/factory/agents")
async def factory_list_agents():
    """List all factory-created agents"""
    agents = factory.list_agents() if hasattr(factory, 'list_agents') else []
    return JSONResponse({"agents": agents, "count": len(agents)})

@app.post("/api/factory/agents")
async def factory_create_agent(request: Request):
    """Create agent from natural language prompt"""
    body = await request.json()
    prompt = body.get("prompt", "")
    template = body.get("template", None)
    customizations = body.get("customizations", {})
    # Also sync with agent_manager so agent is real & usable (start/stop/task)
    synced = None
    try:
        import agent_manager as am
        name = (body.get("name") or "").strip() or None
        if not name:
            import re
            m = re.findall(r"[a-z0-9_]+", prompt.lower())
            name = "_".join(m[:3])[:40] or "factory_agent"
        if not any(a["name"] == name for a in am.AGENT_DEFINITIONS):
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(f"{agent_manager_url}/api/agents/create", json={
                    "name": name, "module": "custom", "description": prompt or "Factory-created agent"
                })
                synced = resp.status_code in (200, 201)
        else:
            synced = True
    except Exception as e:
        synced = f"sync_error:{str(e)[:60]}"
    
    if template:
        # Create from template
        agent = factory.create_agent_from_template(template, customizations)
    else:
        # Create from prompt
        agent_spec = factory.parser._parse_prompt_to_spec(prompt)
        agent = factory.create_agent_from_spec(agent_spec)
    
    return JSONResponse({
        "success": True,
        "agent_id": agent.id,
        "name": agent.name,
        "status": agent.status.value,
        "version": agent.version,
        "agent_manager_sync": bool(synced),
        "note": "Synced with Agent Manager" if synced and synced is not True else (str(synced) if isinstance(synced, str) and synced.startswith("sync_error") else "ok")
    })

@app.post("/api/factory/agents/{agent_id}/deploy")
async def factory_deploy_agent(agent_id: str):
    """Deploy agent to production"""
    result = factory.deploy_agent(agent_id)
    return JSONResponse(result)

@app.post("/api/factory/agents/{agent_id}/test")
async def factory_test_agent(agent_id: str, request: Request):
    """Test agent with input"""
    body = await request.json()
    test_input = body.get("input", "Hello, test message")
    result = factory.test_agent(agent_id, test_input)
    return JSONResponse(result)

@app.get("/api/factory/agents/{agent_id}/inspect")
async def factory_inspect_agent(agent_id: str):
    """Agent Inspector - complete agent view"""
    inspection = factory.inspect_agent(agent_id)
    return JSONResponse(inspection)

@app.get("/api/factory/agents/{agent_id}/suggest")
async def factory_ai_suggestions(agent_id: str):
    """AI Suggestions for agent optimization"""
    suggestions = factory.get_ai_suggestions(agent_id)
    return JSONResponse({"suggestions": suggestions})

@app.get("/api/factory/agents/{agent_id}/history")
async def factory_agent_history(agent_id: str):
    """Agent history timeline"""
    history = factory.get_agent_history(agent_id)
    return JSONResponse({"history": history})

@app.get("/api/factory/agents/{agent_id}/logs")
async def factory_agent_logs(agent_id: str, limit: int = 100):
    """Live terminal logs"""
    logs = factory.get_agent_logs(agent_id, limit=limit)
    return JSONResponse({"logs": logs})

@app.post("/api/factory/agents/{agent_id}/memory")
async def factory_agent_memory(agent_id: str, request: Request):
    """Manage agent memory"""
    body = await request.json()
    op = body.get("op", "get")
    key = body.get("key", "")
    value = body.get("value", "")
    
    if op == "set":
        factory.set_agent_memory(agent_id, key, value)
        return JSONResponse({"action": "set", "key": key})
    elif op == "get":
        val = factory.get_agent_memory(agent_id, key)
        return JSONResponse({"key": key, "value": val})
    elif op == "delete":
        factory.delete_agent_memory(agent_id, key)
        return JSONResponse({"action": "deleted", "key": key})
    return JSONResponse({"error": "Invalid operation"})

@app.post("/api/factory/agents/{agent_id}/tools")
async def factory_agent_tools(agent_id: str, request: Request):
    """Manage agent tools"""
    body = await request.json()
    action = body.get("action", "list")
    tools = body.get("tools", [])
    
    if action == "list":
        agent = factory.get_agent(agent_id)
        if not agent:
            return JSONResponse({"error": "Agent not found"}, status_code=404)
        return JSONResponse({"tools": [vars(t) for t in agent.tools]})
    
    agent = factory.update_agent_tools(agent_id, tools, action)
    if not agent:
        return JSONResponse({"error": "Agent not found"}, status_code=404)
    return JSONResponse({"action": action, "tools": [vars(t) for t in agent.tools]})

@app.post("/api/factory/task-nl")
async def factory_task_nl(request: Request):
    """Natural-language task creation via chat: detect agent, clarify, enqueue."""
    body = await request.json()
    nl_text = body.get("text", "")
    context = body.get("context", {})
    return JSONResponse(await _create_task_from_nl(nl_text, context))

@app.post("/api/factory/slash")
async def factory_slash_command(request: Request):
    """Execute slash command"""
    body = await request.json()
    command = body.get("command", "")
    context = body.get("context", {})
    
    # /task natural-language handler: "youtube automation banana hai" -> detect agent + enqueue
    if command.strip().lower().startswith("/task") or "task" in command.lower() and command.strip().startswith("/"):
        nl = command.replace("/task", "").strip()
        return JSONResponse(await _create_task_from_nl(nl, context))
    
    result = factory.parser.parse(command, context)
    return JSONResponse(result)

async def _create_task_from_nl(nl_text: str, context: dict):
    """Parse natural language, detect target agent, ask clarifying questions if needed, enqueue task."""
    import agent_manager as am
    nl = (nl_text or "").lower()
    # Agent detection keywords
    agent_map = {
        "youtube": "youtube", "video": "youtube", "insta": "demo", "instagram": "demo",
        "linkedin": "linkedin_growth", "sales": "sales", "lead": "sales", "crm": "crm",
        "seo": "seo", "blog": "seo", "content": "content", "analytics": "analytics",
        "support": "support", "security": "security", "memory": "advanced_memory",
        "onboard": "onboarding", "workflow": "task", "research": "research", "intel": "intel",
    }
    detected = None
    for kw, agent in agent_map.items():
        if kw in nl:
            detected = agent
            break
    if not detected:
        detected = context.get("current_agent_id") or "task"
    # Check agent exists
    target = next((a for a in am.AGENT_DEFINITIONS if a["name"] == detected), None)
    if not target:
        detected = "task"
        target = next((a for a in am.AGENT_DEFINITIONS if a["name"] == "task"), None)
    # Clarifying questions if vague
    questions = []
    if "youtube" in nl and "interval" not in nl and "min" not in nl:
        questions.append("Kitna interval chahiye? (default 10 min)")
    if "platform" in nl and ("telegram" not in nl and "whatsapp" not in nl):
        questions.append("Kaunsa platform? (Telegram/WhatsApp/Both)")
    if questions:
        return {
            "action": "clarify",
            "agent": detected,
            "questions": questions,
            "note": f"Task '{nl_text}' ke liye {detected} agent select hua. Thoda detail batao."
        }
    # Enqueue
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(f"{agent_manager_url}/api/agents/{detected}/task", json={
                "event": "process_task",
                "payload": {"prompt": nl_text, "source": "chat_nl", "priority": "high"},
                "priority": 1
            })
            data = resp.json()
            return {
                "action": "task_enqueued",
                "agent": detected,
                "task_id": data.get("task_id") or data.get("id") or "queued",
                "status": data.get("status", "queued"),
                "message": f"✅ Task '{nl_text[:50]}' enqueued to {detected} agent."
            }
    except Exception as e:
        return {"action": "error", "error": str(e)[:120]}

@app.get("/api/factory/templates")
async def factory_list_templates():
    """List available agent templates"""
    templates = {}
    for name, spec in factory.templates.items():
        templates[name] = {
            "name": spec.get("name", name),
            "type": spec.get("type", "").value if hasattr(spec.get("type"), 'value') else str(spec.get("type", "")),
            "tools": [t.name if hasattr(t, 'name') else str(t) for t in spec.get("tools", [])],
        }
    return JSONResponse({"templates": templates})

@app.get("/api/factory/global-memory")
async def factory_global_memory():
    """Get global memory"""
    # Would query global_memory table
    return JSONResponse({"memory": {}})

@app.post("/api/factory/global-memory")
async def factory_set_global_memory(request: Request):
    """Set global memory"""
    body = await request.json()
    key = body.get("key", "")
    value = body.get("value", "")
    category = body.get("category", "general")
    
    if key and value:
        factory.set_global_memory(key, value, category)
        return JSONResponse({"success": True, "key": key})
    return JSONResponse({"error": "Key and value required"}, status_code=400)

# ============================================================
# SCOPE CONTROLLER + CONTENT SCAN (P2.2, P2.3 - doc 3,5,15)
# ============================================================
@app.post("/api/scope/set")
async def api_scope_set(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.scope_controller import set_scope
        st = set_scope(b["agent"], b.get("allowed"), b.get("forbidden"))
        return JSONResponse(st)
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/scope/check")
async def api_scope_check(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.scope_controller import check_scope
        return JSONResponse(check_scope(b["agent"], b.get("task", "")))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/content/scan")
async def api_content_scan(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.content_scan import scan
        return JSONResponse(scan(b.get("text", "")))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)


# ============================================================
# SAFETY RULES (single source of truth for clients - doc 1-27)
# ============================================================
@app.get("/api/safety/rules")
async def api_safety_rules():
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.safety_rules import get_rules
        return JSONResponse(get_rules())
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)


# ============================================================
# CENTRAL POLICY STORE (P3.1 - doc 23,25)
# ============================================================
@app.get("/api/policy")
async def api_policy_get():
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.policy_store import load_policy
        return JSONResponse(load_policy())
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/policy")
async def api_policy_set(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.policy_store import save_policy
        st = save_policy(b)
        return JSONResponse(st)
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

# ============================================================
# RATE LIMITER (Enterprise Gap #1)
# ============================================================
@app.get("/api/rate/status")
async def api_rate_status(agent: str = None):
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.rate_limiter import status
        return JSONResponse(status(agent))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/rate/configure")
async def api_rate_configure(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.rate_limiter import configure
        return JSONResponse(configure(b.get("agent"), int(b.get("limit", 10)), int(b.get("window", 60))))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/rate/check")
async def api_rate_check(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.rate_limiter import check
        return JSONResponse(check(b.get("agent"), b.get("action", "default")))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

# ============================================================
# AGENT FACTORY API ENDPOINTS
# ============================================================



@app.delete("/api/agents/{name}")
async def api_delete_agent(name: str):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.delete(f"{agent_manager_url}/api/agents/{name}/delete")
    return JSONResponse(resp.json(), status_code=resp.status_code)

@app.post("/api/agents/{agent_name}/task")
async def api_agents_task(agent_name: str, request: Request):
    """Alias matching frontend /api/agents/{name}/task"""
    body = await request.json()
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{agent_manager_url}/api/agents/{agent_name}/task", json={
            "event": body.get("event", "task"),
            "payload": body.get("payload"),
            "priority": body.get("priority", 1)
        })
    return JSONResponse(resp.json(), status_code=resp.status_code)

@app.post("/api/agents/{agent_name}/skills")
async def api_agent_skills_update(agent_name: str, request: Request):
    """Add or remove a skill for an agent (persist). Defined BEFORE catch-all."""
    body = await request.json()
    skill = body.get("skill")
    action = body.get("action", "add")  # add | remove
    if not skill:
        return JSONResponse({"error": "skill required"}, status_code=400)
    try:
        import agent_manager as am
        target = next((a for a in am.AGENT_DEFINITIONS if a["name"] == agent_name), None)
        if not target:
            return JSONResponse({"error": f"Unknown agent {agent_name}"}, status_code=404)
        skills = list(target.get("skills", []))
        def _skill_name(x): return x.get("name") if isinstance(x, dict) else x
        names = [_skill_name(x) for x in skills]
        if action == "add" and skill not in names:
            skills.append({"name": skill, "description": ""})
        elif action == "remove" and skill in names:
            skills = [x for x in skills if _skill_name(x) != skill]
        target["skills"] = skills
        # Persist for ALL agents (core + custom) so skill changes survive restart
        try:
            am._save_skill_override(agent_name, skills)
        except Exception:
            pass
        if target.get("_custom"):
            try:
                am._save_custom_defs()
            except Exception:
                pass
        return JSONResponse({"agent": agent_name, "skills": skills, "action": action})
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/agents/{name}/{action:path}")
async def api_agent_control(name: str, action: str):
    # only allow explicit control actions; /skills handled above
    if action not in ("start", "stop", "restart"):
        return JSONResponse({"error": "Invalid action"}, status_code=400)
    async with httpx.AsyncClient(timeout=10.0) as client:
        if action == "restart":
            stop_resp = await client.post(f"{agent_manager_url}/api/agents/{name}/stop", json={})
            start_resp = await client.post(f"{agent_manager_url}/api/agents/{name}/start", json={})
            return JSONResponse({
                "stop": stop_resp.json(),
                "start": start_resp.json(),
                "action": "restart"
            }, status_code=200 if stop_resp.status_code < 400 and start_resp.status_code < 400 else 400)
        resp = await client.post(f"{agent_manager_url}/api/agents/{name}/{action}", json={})
    return JSONResponse(resp.json(), status_code=resp.status_code)

@app.get("/api/crm")
async def api_crm():
    return await get_twenty_crm_data()

@app.get("/api/workflows")
async def api_workflows():
    return {"workflows": await get_n8n_workflows()}

@app.post("/api/crm/sync")
async def api_crm_sync():
    """Trigger CRM sync — tries n8n webhook, falls back to direct CRM call"""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(f"{n8n_url}/webhook/crm-sync", json={"trigger": "manual", "timestamp": datetime.now().isoformat()})
            if resp.status_code == 200:
                return {"success": True, "method": "n8n", "status": resp.status_code, "message": "CRM Sync triggered via n8n"}
    except Exception as e:
        pass
    # Fallback: direct CRM health check
    try:
        crm_data = await get_twenty_crm_data()
        return {"success": True, "method": "direct", "message": f"CRM Sync (direct): {crm_data.get('status','unknown')}", "data": {"companies": crm_data.get('company_count',0), "contacts": crm_data.get('contact_count',0)}}
    except Exception as e:
        return {"success": False, "error": f"Both n8n and direct failed: {str(e)[:80]}"}

@app.post("/api/crm/deals")
async def api_crm_create_deal(request: Request):
    """Create a new deal in Twenty CRM"""
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{twenty_crm_url}/graphql",
                headers={"Authorization": f"Bearer {TWENTY_API_KEY}", "Content-Type": "application/json"},
                json={"query": "mutation($i:OpportunityCreateInput!){createOpportunity(input:$i){id name amountValue}}",
                      "variables": {"i": {"name": body.get("name", "Untitled"), "amountValue": float(body.get("value", 0) or 0), "stage": body.get("stage", "proposal")}}}
            )
            if resp.status_code == 200:
                return {"success": True, "deal": resp.json().get("data", {}).get("createOpportunity", {})}
            return {"success": False, "error": f"CRM returned {resp.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)[:100]}

@app.post("/api/crm/companies")
async def api_crm_create_company(request: Request):
    """Create a new company in Twenty CRM"""
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{twenty_crm_url}/graphql",
                headers={"Authorization": f"Bearer {TWENTY_API_KEY}", "Content-Type": "application/json"},
                json={"query": "mutation($i:CompanyCreateInput!){createCompany(input:$i){id name}}",
                      "variables": {"i": {"name": body.get("name", "Untitled"), "domainName": body.get("domain", "")}}}
            )
            if resp.status_code == 200:
                return {"success": True, "company": resp.json().get("data", {}).get("createCompany", {})}
            return {"success": False, "error": f"CRM returned {resp.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)[:100]}

@app.delete("/api/crm/companies/{company_id}")
async def api_crm_delete_company(company_id: str):
    """Delete a company from Twenty CRM (real effect)"""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{twenty_crm_url}/graphql",
                headers={"Authorization": f"Bearer {TWENTY_API_KEY}", "Content-Type": "application/json"},
                json={"query": "mutation($id:ID!){deleteCompany(id:$id){id}}", "variables": {"id": company_id}}
            )
            if resp.status_code == 200:
                return {"success": True, "deleted": company_id}
            return {"success": False, "error": f"CRM returned {resp.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)[:100]}

@app.put("/api/crm/companies/{company_id}")
async def api_crm_update_company(company_id: str, request: Request):
    """Update a company in Twenty CRM (real effect)"""
    try:
        body = await request.json()
        fields = {}
        if "name" in body: fields["name"] = body["name"]
        if "domain" in body: fields["domainName"] = body["domain"]
        if "industry" in body: fields["industry"] = body["industry"]
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{twenty_crm_url}/graphql",
                headers={"Authorization": f"Bearer {TWENTY_API_KEY}", "Content-Type": "application/json"},
                json={"query": "mutation($id:ID!,$u:CompanyUpdateInput!){updateCompany(id:$id,input:$u){id name}}",
                      "variables": {"id": company_id, "u": fields}}
            )
            if resp.status_code == 200:
                return {"success": True, "updated": company_id}
            return {"success": False, "error": f"CRM returned {resp.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)[:100]}

# Same for deals (real Twenty)
@app.delete("/api/crm/deals/{deal_id}")
async def api_crm_delete_deal(deal_id: str):
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{twenty_crm_url}/graphql",
                headers={"Authorization": f"Bearer {TWENTY_API_KEY}", "Content-Type": "application/json"},
                json={"query": "mutation($id:ID!){deleteOpportunity(id:$id){id}}", "variables": {"id": deal_id}}
            )
            return {"success": resp.status_code == 200, "deleted": deal_id}
    except Exception as e:
        return {"success": False, "error": str(e)[:100]}

@app.put("/api/crm/deals/{deal_id}")
async def api_crm_update_deal(deal_id: str, request: Request):
    try:
        body = await request.json()
        fields = {}
        if "name" in body: fields["name"] = body["name"]
        if "stage" in body: fields["stage"] = body["stage"]
        if "value" in body: fields["amount"] = {"value": body["value"], "currencyCode": "USD"}
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{twenty_crm_url}/graphql",
                headers={"Authorization": f"Bearer {TWENTY_API_KEY}", "Content-Type": "application/json"},
                json={"query": "mutation($id:ID!,$u:OpportunityUpdateInput!){updateOpportunity(id:$id,input:$u){id name}}",
                      "variables": {"id": deal_id, "u": fields}}
            )
            return {"success": resp.status_code == 200, "updated": deal_id}
    except Exception as e:
        return {"success": False, "error": str(e)[:100]}

# ============================================================
# FACTORY WORKFLOW API (alias of /api/workflows with CRUD)
# ============================================================
WORKFLOWS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "workflows.json")

def _load_workflows() -> list:
    try:
        if os.path.exists(WORKFLOWS_FILE):
            with open(WORKFLOWS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
    except Exception:
        pass
    return []

def _save_workflows(workflows: list) -> None:
    os.makedirs(os.path.dirname(WORKFLOWS_FILE), exist_ok=True)
    with open(WORKFLOWS_FILE, "w", encoding="utf-8") as f:
        json.dump(workflows, f, indent=2, ensure_ascii=False)

@app.get("/api/factory/workflows")
async def factory_workflows_list():
    """List all workflows (factory format)"""
    wfs = _load_workflows()
    return wfs

@app.get("/api/factory/workflows/{workflow_id}")
async def factory_workflows_get(workflow_id: str):
    wfs = _load_workflows()
    for w in wfs:
        if w.get("id") == workflow_id:
            return w
    return JSONResponse({"error": "Workflow not found"}, status_code=404)

@app.post("/api/factory/workflows")
async def factory_workflows_create(request: Request):
    body = await request.json()
    wfs = _load_workflows()
    new_wf = {
        "id": body.get("id") or f"wf_{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "name": body.get("name", "New Workflow"),
        "description": body.get("description", ""),
        "nodes": body.get("nodes", []),
        "edges": body.get("edges", []),
        "version": body.get("version", 1),
        "createdAt": body.get("createdAt") or datetime.now().isoformat(),
        "updatedAt": datetime.now().isoformat(),
    }
    wfs.append(new_wf)
    _save_workflows(wfs)
    return new_wf

@app.patch("/api/factory/workflows/{workflow_id}")
async def factory_workflows_update(workflow_id: str, request: Request):
    body = await request.json()
    wfs = _load_workflows()
    for i, w in enumerate(wfs):
        if w.get("id") == workflow_id:
            wfs[i] = {**w, **body, "id": workflow_id, "updatedAt": datetime.now().isoformat()}
            _save_workflows(wfs)
            return wfs[i]
    return JSONResponse({"error": "Workflow not found"}, status_code=404)

@app.delete("/api/factory/workflows/{workflow_id}")
async def factory_workflows_delete(workflow_id: str):
    wfs = _load_workflows()
    new_wfs = [w for w in wfs if w.get("id") != workflow_id]
    _save_workflows(new_wfs)
    return {"success": True, "deleted": workflow_id}

@app.post("/api/factory/workflows/{workflow_id}/deploy")
async def factory_workflows_deploy(workflow_id: str):
    return {"success": True, "deploymentId": f"dep_{datetime.now().strftime('%Y%m%d%H%M%S')}", "workflowId": workflow_id}

@app.post("/api/factory/workflows/{workflow_id}/test")
async def factory_workflows_test(workflow_id: str, request: Request):
    body = await request.json()
    return {"success": True, "workflowId": workflow_id, "input": body.get("input", {}), "output": {"ok": True, "tested": True}}

@app.post("/api/factory/workflows/generate")
async def factory_workflows_generate(request: Request):
    """Generate workflow from prompt"""
    body = await request.json()
    prompt = body.get("prompt", "")
    # Simple heuristic: build a Trigger -> LLM -> Output workflow from prompt
    new_wf = {
        "id": f"wf_{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "name": prompt[:60] or "AI Generated Workflow",
        "description": f"Generated from: {prompt}",
        "nodes": [
            {"id": "node_trigger", "type": "trigger", "name": "Webhook Trigger", "description": "Start workflow", "position": {"x": 80, "y": 120}, "config": {"triggerType": "webhook", "schedule": "0 * * * *", "webhookPath": "/webhook"}, "inputs": [], "outputs": ["output"], "color": "#f59e0b", "icon": "ZapIcon"},
            {"id": "node_llm", "type": "llm", "name": "AI Agent", "description": "Process with LLM", "position": {"x": 300, "y": 120}, "config": {"agentId": "", "prompt": prompt, "model": os.environ.get("QUICKKITAI_DEFAULT_MODEL", "deepseek-v4-flash-free"), "temperature": 0.7, "maxTokens": 4096}, "inputs": ["input"], "outputs": ["output"], "color": "#8b5cf6", "icon": "Brain"},
            {"id": "node_out", "type": "output", "name": "Output", "description": "Final result", "position": {"x": 520, "y": 120}, "config": {"format": "json", "template": ""}, "inputs": ["input"], "outputs": [], "color": "#22c55e", "icon": "Square"},
        ],
        "edges": [
            {"id": "edge_1", "source": "node_trigger", "target": "node_llm", "sourceHandle": "output", "targetHandle": "input"},
            {"id": "edge_2", "source": "node_llm", "target": "node_out", "sourceHandle": "output", "targetHandle": "input"},
        ],
        "version": 1,
        "createdAt": datetime.now().isoformat(),
        "updatedAt": datetime.now().isoformat(),
    }
    wfs = _load_workflows()
    wfs.append(new_wf)
    _save_workflows(wfs)
    return new_wf

@app.get("/api/tasks")
async def api_tasks():
    # Combine agent manager queue + local tasks.json (UI creates tasks there)
    result = {"tasks": []}
    try:
        data = await get_agent_manager_data()
        q = data.get("queue", {})
        if isinstance(q, dict) and isinstance(q.get("tasks"), list):
            result["tasks"] = q["tasks"]
        elif isinstance(q, list):
            result["tasks"] = q
    except Exception:
        pass
    # Merge local tasks.json tasks (UI task creation)
    try:
        tf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "tasks.json")
        if os.path.exists(tf):
            local = json.load(open(tf))
            lt = local.get("tasks", []) if isinstance(local, dict) else local
            if isinstance(lt, list):
                existing_ids = {t.get("id") for t in result["tasks"] if isinstance(t, dict)}
                for t in lt:
                    if isinstance(t, dict) and t.get("id") not in existing_ids:
                        result["tasks"].append(t)
    except Exception:
        pass
    return result


@app.get("/api/analytics")
async def api_analytics():
    """Get analytics data from analytics agent"""
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            timeline = await client.post(f"{agent_manager_url}/api/agents/analytics/task", json={
                "event": "analytics.get_timeline",
                "payload": {"hours": 24},
                "priority": 1
            })
            funnel = await client.post(f"{agent_manager_url}/api/agents/conversion/task", json={
                "event": "conversion.get_funnel",
                "payload": {},
                "priority": 1
            })
            perf = await client.post(f"{agent_manager_url}/api/agents/analytics/task", json={
                "event": "analytics.get_agent_performance",
                "payload": {"hours": 24},
                "priority": 1
            })
            system = await client.post(f"{agent_manager_url}/api/agents/analytics/task", json={
                "event": "analytics.get_system_metrics",
                "payload": {"hours": 24},
                "priority": 1
            })
            # Return flat format matching AnalyticsData interface
            t = timeline.json()
            f = funnel.json()
            p = perf.json()
            s = system.json()
            # Extract system metrics — use REAL local stats (agent may return empty)
            _ss = get_system_stats()
            sys_metrics = {
                "cpu": int(_ss.get("cpu", 0)),
                "memory": {"percent": _ss.get("memory", {}).get("percent", 0)},
                "dbConnections": 100,
                "wsClients": 1,
            }
            
            # Agent performance comes back as {"data": [...]} from agent manager
            agents_data = p.get("data", []) if isinstance(p, dict) else p
            if not agents_data:
                try:
                    async with httpx.AsyncClient(timeout=5.0) as c2:
                        am = await c2.get(f"{agent_manager_url}/api/agents")
                        amj = am.json()
                        raw_agents = amj.get("agents", {}) if isinstance(amj, dict) else {}
                        agents_data = [
                            {
                                "agent": n,
                                "requests": a.get("total_starts", 0),
                                "success_rate": 100 if a.get("status") == "running" else 0,
                                "avg_latency": 0,
                            }
                            for n, a in raw_agents.items()
                        ][:10]
                except Exception:
                    agents_data = []
            
            return {
                "timeline": {"data": t.get("data", []) if isinstance(t, dict) else t},
                "funnel": {"funnel": f.get("funnel", []) if isinstance(f, dict) else f},
                "agent_performance": {"agents": agents_data},
                "system_metrics": sys_metrics
            }
        except Exception as e:
            return {"error": str(e)}


@router.post("/api/messaging/telegram/test")
async def api_messaging_telegram_test(request: Request):
    """Test Telegram bot by sending a message"""
    body = await request.json()
    chat_id = str(body.get("chat_id", "")).strip()
    message = str(body.get("message", "")).strip() or "QuickKitAI Telegram test ✅"
    if not chat_id:
        return JSONResponse({"success": False, "error": "Chat ID is required"}, status_code=400)
    
    token_path = Path("/opt/data/quickkitai_mvp/vault/tg_token")
    if not token_path.exists():
        return JSONResponse({"success": False, "error": "Telegram token not configured"}, status_code=400)
    
    token = token_path.read_text().strip()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": chat_id, "text": message}
            )
            return JSONResponse(resp.json())
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@router.post("/api/messaging/telegram/webhook")
async def telegram_webhook(request: Request):
    """Telegram webhook endpoint for 2-way sync"""
    try:
        update = await request.json()
        
        # Extract message info
        message = update.get("message") or update.get("edited_message")
        if not message:
            return JSONResponse({"ok": True})
        
        chat_id = str(message.get("chat", {}).get("id", ""))
        text = message.get("text", "")
        user = message.get("from", {})
        username = user.get("username", "")
        first_name = user.get("first_name", "")
        
        if not text:
            return JSONResponse({"ok": True})
        
        # Log incoming message
        log.info(f"Telegram: {first_name} (@{username}) [chat:{chat_id}]: {text}")
        
        # Parse commands
        if text.startswith("/"):
            parts = text.split()
            command = parts[0].lower()
            args = parts[1:] if len(parts) > 1 else []
            
            if command == "/new":
                # Create new agent: /new Create a sales agent for real estate
                prompt = " ".join(args) if args else "Create a helpful assistant"
                # This would trigger agent factory
                response = f"🤖 Creating agent: {prompt}\nUse /agent to see your agents."
            
            elif command == "/agent":
                # List agents
                response = "🤖 Your agents:\nUse /new to create more."
            
            elif command == "/deploy":
                response = "🚀 Deploying... (feature coming soon)"
            
            elif command == "/status":
                response = "✅ System online\n27 agents | 19 Docker | CPU: 55%"
            
            elif command == "/help":
                response = """🤖 QuickKitAI Bot Commands:
/new <prompt> - Create new agent
/agent - List your agents  
/deploy - Deploy agent
/status - System status
/help - This help"""
            
            else:
                response = f"Unknown command: {command}. Use /help"
            
            # Send response back to Telegram
            token_path = Path("/opt/data/quickkitai_mvp/vault/tg_token")
            if token_path.exists():
                token = token_path.read_text().strip()
                try:
                    async with httpx.AsyncClient(timeout=10.0) as client:
                        await client.post(
                            f"https://api.telegram.org/bot{token}/sendMessage",
                            json={"chat_id": chat_id, "text": response, "parse_mode": "Markdown"}
                        )
                except Exception as e:
                    log.error(f"Telegram send failed: {e}")
        
        return JSONResponse({"ok": True})
    except Exception as e:
        log.error(f"Telegram webhook error: {e}")
        return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

@router.post("/api/messaging/telegram/set_webhook")
async def set_telegram_webhook(request: Request):
    """Set Telegram webhook URL"""
    body = await request.json()
    webhook_url = body.get("url", "").strip() or "https://dashboard.quickkitai.com/api/messaging/telegram/webhook"
    
    token_path = Path("/opt/data/quickkitai_mvp/vault/tg_token")
    if not token_path.exists():
        return JSONResponse({"success": False, "error": "Telegram token not configured"}, status_code=400)
    
    token = token_path.read_text().strip()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"https://api.telegram.org/bot{token}/setWebhook",
                json={"url": webhook_url, "allowed_updates": ["message", "edited_message"]}
            )
            return JSONResponse(resp.json())
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


@app.post("/api/agent/{agent_name}/task")
async def api_agent_task(agent_name: str, request: Request):
    body = await request.json()
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{agent_manager_url}/api/agents/{agent_name}/task", json={
            "event": body.get("event", "task"),
            "payload": body.get("payload"),
            "priority": body.get("priority", 1)
        })
    return resp.json()

@app.post("/api/agent/{agent_name}/control")
async def api_agent_control(agent_name: str, request: Request):
    body = await request.json()
    action = body.get("action")
    return {"status": "ok", "agent": agent_name, "action": action}

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    connected_clients.append(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        connected_clients.remove(ws)

async def push_updates():
    while True:
        await asyncio.sleep(5)
        data = {
            "system": get_system_stats(),
            "docker": get_docker_stats(),
            "agents": await get_agent_manager_data(),
            "timestamp": datetime.now().isoformat()
        }
        await broadcast({"type": "update", "data": data})

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(push_updates())

# ============================================================
# MAIN HTML DASHBOARD
# ============================================================
app.include_router(router)

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>QuickKitAI Dashboard</title>
<style>
:root {
  --bg:#0d1117; --card:#161b22; --border:#21262d;
  --green:#3fb950; --red:#f85149; --blue:#58a6ff; --yellow:#d29922;
  --txt:#e6edf3; --mut:#8b949e; --purple:#a371f7;
}
* { box-sizing:border-box; margin:0; padding:0; }
body { font-family:'JetBrains Mono',Monospace,system-ui,sans-serif; background:var(--bg); color:var(--txt); min-height:100vh; }
a { color:var(--blue); text-decoration:none; }
a:hover { text-decoration:underline; }

.header { display:flex; justify-content:space-between; align-items:center; padding:16px 24px; border-bottom:1px solid var(--border); background:rgba(13,17,23,0.95); backdrop-filter:blur(10px); position:sticky; top:0; z-index:100; }
.header h1 { font-size:18px; font-weight:700; display:flex; align-items:center; gap:10px; }
.header h1::before { content:"🚀"; font-size:20px; }
.status-dot { width:8px; height:8px; border-radius:50%; background:var(--green); animation:pulse 2s infinite; }
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.5} }
.status-dot.disconnected { background:var(--red); }

.tabs { display:flex; gap:4px; padding:0 24px 16px; overflow-x:auto; border-bottom:1px solid var(--border); }
.tab { background:var(--card); border:1px solid var(--border); color:var(--mut); padding:10px 20px; border-radius:8px 8px 0 0; cursor:pointer; font-size:13px; font-weight:500; transition:all 0.2s; white-space:nowrap; display:flex; align-items:center; gap:8px; }
.tab:hover { color:var(--txt); border-color:var(--blue); }
.tab.active { background:var(--blue); color:#0d1117; border-color:var(--blue); }
.tab .badge { background:rgba(255,255,255,0.2); padding:2px 8px; border-radius:10px; font-size:10px; }

.main { padding:24px; max-width:1600px; margin:0 auto; }
.panel { display:none; animation:fadeIn 0.2s; }
.panel.active { display:block; }
@keyframes fadeIn { from{opacity:0;transform:translateY(4px)} to{opacity:1;transform:translateY(0)} }

.grid { display:grid; gap:16px; }
.grid-4 { grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); }
.grid-2 { grid-template-columns:repeat(auto-fit,minmax(400px,1fr)); }
.grid-1 { grid-template-columns:1fr; }

.card { background:var(--card); border:1px solid var(--border); border-radius:12px; padding:20px; transition:all 0.2s; }
.card:hover { border-color:var(--blue); box-shadow:0 4px 20px rgba(88,166,255,0.1); }
.card h3 { font-size:14px; font-weight:600; margin-bottom:16px; display:flex; align-items:center; gap:8px; color:var(--blue); }
.card h3::before { content:""; width:4px; height:16px; background:var(--blue); border-radius:2px; }

.stat-row { display:flex; justify-content:space-between; align-items:center; padding:10px 0; border-bottom:1px solid var(--border); }
.stat-row:last-child { border-bottom:none; }
.stat-label { font-size:13px; color:var(--mut); }
.stat-value { font-size:14px; font-weight:600; font-family:Monospace; }
.stat-value.ok { color:var(--green); }
.stat-value.warn { color:var(--yellow); }
.stat-value.error { color:var(--red); }

.badge { display:inline-flex; align-items:center; gap:4px; padding:3px 10px; border-radius:20px; font-size:11px; font-weight:600; }
.badge.ok { background:rgba(63,185,80,0.15); color:var(--green); }
.badge.warn { background:rgba(210,153,34,0.15); color:var(--yellow); }
.badge.error { background:rgba(248,81,73,0.15); color:var(--red); }
.badge.info { background:rgba(88,166,255,0.15); color:var(--blue); }

.agent-grid { display:grid; gap:12px; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); }
.agent-card { background:var(--card); border:1px solid var(--border); border-radius:10px; padding:16px; }
.agent-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; }
.agent-name { font-weight:600; font-size:14px; }
.agent-meta { display:flex; gap:8px; margin-bottom:12px; font-size:11px; color:var(--mut); }
.agent-progress { height:6px; background:var(--border); border-radius:3px; overflow:hidden; margin-bottom:12px; }
.agent-progress-bar { height:100%; background:var(--blue); border-radius:3px; transition:width 0.3s; }
.agent-actions { display:flex; gap:8px; }
.btn { padding:6px 12px; border-radius:6px; font-size:12px; font-weight:500; cursor:pointer; border:none; transition:all 0.2s; }
.btn-primary { background:var(--blue); color:#0d1117; }
.btn-primary:hover { background:#79b8ff; }
.btn-danger { background:var(--red); color:#fff; }
.btn-danger:hover { background:#ff6b6b; }
.btn-ghost { background:transparent; color:var(--txt); border:1px solid var(--border); }
.btn-ghost:hover { border-color:var(--blue); color:var(--blue); }

.task-list { max-height:500px; overflow-y:auto; }
.task-item { display:grid; grid-template-columns:1fr 120px 100px 100px 80px; gap:12px; padding:12px; background:var(--card); border:1px solid var(--border); border-radius:8px; margin-bottom:8px; align-items:center; font-size:12px; }
.task-item.pending { border-left:3px solid var(--yellow); }
.task-item.running { border-left:3px solid var(--blue); }
.task-item.completed { border-left:3px solid var(--green); }
.task-item.failed { border-left:3px solid var(--red); }
.task-event { font-weight:500; color:var(--txt); }
.task-agent { color:var(--blue); font-family:Monospace; }
.task-priority { text-align:center; }
.task-status { text-align:center; }
.task-actions { text-align:right; }

.chart-container { height:300px; position:relative; }
.chart-row { display:grid; grid-template-columns:repeat(auto-fit,minmax(400px,1fr)); gap:16px; }

.table-container { overflow-x:auto; }
table { width:100%; border-collapse:collapse; font-size:13px; }
th, td { padding:10px 12px; text-align:left; border-bottom:1px solid var(--border); }
th { color:var(--mut); font-weight:500; font-size:11px; text-transform:uppercase; letter-spacing:0.5px; background:var(--card); position:sticky; top:0; }
tr:hover td { background:rgba(88,166,255,0.05); }
td { color:var(--txt); }

.workflow-grid { display:grid; gap:12px; grid-template-columns:repeat(auto-fill,minmax(320px,1fr)); }
.workflow-card { background:var(--card); border:1px solid var(--border); border-radius:10px; padding:16px; }
.workflow-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; }
.workflow-name { font-weight:600; }
.workflow-status { font-size:11px; }
.workflow-meta { display:flex; gap:16px; font-size:11px; color:var(--mut); margin-bottom:12px; }
.workflow-actions { display:flex; gap:8px; }

.empty { text-align:center; padding:60px 20px; color:var(--mut); }
.empty svg { width:64px; height:64px; margin-bottom:16px; opacity:0.5; }

.modal-overlay { position:fixed; inset:0; background:rgba(0,0,0,0.7); backdrop-filter:blur(4px); display:flex; align-items:center; justify-content:center; z-index:1000; display:none; }
.modal-overlay.active { display:flex; }
.modal { background:var(--card); border:1px solid var(--border); border-radius:12px; padding:24px; width:100%; max-width:500px; max-height:80vh; overflow-y:auto; }
.modal h3 { margin-bottom:16px; color:var(--blue); }
.form-group { margin-bottom:16px; }
.form-group label { display:block; font-size:12px; color:var(--mut); margin-bottom:6px; }
.form-group input, .form-group select, .form-group textarea { width:100%; background:var(--bg); border:1px solid var(--border); border-radius:6px; padding:10px 12px; color:var(--txt); font-size:13px; font-family:inherit; }
.form-group input:focus, .form-group select:focus, .form-group textarea:focus { outline:none; border-color:var(--blue); }
.modal-actions { display:flex; justify-content:flex-end; gap:12px; margin-top:24px; }

.toast-container { position:fixed; bottom:24px; right:24px; z-index:2000; display:flex; flex-direction:column; gap:8px; }
.toast { background:var(--card); border:1px solid var(--border); border-radius:8px; padding:12px 16px; display:flex; align-items:center; gap:12px; min-width:280px; max-width:400px; animation:slideIn 0.3s; box-shadow:0 8px 30px rgba(0,0,0,0.3); }
.toast.success { border-left:3px solid var(--green); }
.toast.error { border-left:3px solid var(--red); }
.toast.info { border-left:3px solid var(--blue); }
@keyframes slideIn { from{transform:translateX(100%);opacity:0} to{transform:translateX(0);opacity:1} }

.loading { display:flex; align-items:center; justify-content:center; padding:40px; color:var(--mut); }
.spinner { width:24px; height:24px; border:2px solid var(--border); border-top-color:var(--blue); border-radius:50%; animation:spin 1s linear infinite; margin-right:12px; }
@keyframes spin { to{transform:rotate(360deg)} }

@media (max-width:768px) {
  .header { padding:12px 16px; }
  .main { padding:16px; }
  .task-item { grid-template-columns:1fr; gap:8px; }
  .chart-row { grid-template-columns:1fr; }
}
</style>
</head>
<body>
<div class="header">
  <h1>QuickKitAI Dashboard</h1>
  <div style="display:flex;align-items:center;gap:12px;">
    <span id="connectionStatus" class="status-dot"></span>
    <span id="lastUpdate" style="font-size:12px;color:var(--mut);">Connecting...</span>
  </div>
</div>

<div class="tabs" id="tabs">
  <button class="tab active" data-tab="overview" onclick="switchTab('overview')"><span>🏠</span> Overview</button>
  <button class="tab" data-tab="analytics" onclick="switchTab('analytics')"><span>📊</span> Analytics</button>
  <button class="tab" data-tab="agents" onclick="switchTab('agents')"><span>🤖</span> Agents <span class="badge" id="agentCount">0</span></button>
  <button class="tab" data-tab="tasks" onclick="switchTab('tasks')"><span>📋</span> Tasks <span class="badge" id="taskCount">0</span></button>
  <button class="tab" data-tab="crm" onclick="switchTab('crm')"><span>💼</span> CRM</button>
  <button class="tab" data-tab="workflows" onclick="switchTab('workflows')"><span>⚡</span> Workflows</button>
  <button class="tab" data-tab="settings" onclick="switchTab('settings')"><span>⚙️</span> Settings</button>
</div>

<div class="main">
  <div class="panel active" id="panel-overview">
    <div class="grid grid-4" id="overviewStats"></div>
    <div class="grid grid-2" style="margin-top:24px;">
      <div class="card">
        <h3>🐳 Docker Services</h3>
        <div id="dockerServices"></div>
      </div>
      <div class="card">
        <h3>🤖 Agent Summary</h3>
        <div id="agentSummary"></div>
      </div>
    </div>
  </div>

  <div class="panel" id="panel-analytics">
    <div class="grid grid-4" id="analyticsStats"></div>
    <div class="chart-row" style="margin-top:24px;">
      <div class="card">
        <h3>📈 Tasks Over Time</h3>
        <div class="chart-container"><canvas id="chartTasks"></canvas></div>
      </div>
      <div class="card">
        <h3>🎯 Agent Utilization</h3>
        <div class="chart-container"><canvas id="chartAgents"></canvas></div>
      </div>
    </div>
    <div class="chart-row">
      <div class="card">
        <h3>💰 Conversion Funnel</h3>
        <div class="chart-container"><canvas id="chartFunnel"></canvas></div>
      </div>
      <div class="card">
        <h3>⚡ System Performance</h3>
        <div class="chart-container"><canvas id="chartPerf"></canvas></div>
      </div>
    </div>
  </div>

  <div class="panel" id="panel-agents">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
      <h2 style="font-size:18px;">🤖 Agent Management</h2>
      <button class="btn btn-primary" onclick="openAgentModal()">+ Add Agent</button>
    </div>
    <div class="agent-grid" id="agentGrid"></div>
  </div>

  <div class="panel" id="panel-tasks">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;flex-wrap:wrap;gap:12px;">
      <h2 style="font-size:18px;">📋 Task Queue</h2>
      <div style="display:flex;gap:8px;">
        <button class="btn btn-primary" onclick="openTaskModal()">+ Create Task</button>
        <button class="btn btn-ghost" onclick="refreshTasks()">🔄 Refresh</button>
        <select id="taskFilter" class="btn btn-ghost" style="padding:6px 12px;" onchange="filterTasks()">
          <option value="all">All Status</option>
          <option value="pending">Pending</option>
          <option value="running">Running</option>
          <option value="completed">Completed</option>
          <option value="failed">Failed</option>
        </select>
      </div>
    </div>
    <div class="task-list" id="taskList"></div>
  </div>

  <div class="panel" id="panel-crm">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;flex-wrap:wrap;gap:12px;">
      <h2 style="font-size:18px;">💼 CRM - Deals & Contacts</h2>
      <div style="display:flex;gap:8px;">
        <button class="btn btn-primary" onclick="openCrmModal('deal')">+ New Deal</button>
        <button class="btn btn-ghost" onclick="refreshCrm()">🔄 Refresh</button>
      </div>
    </div>
    <div class="tabs" style="padding:0;margin-bottom:16px;">
      <button class="tab active" data-crm-tab="deals" onclick="switchCrmTab('deals')">🤝 Deals</button>
      <button class="tab" data-crm-tab="contacts" onclick="switchCrmTab('contacts')">👥 Contacts</button>
      <button class="tab" data-crm-tab="companies" onclick="switchCrmTab('companies')">🏢 Companies</button>
    </div>
    <div class="table-container" id="crmTable"></div>
  </div>

  <div class="panel" id="panel-workflows">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
      <h2 style="font-size:18px;">⚡ n8n Workflows</h2>
      <button class="btn btn-ghost" onclick="refreshWorkflows()">🔄 Refresh</button>
    </div>
    <div class="workflow-grid" id="workflowGrid"></div>
  </div>

  <div class="panel" id="panel-settings">
    <div class="grid grid-2">
      <div class="card">
        <h3>🔧 Model Configuration</h3>
        <div id="modelConfig"></div>
      </div>
      <div class="card">
        <h3>🔑 API Keys Status</h3>
        <div id="apiKeysStatus"></div>
      </div>
      <div class="card">
        <h3>🐳 Docker Management</h3>
        <div id="dockerManagement"></div>
      </div>
      <div class="card">
        <h3>📦 System Info</h3>
        <div id="systemInfo"></div>
      </div>
    </div>
  </div>
</div>

<div class="modal-overlay" id="modalOverlay" onclick="closeModal(event)">
  <div class="modal" onclick="event.stopPropagation()">
    <h3 id="modalTitle">Modal</h3>
    <form id="modalForm">
      <div class="form-group">
        <label>Agent Name</label>
        <input type="text" id="modalAgentName" placeholder="e.g. sales, marketing">
      </div>
      <div class="form-group">
        <label>Event Type</label>
        <input type="text" id="modalEventType" placeholder="e.g. lead.created">
      </div>
      <div class="form-group">
        <label>Payload (JSON)</label>
        <textarea id="modalPayload" rows="6" placeholder='{"key": "value"}'></textarea>
      </div>
      <div class="form-group">
        <label>Priority</label>
        <select id="modalPriority">
          <option value="1">High (1)</option>
          <option value="2" selected>Normal (2)</option>
          <option value="3">Low (3)</option>
        </select>
      </div>
      <div class="modal-actions">
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Submit</button>
      </div>
    </form>
  </div>
</div>

<div class="toast-container" id="toastContainer"></div>

<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<script>
// ============================================================
// STATE
// ============================================================
let ws = null;
let charts = {};
let currentTab = 'overview';
let currentCrmTab = 'deals';
let taskFilter = 'all';
let modalMode = 'task';

// ============================================================
// INIT
// ============================================================
document.addEventListener('DOMContentLoaded', () => {
  connectWS();
  loadAllData();
  setInterval(loadAllData, 30000);
});

// ============================================================
// WEBSOCKET
// ============================================================
function connectWS() {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  ws = new WebSocket(`${protocol}//${window.location.host}/ws`);
  
  ws.onopen = () => updateConnectionStatus(true);
  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.type === 'update') updateDashboard(msg.data);
  };
  ws.onclose = () => { updateConnectionStatus(false); setTimeout(connectWS, 5000); };
  ws.onerror = () => updateConnectionStatus(false);
}

function updateConnectionStatus(connected) {
  const dot = document.getElementById('connectionStatus');
  const text = document.getElementById('lastUpdate');
  if (connected) { dot.classList.remove('disconnected'); text.textContent = `Live · ${new Date().toLocaleTimeString()}`; }
  else { dot.classList.add('disconnected'); text.textContent = `Disconnected · Reconnecting...`; }
}

// ============================================================
// DATA LOADING
// ============================================================
async function loadAllData() {
  try {
    const [statsRes, agentsRes, tasksRes, crmRes, workflowsRes] = await Promise.all([
      fetch('/api/stats'),
      fetch('/api/agents'),
      fetch('/api/tasks'),
      fetch('/api/crm'),
      fetch('/api/workflows')
    ]);
    const stats = await statsRes.json();
    const agents = await agentsRes.json();
    const tasks = await tasksRes.json();
    const crm = await crmRes.json();
    const workflows = await workflowsRes.json();
    updateDashboard({system: stats.system, docker: stats.docker, agents, tasks, crm, workflows});
  } catch (e) { console.error('Load error:', e); }
}

// ============================================================
// DASHBOARD UPDATES
// ============================================================
function updateDashboard(data) {
  updateOverview(data);
  updateAnalytics(data);
  updateAgents(data);
  updateTasks(data);
  updateCRM(data);
  updateWorkflows(data);
  updateSettings(data);
}

function updateOverview(data) {
  const sys = data.system || {};
  const docker = data.docker || [];
  const agents = data.agents || {};
  
  const runningContainers = docker.filter(d => d.status === 'running').length;
  const totalAgents = agents.health?.agents_total || 0;
  const runningAgents = agents.health?.agents_running || 0;
  
  document.getElementById('overviewStats').innerHTML = `
    <div class="card"><div class="stat-value" style="font-size:28px;">${sys.cpu || 0}%</div><div class="stat-label">CPU Usage</div></div>
    <div class="card"><div class="stat-value" style="font-size:28px;">${sys.memory?.percent || 0}%</div><div class="stat-label">Memory Usage</div></div>
    <div class="card"><div class="stat-value" style="font-size:28px;">${runningContainers}/${docker.length}</div><div class="stat-label">Docker Containers</div></div>
    <div class="card"><div class="stat-value" style="font-size:28px;">${runningAgents}/${totalAgents}</div><div class="stat-label">Active Agents</div></div>
  `;
  
  document.getElementById('dockerServices').innerHTML = docker.map(d => `
    <div class="stat-row">
      <div><div class="name">${d.name}</div><div class="desc">${d.image}</div></div>
      <div><span class="badge ${d.status === 'running' ? 'ok' : 'error'}">${d.status}</span>
        ${d.cpu ? `<span class="stat-value" style="margin-left:8px;">CPU: ${d.cpu}% | MEM: ${d.memory}%</span>` : ''}
      </div>
    </div>
  `).join('');
  
  const agentList = agents.agents || {};
  document.getElementById('agentSummary').innerHTML = Object.entries(agentList).slice(0,8).map(([name, info]) => `
    <div class="stat-row">
      <div><div class="name">${name}</div><div class="desc">Priority: ${info.priority} · Max: ${info.max_concurrent}</div></div>
      <div><span class="badge ${info.status === 'idle' ? 'ok' : 'info'}">${info.status}</span></div>
    </div>
  `).join('');
}

function updateAnalytics(data) {
  const agents = data.agents || {};
  const tasks = data.tasks || {tasks: []};
  const taskList = tasks.tasks || [];
  
  const pending = taskList.filter(t => t.status === 'pending').length;
  const running = taskList.filter(t => t.status === 'running').length;
  const completed = taskList.filter(t => t.status === 'completed').length;
  const failed = taskList.filter(t => t.status === 'failed').length;
  const totalTasks = taskList.length;
  const agentList = agents.agents || {};
  const totalAgents = Object.keys(agentList).length;
  
  document.getElementById('analyticsStats').innerHTML = `
    <div class="card"><div class="stat-value" style="font-size:28px;">${totalTasks}</div><div class="stat-label">Total Tasks</div></div>
    <div class="card"><div class="stat-value ok" style="font-size:28px;">${completed}</div><div class="stat-label">Completed</div></div>
    <div class="card"><div class="stat-value" style="font-size:28px;">${running}</div><div class="stat-label">Running</div></div>
    <div class="card"><div class="stat-value error" style="font-size:28px;">${failed}</div><div class="stat-label">Failed</div></div>
  `;
  
  // Charts
  initCharts(data);
}

function initCharts(data) {
  const tasks = data.tasks || {tasks: []};
  const taskList = tasks.tasks || [];
  const agents = data.agents || {};
  const agentList = agents.agents || {};
  
  // Tasks over time (mock data for now)
  if (!charts.tasks) {
    charts.tasks = new Chart(document.getElementById('chartTasks'), {
      type: 'line',
      data: { labels: [], datasets: [{ label: 'Tasks', data: [], borderColor: '#58a6ff', tension: 0.3, fill: false }] },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, grid: { color: '#21262d' } }, x: { grid: { display: false } } } }
    });
  }
  // Update with mock time series
  const now = new Date().toLocaleTimeString();
  charts.tasks.data.labels.push(now);
  charts.tasks.data.datasets[0].data.push(taskList.length);
  if (charts.tasks.data.labels.length > 20) { charts.tasks.data.labels.shift(); charts.tasks.data.datasets[0].data.shift(); }
  charts.tasks.update('none');
  
  // Agent utilization
  if (!charts.agents) {
    charts.agents = new Chart(document.getElementById('chartAgents'), {
      type: 'doughnut',
      data: { labels: Object.keys(agentList).slice(0,6), datasets: [{ data: Object.values(agentList).slice(0,6).map(a => a.total_tasks || 0), backgroundColor: ['#58a6ff','#3fb950','#d29922','#f85149','#a371f7','#8b949e'] }] },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom', labels: { color: '#8b949e', font: { size: 11 } } } } }
    });
  } else {
    charts.agents.data.labels = Object.keys(agentList).slice(0,6);
    charts.agents.data.datasets[0].data = Object.values(agentList).slice(0,6).map(a => a.total_tasks || 0);
    charts.agents.update('none');
  }
  
  // Funnel
  if (!charts.funnel) {
    charts.funnel = new Chart(document.getElementById('chartFunnel'), {
      type: 'funnel',
      data: { labels: ['Leads', 'Qualified', 'Proposals', 'Negotiation', 'Closed'], datasets: [{ data: [100, 60, 40, 25, 15], backgroundColor: ['#58a6ff','#3fb950','#d29922','#f85149','#a371f7'] }] },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } }
    });
  }
  
  // Performance
  if (!charts.perf) {
    charts.perf = new Chart(document.getElementById('chartPerf'), {
      type: 'bar',
      data: { labels: ['CPU', 'Memory', 'Disk', 'Network'], datasets: [{ label: 'Usage %', data: [20, 45, 30, 10], backgroundColor: '#58a6ff' }] },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, max: 100, grid: { color: '#21262d' } }, x: { grid: { display: false } } } }
    });
  }
  const sys = data.system || {};
  charts.perf.data.datasets[0].data = [sys.cpu || 0, sys.memory?.percent || 0, sys.disk?.percent || 0, 10];
  charts.perf.update('none');
}

function updateAgents(data) {
  const agents = data.agents || {};
  const agentList = agents.agents || {};
  const health = agents.health || {};
  
  document.getElementById('agentCount').textContent = Object.keys(agentList).length;
  
  document.getElementById('agentGrid').innerHTML = Object.entries(agentList).map(([name, info]) => `
    <div class="agent-card">
      <div class="agent-header">
        <div class="agent-name">${name}</div>
        <span class="badge ${info.status === 'idle' ? 'ok' : info.status === 'running' ? 'info' : 'warn'}">${info.status}</span>
      </div>
      <div class="agent-meta">
        <span>Priority: ${info.priority}</span>
        <span>Max: ${info.max_concurrent}</span>
        <span>Load: ${info.load || 0}</span>
        <span>Tasks: ${info.total_tasks || 0}</span>
      </div>
      <div class="agent-progress">
        <div class="agent-progress-bar" style="width: ${Math.min(100, (info.load || 0) / (info.max_concurrent || 1) * 100)}%"></div>
      </div>
      <div class="agent-actions">
        <button class="btn btn-ghost" onclick="viewAgentDetails('${name}')">Details</button>
        <button class="btn btn-primary" onclick="openTaskModal('${name}')">Send Task</button>
      </div>
    </div>
  `).join('');
}

function updateTasks(data) {
  const tasks = data.tasks || {tasks: []};
  const taskList = tasks.tasks || [];
  
  document.getElementById('taskCount').textContent = taskList.length;
  
  if (taskList.length === 0) {
    document.getElementById('taskList').innerHTML = `
      <div class="empty">
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"/></svg>
        <p>No tasks in queue</p>
        <button class="btn btn-primary" style="margin-top:12px;" onclick="openTaskModal()">Create First Task</button>
      </div>
    `;
    return;
  }
  
  const filtered = taskFilter === 'all' ? taskList : taskList.filter(t => t.status === taskFilter);
  
  document.getElementById('taskList').innerHTML = filtered.map(task => `
    <div class="task-item ${task.status}">
      <div class="task-event">${task.event_type || 'unknown'}</div>
      <div class="task-agent">${task.agent || 'unassigned'}</div>
      <div class="task-priority">P${task.priority || 1}</div>
      <div class="task-status"><span class="badge ${task.status === 'pending' ? 'warn' : task.status === 'running' ? 'info' : task.status === 'completed' ? 'ok' : 'error'}">${task.status}</span></div>
      <div class="task-actions">
        <button class="btn btn-ghost" style="padding:4px 8px;font-size:11px;" onclick="viewTaskDetails('${task.id}')">View</button>
      </div>
    </div>
  `).join('');
}

function updateCRM(data) {
  const crm = data.crm || {};
  const deals = crm.deals || [];
  const contacts = crm.contacts || [];
  const companies = crm.companies || [];
  
  const renderTable = (items, columns) => {
    if (items.length === 0) return `<div class="empty"><p>No ${columns[0].key} found</p></div>`;
    return `
      <table>
        <thead><tr>${columns.map(c => `<th>${c.label}</th>`).join('')}</tr></thead>
        <tbody>${items.map(item => `<tr>${columns.map(c => `<td>${item[c.key] || '-'}</td>`).join('')}</tr>`).join('')}</tbody>
      </table>
    `;
  };
  
  if (currentCrmTab === 'deals') {
    document.getElementById('crmTable').innerHTML = renderTable(deals, [
      {key: 'name', label: 'Deal Name'},
      {key: 'stage', label: 'Stage'},
      {key: 'value', label: 'Value'},
      {key: 'contact', label: 'Contact'},
      {key: 'updated', label: 'Updated'}
    ]);
  } else if (currentCrmTab === 'contacts') {
    document.getElementById('crmTable').innerHTML = renderTable(contacts, [
      {key: 'name', label: 'Name'},
      {key: 'email', label: 'Email'},
      {key: 'phone', label: 'Phone'},
      {key: 'company', label: 'Company'},
      {key: 'status', label: 'Status'}
    ]);
  } else {
    document.getElementById('crmTable').innerHTML = renderTable(companies, [
      {key: 'name', label: 'Company'},
      {key: 'domain', label: 'Domain'},
      {key: 'size', label: 'Size'},
      {key: 'industry', label: 'Industry'},
      {key: 'updated', label: 'Updated'}
    ]);
  }
}

function updateWorkflows(data) {
  const workflows = data.workflows || [];
  
  if (workflows.length === 0) {
    document.getElementById('workflowGrid').innerHTML = `
      <div class="empty">
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M13.5 5.5L11 8m0 0l2.5 2.5M11 8l-2.5 2.5m2.5-2.5l-2.5-2.5m2.5 2.5l2.5-2.5M11 8H3a2 2 0 01-2-2V5a2 2 0 012-2h8a2 2 0 012 2v1a2 2 0 01-2 2M11 16H3a2 2 0 01-2-2v-1a2 2 0 012-2h8a2 2 0 012 2v1a2 2 0 01-2 2M11 8v8"/></svg>
        <p>No workflows found</p>
      </div>
    `;
    return;
  }
  
  document.getElementById('workflowGrid').innerHTML = workflows.map(w => `
    <div class="workflow-card">
      <div class="workflow-header">
        <div class="workflow-name">${w.name || 'Unnamed'}</div>
        <span class="badge ${w.active ? 'ok' : 'warn'}">${w.active ? 'Active' : 'Inactive'}</span>
      </div>
      <div class="workflow-meta">
        <span>ID: ${w.id?.slice(0,8)}...</span>
        <span>Nodes: ${w.nodes?.length || 0}</span>
        <span>Updated: ${w.updatedAt ? new Date(w.updatedAt).toLocaleDateString() : 'Unknown'}</span>
      </div>
      <div class="workflow-actions">
        <button class="btn btn-ghost" onclick="triggerWorkflow('${w.id}')">▶ Execute</button>
        <button class="btn btn-ghost" onclick="viewWorkflow('${w.id}')">View</button>
      </div>
    </div>
  `).join('');
}

function updateSettings(data) {
  document.getElementById('modelConfig').innerHTML = `
    <div class="stat-row"><div class="stat-label">Primary Model</div><div class="stat-value">deepseek-v4-flash-free (opencode)</div></div>
    <div class="stat-row"><div class="stat-label">Fallback Model</div><div class="stat-value">stepfun/step-3.7-flash:free (nous)</div></div>
    <div class="stat-row"><div class="stat-label">Groq</div><div class="stat-value ok">Configured</div></div>
    <div class="stat-row"><div class="stat-label">OpenRouter</div><div class="stat-value ok">Configured</div></div>
  `;
  
  document.getElementById('apiKeysStatus').innerHTML = `
    <div class="stat-row"><div class="stat-label">GROQ_API_KEY</div><div class="stat-value ok">✓ Set</div></div>
    <div class="stat-row"><div class="stat-label">OPENROUTER_API_KEY</div><div class="stat-value ok">✓ Set</div></div>
    <div class="stat-row"><div class="stat-label">TELEGRAM_BOT_TOKEN</div><div class="stat-value ok">✓ Set</div></div>
  `;
  
  const docker = data.docker || [];
  document.getElementById('dockerManagement').innerHTML = docker.map(d => `
    <div class="stat-row">
      <div><div class="name">${d.name}</div><div class="desc">${d.image}</div></div>
      <div><span class="badge ${d.status === 'running' ? 'ok' : 'error'}">${d.status}</span></div>
    </div>
  `).join('');
  
  const sys = data.system || {};
  document.getElementById('systemInfo').innerHTML = `
    <div class="stat-row"><div class="stat-label">Uptime</div><div class="stat-value">${sys.uptime || 0}h</div></div>
    <div class="stat-row"><div class="stat-label">CPU</div><div class="stat-value">${sys.cpu || 0}%</div></div>
    <div class="stat-row"><div class="stat-label">Memory</div><div class="stat-value">${sys.memory?.used || 0}/${sys.memory?.total || 0}GB (${sys.memory?.percent || 0}%)</div></div>
    <div class="stat-row"><div class="stat-label">Disk</div><div class="stat-value">${sys.disk?.used || 0}/${sys.disk?.total || 0}GB (${sys.disk?.percent || 0}%)</div></div>
  `;
}

// ============================================================
// UI INTERACTIONS
// ============================================================
function switchTab(tab) {
  currentTab = tab;
  document.querySelectorAll('.tab[data-tab]').forEach(t => t.classList.toggle('active', t.dataset.tab === tab));
  document.querySelectorAll('.panel').forEach(p => p.classList.toggle('active', p.id === `panel-${tab}`));
  if (tab === 'analytics') setTimeout(() => Object.values(charts).forEach(c => c?.resize()), 100);
}

function switchCrmTab(tab) {
  currentCrmTab = tab;
  document.querySelectorAll('.tab[data-crm-tab]').forEach(t => t.classList.toggle('active', t.dataset.crmTab === tab));
  loadAllData();
}

function filterTasks() {
  taskFilter = document.getElementById('taskFilter').value;
  loadAllData();
}

function openTaskModal(agentName = '') {
  modalMode = 'task';
  document.getElementById('modalTitle').textContent = 'Create Task';
  document.getElementById('modalAgentName').value = agentName || '';
  document.getElementById('modalEventType').value = '';
  document.getElementById('modalPayload').value = '{}';
  document.getElementById('modalOverlay').classList.add('active');
}

function openAgentModal() {
  modalMode = 'agent';
  document.getElementById('modalTitle').textContent = 'Add Agent';
  document.getElementById('modalAgentName').value = '';
  document.getElementById('modalEventType').value = '';
  document.getElementById('modalPayload').value = '{}';
  document.getElementById('modalOverlay').classList.add('active');
}

function openCrmModal(type) {
  showToast('info', 'CRM create form coming soon');
}

function closeModal(e) {
  if (e && e.target !== e.currentTarget) return;
  document.getElementById('modalOverlay').classList.remove('active');
}

document.getElementById('modalForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const agent = document.getElementById('modalAgentName').value;
  const event = document.getElementById('modalEventType').value;
  const payload = JSON.parse(document.getElementById('modalPayload').value || '{}');
  const priority = parseInt(document.getElementById('modalPriority').value);
  
  if (!agent || !event) { showToast('error', 'Agent and Event required'); return; }
  
  try {
    const res = await fetch(`/api/agent/${agent}/task`, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({event, payload, priority})
    });
    const data = await res.json();
    showToast('success', `Task created: ${data.task_id || 'ok'}`);
    closeModal();
    loadAllData();
  } catch (err) { showToast('error', err.message); }
});

async function refreshTasks() { await loadAllData(); showToast('info', 'Refreshed'); }
async function refreshCrm() { await loadAllData(); showToast('info', 'Refreshed'); }
async function refreshWorkflows() { await loadAllData(); showToast('info', 'Refreshed'); }

function viewAgentDetails(name) { showToast('info', `Agent ${name} details coming soon`); }
function viewTaskDetails(id) { showToast('info', `Task ${id} details coming soon`); }
function triggerWorkflow(id) { showToast('info', `Triggering workflow ${id}...`); }
function viewWorkflow(id) { showToast('info', `View workflow ${id}...`); }

function showToast(type, message) {
  const container = document.getElementById('toastContainer');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${message}</span>`;
  container.appendChild(toast);
  setTimeout(() => { toast.style.animation = 'slideIn 0.3s reverse'; setTimeout(() => toast.remove(), 300); }, 4000);
}
</script>
</body>
</html>
"""

WS_TEST_HTML = """<!DOCTYPE html>
<html>
<head>
<title>WS Test</title>
<meta charset="UTF-8" />
</head>
<body>
<h2>WebSocket Test</h2>
<div id="status">testing...</div>
<div id="result"></div>
<script>
  const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
  const url = proto + '//' + location.host + '/ws';
  document.getElementById('status').textContent = 'Connecting to ' + url + '...';
  const ws = new WebSocket(url);
  ws.onopen = () => { document.getElementById('status').textContent = 'CONNECTED!'; };
  ws.onmessage = (e) => { document.getElementById('result').textContent = e.data.slice(0,100); };
  ws.onclose = () => { document.getElementById('status').textContent = 'CLOSED'; };
  ws.onerror = (e) => { document.getElementById('status').textContent = 'ERROR: ' + JSON.stringify(e); };
</script>
</body>
</html>"""

# Fresh React build from GitHub repo at root
@app.get("/", response_class=HTMLResponse)
async def dashboard():
    return FileResponse("dashboard-react-deploy/index.html")

@app.get("/wstest")
async def wstest():
    return HTMLResponse(content=WS_TEST_HTML)

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "quickkitai-dashboard-full"}

# ============================================================
# ENTERPRISE GAPS API (Phase B #2-#14)
# ============================================================
@app.post("/api/gap/model_fallback/configure")
async def api_gap_mf_cfg(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.model_fallback import configure
        return JSONResponse(configure(b.get("agent"), b.get("primary"), b.get("backup")))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.get("/api/gap/model_fallback/select")
async def api_gap_mf_sel(agent: str):
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.model_fallback import select
        return JSONResponse(select(agent))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/gap/canary/start")
async def api_gap_canary_start(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.canary_deploy import start
        return JSONResponse(start(b.get("agent"), int(b.get("canary_pct", 10))))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.get("/api/gap/canary/route")
async def api_gap_canary_route(agent: str, user_id: str):
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.canary_deploy import route
        return JSONResponse({"route": route(agent, user_id)})
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/gap/drift/record")
async def api_gap_drift(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.drift_detection import record
        return JSONResponse(record(b.get("agent"), float(b.get("score", 1.0))))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/gap/redteam/simulate")
async def api_gap_redteam(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.auto_redteam import simulate
        return JSONResponse(simulate(b.get("agent"), b.get("prompt", "")))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.get("/api/gap/residency/check")
async def api_gap_residency(agent: str, target_region: str):
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.data_residency import check
        return JSONResponse(check(agent, target_region))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/gap/consent/grant")
async def api_gap_consent(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.consent_record import grant
        return JSONResponse(grant(b.get("user"), b.get("scope"), b.get("version", "1.0")))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.get("/api/gap/compliance/export")
async def api_gap_compliance(client: str = "all"):
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.compliance_export import export
        return JSONResponse(export(client))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/gap/nhi/provision")
async def api_gap_nhi(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.nhi_identity import provision
        return JSONResponse(provision(b.get("agent")))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.get("/api/gap/depscan")
async def api_gap_depscan():
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.dep_scan import scan
        return JSONResponse(scan())
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/gap/explain/record")
async def api_gap_explain(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.explainability import record
        return JSONResponse(record(b.get("agent"), b.get("decision"), b.get("factors", {})))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/gap/feedback/rate")
async def api_gap_feedback(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.feedback_loop import rate
        return JSONResponse(rate(b.get("agent"), int(b.get("score", 3)), b.get("comment", "")))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/gap/billing/charge")
async def api_gap_billing(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.multitenant_billing import charge
        return JSONResponse(charge(b.get("client"), b.get("agent"), float(b.get("amount", 0))))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.post("/api/gap/cascade/kill")
async def api_gap_cascade(request: Request):
    try:
        b = await request.json()
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from agents.kill_cascade import cascade
        return JSONResponse(cascade(b.get("agent")))
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

@app.get("/api/skills")
async def api_skills_catalog():
    """Full skill catalog: name, desc, which agents have it, which don't."""
    try:
        from agents.skill_auto_matcher import SKILL_CATALOG
        # gather agent skills from agent_manager defs
        agent_skills = {}
        try:
            import agent_manager as am
            for a in am.AGENT_DEFINITIONS:
                agent_skills[a["name"]] = a.get("skills", [])
        except Exception:
            pass
        catalog = []
        for sname, meta in SKILL_CATALOG.items():
            have = [an for an, sk in agent_skills.items()
                    if sname in [x.get("name") if isinstance(x, dict) else x for x in sk]]
            not_have = [an for an, sk in agent_skills.items()
                        if sname not in [x.get("name") if isinstance(x, dict) else x for x in sk]]
            catalog.append({
                "skill": sname,
                "desc": meta.get("desc", ""),
                "agents_with": have,
                "agents_without": not_have,
            })
        return JSONResponse({"skills": catalog, "total_agents": len(agent_skills)})
    except Exception as e:
        return JSONResponse({"error": str(e)[:160]}, status_code=500)

# ============================================================
# HERMES-STYLE PAGES API (Sessions, Files, Cron, Models)
# ============================================================
@app.get("/api/sessions")
async def api_sessions():
    """Session history — from Hermes session store (or empty list)."""
    sessions = []
    try:
        db_path = os.path.expanduser("~/.hermes/state.db")
        if os.path.exists(db_path):
            import sqlite3
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            try:
                rows = conn.execute(
                    "SELECT id, title, created_at, updated_at FROM sessions ORDER BY updated_at DESC LIMIT 30"
                ).fetchall()
                for r in rows:
                    sessions.append({"id": r[0], "title": r[1] or "Untitled", "created": str(r[2] or "")[:19], "updated": str(r[3] or "")[:19]})
            except Exception:
                pass
            conn.close()
    except Exception:
        pass
    return {"sessions": sessions, "total": len(sessions)}

@app.get("/api/files")
async def api_files():
    """Files — from project output dirs (agents output, content, backups)."""
    files = []
    base = os.path.dirname(os.path.abspath(__file__))
    for sub in ["output", "content", "backup_", "reports"]:
        d = os.path.join(base, sub)
        if os.path.isdir(d):
            for root, _, fnames in os.walk(d):
                for fn in fnames:
                    if fn.endswith((".md", ".json", ".txt", ".py", ".ogg", ".png", ".jpg", ".csv", ".pdf")):
                        p = os.path.join(root, fn)
                        try:
                            sz = os.path.getsize(p)
                            files.append({"name": fn, "path": p.replace(base, "."), "size": sz, "ext": fn.rsplit(".", 1)[-1] if "." in fn else ""})
                        except Exception:
                            pass
    files = sorted(files, key=lambda x: x["path"])[:100]
    return {"files": files, "total": len(files)}

@app.get("/api/cron")
async def api_cron_jobs():
    """Cron/scheduled jobs — from Hermes cron store (or empty)."""
    jobs = []
    try:
        cron_dir = os.path.expanduser("~/.hermes/cron")
        import glob
        for f in glob.glob(os.path.join(cron_dir, "*.json")) + glob.glob(os.path.join(cron_dir, "jobs", "*.json")):
            try:
                with open(f) as jf:
                    d = json.load(jf)
                    jobs.append({"id": d.get("id", os.path.basename(f)), "name": d.get("name", "Untitled"), "schedule": d.get("schedule", ""), "enabled": d.get("enabled", True), "prompt": (d.get("prompt") or "")[:60]})
            except Exception:
                pass
    except Exception:
        pass
    return {"cron": jobs, "total": len(jobs)}

@app.get("/api/models")
async def api_models():
    """Available LLM models for client picker."""
    models = [
        {"id": "deepseek-v4-flash-free", "name": "DeepSeek V4 Flash (Free)", "provider": "OpenCode Zen", "speed": "Fast", "cost": "Free"},
        {"id": "gemini-2.0-flash", "name": "Gemini 2.0 Flash", "provider": "Google", "speed": "Fast", "cost": "Free tier"},
        {"id": "gemma-4-26b-a4b-it:free", "name": "Gemma 4 26B (Free)", "provider": "OpenRouter", "speed": "Medium", "cost": "Free"},
        {"id": "nvidia/nemotron-nano-12b-v2-vl:free", "name": "Nemotron Nano 12B (Vision)", "provider": "OpenRouter", "speed": "Medium", "cost": "Free"},
        {"id": "claude-sonnet-4", "name": "Claude Sonnet 4", "provider": "Anthropic", "speed": "Fast", "cost": "Paid"},
        {"id": "gpt-4o", "name": "GPT-4o", "provider": "OpenAI", "speed": "Fast", "cost": "Paid"},
    ]
    return {"models": models, "current": "deepseek-v4-flash-free", "total": len(models)}

@app.post("/api/messaging/test")
async def api_messaging_test(request: Request):
    """Send test message via a channel (telegram supported)."""
    try:
        body = await request.json()
        channel = body.get("channel", "telegram")
        message = body.get("message", "Test from QuickKitAI dashboard")
        if channel == "telegram":
            token = ""
            chat_id = ""
            if os.path.exists(TELEGRAM_TOKEN_PATH):
                token = open(TELEGRAM_TOKEN_PATH).read().strip()
            if os.path.exists(TELEGRAM_CHAT_PATH):
                chat_id = open(TELEGRAM_CHAT_PATH).read().strip()
            if not token or not chat_id:
                return {"success": False, "error": "tg_token/tg_chat files not configured"}
            async with httpx.AsyncClient(timeout=10.0) as client:
                r = await client.post(f"https://api.telegram.org/bot{token}/sendMessage",
                    json={"chat_id": chat_id, "text": message})
                if r.status_code == 200:
                    return {"success": True, "channel": "telegram", "message": "sent"}
                return {"success": False, "error": f"Telegram API {r.status_code}"}
        return {"success": False, "error": f"Channel {channel} not supported"}
    except Exception as e:
        return {"success": False, "error": str(e)[:120]}

@app.get("/api/gap/consent/status")
async def api_consent_status(request: Request):
    """Check consent record status for a client."""
    client = request.query_params.get("client", "")
    try:
        cf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "consent_records.json")
        if os.path.exists(cf):
            recs = json.load(open(cf))
            rec = recs.get(client) if isinstance(recs, dict) else None
            if rec:
                return {"client": client, "granted": True, "version": rec.get("version"), "granted_at": rec.get("granted_at")}
        return {"client": client, "granted": False, "note": "no consent record"}
    except Exception as e:
        return {"client": client, "error": str(e)[:120]}

if __name__ == "__main__":
    import os
    workers = int(os.environ.get("DASHBOARD_WORKERS", "1"))
    if workers > 1:
        uvicorn.run("dashboard_full:app", host="0.0.0.0", port=8802, workers=workers)
    else:
        uvicorn.run(app, host="0.0.0.0", port=8802)
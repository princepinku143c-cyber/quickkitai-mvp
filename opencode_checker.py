#!/usr/bin/env python3
"""OpenCode Model Availability Checker - every 30 min"""
import json, urllib.request, ssl
from pathlib import Path
from datetime import datetime

ENDPOINTS = [
    ("public", "https://opencode.ai/zen/v1/models"),
    ("alt", "https://opencode.ai/zen/v1/models?auth=public"),
]
CHECK_MODELS = {"deepseek-v4-flash-free","qwen3.7-max","qwen3.6-plus","nemotron-3-ultra-free","nemotron-3-ultra-free","gemini-3.5-flash","miimo-v2.5-free","ling-3.0-flash-free","big-pickle"}

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def check(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req, context=ctx, timeout=12) as r:
            return json.loads(r.read()), r.status
    except Exception as e:
        return str(e), 0

results = []
available = set()
for label, url in ENDPOINTS:
    data, status = check(url)
    ts = datetime.now().strftime("%H:%M")
    if isinstance(data, dict):
        models = [m.get("id","") for m in data.get("data",[]) if isinstance(m,dict) and m.get("id")]
        available.update(m for m in models if m)
        results.append(f"[{ts}] {label}/models={len(models)} s={status}")
    elif isinstance(data, list):
        models = [m.get("id","") if isinstance(m,dict) else str(m) for m in data]
        available.update(m for m in models if m)
        results.append(f"[{ts}] {label}/models={len(models)} s={status}")
    else:
        msg = str(data)[:80]
        results.append(f"[{ts}] {label} err={msg}")

found = {m: "+" for m in CHECK_MODELS if m in available}
missing = [m for m in CHECK_MODELS if m not in available]

lines = [
    f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] OpenCode Zen availability check",
    f"  rate-limit/CORS/public-access check: {'; '.join(results)}",
    f"  visible-models: {len(available)}",
]
if found:
    lines.append(f"  target-models-found: {list(found.keys())}")
if missing:
    lines.append(f"  target-models-missing: {missing}")
    lines.append("  NOTE: missing models could mean auth/billing required or rate-limited")
else:
    lines.append("  all target models visible ✅")

out = "\n".join(lines)
print(out)
Path("/tmp/opencode_last_check.json").write_text(json.dumps({
    "ts": datetime.now().isoformat(),
    "available_count": len(available),
    "visible": sorted(list(available))[:50],
    "found_targets": list(found.keys()),
    "missing_targets": missing,
    "status": 200 if not missing else 403
}, ensure_ascii=False))

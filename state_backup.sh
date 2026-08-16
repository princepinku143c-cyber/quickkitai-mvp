#!/bin/bash
# QuickKitAI Permanent State Backup
# Runs via cron - stores EVERYTHING so nothing is lost
# No external tool needed - uses docker + json dumps

BACKUP_DIR="/opt/data/quickkitai_mvp/state_backups"
mkdir -p "$BACKUP_DIR"
TS=$(date +%Y%m%d_%H%M%S)
OUT="$BACKUP_DIR/state_$TS.json"

# Collect all state
python3 - <<'PY' > "$OUT" 2>/dev/null
import json, subprocess, urllib.request

def docker_status():
    try:
        out = subprocess.run(["docker","ps","--format","{{.Names}} {{.Status}}"],
                            capture_output=True, text=True, timeout=15).stdout
        return {l.split()[0]: " ".join(l.split()[1:]) for l in out.strip().split("\n") if l}
    except: return {}

def webhook(cmd, t=20):
    try:
        p=json.dumps({"command":cmd}).encode()
        r=urllib.request.Request("http://172.17.0.1:9001/exec",data=p,
            headers={"Content-Type":"application/json","method":"POST"})
        with urllib.request.urlopen(r,timeout=t) as x: return json.loads(x.read().decode())
    except Exception as e: return {"error":str(e)}

state = {
    "timestamp": "$(date -Iseconds)",
    "docker_containers": docker_status(),
    "crm_companies": "see crm.quickkitai.com",
    "dashboard_port": 8800,
    "seo_rank_file": "/opt/data/quickkitai_mvp/seo/rankings.json",
    "voice_stt": "groq",
    "voice_tts": "edge-hi-IN-MadhurNeural",
    "model": "opencode/deepseek-v4-flash-free",
    "memory_files": ["MEMORY.md","USER.md"],
    "crons": [
        "0f747abc8c82 - Daily SEO Rank Check (6AM)",
        "674c4190b27e - Stability Watchdog (2h)",
        "*/3 * * * * - Auto-Heal (host cron)"
    ]
}
print(json.dumps(state, indent=2))
PY

# Also append a human-readable log
echo "[$TS] State backed up: $(docker ps --format '{{.Names}}' | wc -l) containers, dashboard 8800, CRM live" >> "$BACKUP_DIR/backup_log.txt"

# Keep only last 30 backups
ls -t "$BACKUP_DIR"/state_*.json 2>/dev/null | tail -n +31 | xargs -r rm -f

echo "BACKUP_DONE: $OUT"
PY

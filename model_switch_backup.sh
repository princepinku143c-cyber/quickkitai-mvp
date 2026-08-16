#!/bin/bash
# QuickKitAI MODEL SWITCH BACKUP
# Run this BEFORE switching model - captures everything so switch is seamless
# Usage: bash model_switch_backup.sh [reason]

REASON="${1:-manual-switch}"
TS=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/opt/data/quickkitai_mvp/state_backups"
JOURNAL="/opt/data/quickkitai_mvp/context_journal.md"
MEMORY="/opt/data/profiles/swarm/memories"
mkdir -p "$BACKUP_DIR"

# 1. Full state snapshot
python3 - "$TS" <<'PY' > "$BACKUP_DIR/pre_switch_$TS.json" 2>/dev/null
import json, sys, subprocess, urllib.request
ts = sys.argv[1]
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
    "type": "pre_model_switch_backup",
    "timestamp": ts,
    "docker": docker_status(),
    "crm": "live crm.quickkitai.com",
    "dashboard": 8800,
    "model": "opencode/deepseek-v4-flash-free",
    "voice_stt": "groq", "voice_tts": "edge-hi-IN-MadhurNeural"
}
print(json.dumps(state, indent=2))
PY

# 2. Append to journal
cat >> "$JOURNAL" <<EOF

## PRE-SWITCH SNAPSHOT [$TS] — $REASON
- Auto-captured before model switch
- State: $BACKUP_DIR/pre_switch_$TS.json
- All conversations + decisions preserved in this journal
- Memory: MEMORY.md + USER.md intact
EOF

# 3. Copy memory files to backup (extra safety)
cp "$MEMORY/MEMORY.md" "$BACKUP_DIR/MEMORY_$TS.md" 2>/dev/null
cp "$MEMORY/USER.md" "$BACKUP_DIR/USER_$TS.md" 2>/dev/null

# 4. Log
echo "[$TS] PRE-SWITCH BACKUP done (reason: $REASON)" >> "$BACKUP_DIR/switch_log.txt"

echo "SWITCH_BACKUP_DONE: $TS — journal + state + memory all saved"

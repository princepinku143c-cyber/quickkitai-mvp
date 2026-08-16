#!/usr/bin/env bash
#
# QuickKitAI — Automated Restore Script for NEW VPS
# Usage:  bash restore_to_new_vps.sh
# Pre-req: Place these 3 files in /opt/data/ on the NEW VPS first:
#   1. quickkitai-hermes-<date>.zip   (Hermes backup)
#   2. GAP_BACKUP_<date>.tar.gz        (outside-~/.hermes backup)
#   3. (code comes from GitHub clone)
#
set -e

echo "=================================================="
echo " QuickKitAI New VPS Restore — START"
echo "=================================================="

# ---- 0. Detect files ----
cd /opt/data
HERMES_ZIP=$(ls quickkitai-hermes-*.zip 2>/dev/null | head -1)
GAP_TAR=$(ls GAP_BACKUP_*.tar.gz 2>/dev/null | head -1)

if [ -z "$HERMES_ZIP" ]; then echo "ERROR: Hermes backup zip not found in /opt/data/"; exit 1; fi
if [ -z "$GAP_TAR" ]; then echo "ERROR: GAP_BACKUP tar not found in /opt/data/"; exit 1; fi

echo "[1] Found: $HERMES_ZIP"
echo "[1] Found: $GAP_TAR"

# ---- 1. Install Hermes ----
echo "[2] Installing Hermes Agent..."
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
export PATH="$HOME/.local/bin:$PATH"
source ~/.bashrc 2>/dev/null || true

# ---- 2. Run setup (interactive — fill API keys) ----
echo "[3] Run 'hermes setup' and configure provider/API keys, then press ENTER"
read -r _

# Stop before import
hermes stop 2>/dev/null || true

# ---- 3. Import Hermes backup ----
echo "[4] Importing Hermes backup ($HERMES_ZIP)..."
hermes import "/opt/data/$HERMES_ZIP"

# ---- 4. Extract GAP_BACKUP ----
echo "[5] Extracting GAP_BACKUP ($GAP_TAR)..."
tar -xzf "/opt/data/$GAP_TAR" -C /

# ---- 5. Clone code + rules ----
echo "[6] Cloning code repo..."
cd /opt/data
rm -rf quickkitai_mvp
git clone https://github.com/princepinku143c-cyber/quickkitai-mvp.git
cp quickkitai_mvp/.hermes.md /opt/data/.hermes.md

# ---- 6. Python venv + deps ----
echo "[7] Setting up Python venv + deps..."
cd /opt/data/quickkitai_mvp
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm install

# ---- 7. twenty-crm deps ----
echo "[8] Installing twenty-crm deps..."
cd /opt/data/twenty-crm && npm install 2>/dev/null || echo "twenty-crm npm install skipped (optional)"

# ---- 8. PM2 resurrect ----
echo "[9] Restoring PM2 processes..."
export PM2_HOME=/opt/data/profiles/swarm/home/.pm2
~/.npm-global/bin/pm2 resurrect 2>/dev/null || echo "PM2 resurrect skipped (start manually)"
~/.npm-global/bin/pm2 save 2>/dev/null || true

# ---- 9. Start Hermes ----
echo "[10] Starting Hermes..."
hermes start

echo "=================================================="
echo " Restore COMPLETE. Verify with:"
echo "   hermes status"
echo "   hermes sessions list"
echo "   curl localhost:5000/health"
echo "   curl localhost:8080"
echo "=================================================="

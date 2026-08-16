#!/bin/bash
# QuickKitAI Migration Import Script
# Run on NEW server to restore migration package
# Usage: ./import.sh [backup_dir]

set -e

BACKUP_DIR="${1:-/opt/data/quickkitai_mvp/migration_out/latest}"
REPO_DIR="${2:-/opt/data/quickkitai_mvp}"

echo "=== QuickKitAI Migration Import ==="
echo "Backup dir: $BACKUP_DIR"
echo "Repo dir: $REPO_DIR"

# 1. Base OS packages
echo "[1/9] Installing base packages..."
apt update && apt install -y \
  ffmpeg nodejs npm uv git-crypt python3-venv python3-full \
  curl wget unzip rsync

# 2. Install bun
echo "[2/9] Installing bun..."
curl -fsSL https://bun.sh/install | bash
export PATH="$HOME/.bun/bin:$PATH"

# 3. Restore custom scripts
echo "[3/9] Restoring custom scripts..."
mkdir -p /opt/data/bin
cp -r "$BACKUP_DIR/bin/"* /opt/data/bin/
cp -r "$BACKUP_DIR/bun_bin" /opt/data/bun_bin
chmod +x /opt/data/bin/*
echo "✓ /opt/data/bin restored"

# 4. Restore .hermes.md rules
echo "[4/9] Restoring rules..."
cp "$BACKUP_DIR/.hermes.md" /opt/data/.hermes.md
echo "✓ .hermes.md restored"

# 5. Restore Hermes brain
echo "[5/9] Restoring Hermes brain..."
HERMES_ZIP=$(ls "$BACKUP_DIR"/hermes-brain-*.zip 2>/dev/null | head -1)
if [ -f "$HERMES_ZIP" ]; then
  hermes import "$HERMES_ZIP"
  echo "✓ Hermes brain restored"
else
  echo "⚠ Hermes brain zip not found, skipping"
fi

# 6. Git-crypt unlock secrets
echo "[6/9] Git-crypt unlock..."
if [ -f "$REPO_DIR/.gitattributes" ]; then
  cd "$REPO_DIR"
  git-crypt unlock  # requires key file or GPG key
  echo "✓ Secrets unlocked"
else
  echo "⚠ .gitattributes not found, skipping"
fi

# 7. Rebuild Python venvs
echo "[7/9] Rebuilding Python venvs..."
cd /opt/data/quickkitai_mvp

# Main venv
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
if [ -f "$BACKUP_DIR/requirements_quickkitai_mvp_.venv.txt" ]; then
  .venv/bin/pip install -r "$BACKUP_DIR/requirements_quickkitai_mvp_.venv.txt"
fi

# Dashboard venv
python3 -m venv .venv-dashboard
.venv-dashboard/bin/pip install --upgrade pip
if [ -f "$BACKUP_DIR/requirements_quickkitai_mvp_.venv-dashboard.txt" ]; then
  .venv-dashboard/bin/pip install -r "$BACKUP_DIR/requirements_quickkitai_mvp_.venv-dashboard.txt"
fi

# TTS venv
python3 -m venv .venv-tts
.venv-tts/bin/pip install --upgrade pip
if [ -f "$BACKUP_DIR/requirements_quickkitai_mvp_.venv-tts.txt" ]; then
  .venv-tts/bin/pip install -r "$BACKUP_DIR/requirements_quickkitai_mvp_.venv-tts.txt"
fi

# Features venv
python3 -m venv .venv-features
.venv-features/bin/pip install --upgrade pip
if [ -f "$BACKUP_DIR/requirements_quickkitai_mvp_.venv-features.txt" ]; then
  .venv-features/bin/pip install -r "$BACKUP_DIR/requirements_quickkitai_mvp_.venv-features.txt"
fi

# Social venvs
mkdir -p social
python3 -m venv social/.venv
social/.venv/bin/pip install --upgrade pip
if [ -f "$BACKUP_DIR/requirements_social_.venv.txt" ]; then
  social/.venv/bin/pip install -r "$BACKUP_DIR/requirements_social_.venv.txt"
fi

python3 -m venv social/yt_venv
social/yt_venv/bin/pip install --upgrade pip
if [ -f "$BACKUP_DIR/requirements_social_yt_venv.txt" ]; then
  social/yt_venv/bin/pip install -r "$BACKUP_DIR/requirements_social_yt_venv.txt"
fi

echo "✓ All venvs rebuilt"

# 8. Rebuild Node projects
echo "[8/9] Rebuilding Node projects..."
for pkg in \
  /opt/data/quickkitai_mvp/dashboard-react \
  /opt/data/quickkitai_mvp/repo_golden \
  /opt/data/quickkitai_mvp \
  /opt/data/profiles/swarm \
  /opt/data/twenty-crm \
  /opt/data/gbrain \
  /opt/data/gbrain/admin; do
  if [ -f "$pkg/package.json" ]; then
    echo "  npm install in $pkg"
    cd "$pkg" && npm install 2>/dev/null || echo "    ⚠ npm install failed in $pkg"
  fi
done
echo "✓ Node projects rebuilt"

# 9. Start services
echo "[9/9] Starting services..."
cd /opt/data/quickkitai_mvp
if [ -f "deploy.sh" ]; then
  chmod +x deploy.sh
  ./deploy.sh
  echo "✓ deploy.sh executed"
else
  echo "⚠ deploy.sh not found, starting manually..."
  # PM2 restore
  export PM2_HOME=/opt/data/profiles/swarm/home/.pm2
  ~/.npm-global/bin/pm2 resurrect 2>/dev/null || echo "PM2 resurrect failed"
fi

echo ""
echo "=== IMPORT COMPLETE ==="
echo "Verify: curl https://dashboard.quickkitai.com/health"
echo "Check PM2: export PM2_HOME=/opt/data/profiles/swarm/home/.pm2; ~/.npm-global/bin/pm2 list"
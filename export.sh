#!/bin/bash
# QuickKitAI Migration Export Script
# Run on OLD server to create migration package
# Usage: ./export.sh [output_dir]

set -e

OUT_DIR="${1:-/opt/data/quickkitai_mvp/migration_out}"
DATE=$(date +%F)
BACKUP_DIR="$OUT_DIR/backup_$DATE"

echo "=== QuickKitAI Migration Export ==="
echo "Output: $BACKUP_DIR"
mkdir -p "$BACKUP_DIR"

# 1. Hermes brain backup
echo "[1/7] Hermes brain backup..."
hermes backup -o "$BACKUP_DIR/hermes-brain-$DATE.zip"
echo "✓ hermes-brain-$DATE.zip"

# 2. Export requirements for all venvs
echo "[2/7] Exporting Python requirements..."
for venv in \
  /opt/data/quickkitai_mvp/.venv \
  /opt/data/quickkitai_mvp/.venv-dashboard \
  /opt/data/quickkitai_mvp/.venv-tts \
  /opt/data/quickkitai_mvp/.venv-features \
  /opt/data/quickkitai_mvp/social/.venv \
  /opt/data/quickkitai_mvp/social/yt_venv; do
  if [ -f "$venv/bin/pip" ]; then
    name=$(basename $(dirname $venv))_$(basename $venv)
    $venv/bin/pip freeze > "$BACKUP_DIR/requirements_${name//\//_}.txt"
    echo "✓ requirements_${name//\//_}.txt"
  fi
done

# 3. Copy .hermes.md rules
echo "[3/7] Copying rules..."
cp /opt/data/.hermes.md "$BACKUP_DIR/.hermes.md"
echo "✓ .hermes.md"

# 4. Copy custom scripts
echo "[4/7] Copying custom scripts..."
mkdir -p "$BACKUP_DIR/bin"
cp -r /opt/data/bin/* "$BACKUP_DIR/bin/"
echo "✓ bin/"

# 5. Copy bun_bin
echo "[5/7] Copying bun runtime..."
cp -r /opt/data/bun_bin "$BACKUP_DIR/bun_bin"
echo "✓ bun_bin/"

# 4. Git-crypt setup for secrets
echo "[6/7] Git-crypt setup (run manually after):"
echo "  cd migration_repo"
echo "  git-crypt init"
echo "  echo '.env filter=git-crypt' > .gitattributes"
echo "  git add .env .gitattributes && git commit -m 'secrets' && git push"

# 5. Create rsync exclude list
cat > "$BACKUP_DIR/rsync_exclude.txt" << 'EOF'
*/backups/*
*/__pycache__/*
*/node_modules/*
*/.cache/*
*/.npm/*
*/.ollama/*
*/audio_cache/*
*/image_cache/*
*/verify/*
*.log
*.pyc
EOF
echo "✓ rsync_exclude.txt"

# 6. Copy migration inventory
echo "[7/7] Copying inventory..."
cp /opt/data/quickkitai_mvp/MIGRATION_INVENTORY.md "$BACKUP_DIR/"

# Summary
echo ""
echo "=== EXPORT COMPLETE ==="
echo "Output dir: $BACKUP_DIR"
ls -la "$BACKUP_DIR"
echo ""
echo "NEXT STEPS:"
echo "1. rsync -avz --exclude-from=$BACKUP_DIR/rsync_exclude.txt /opt/data/ NEW_SERVER:/opt/data/"
echo "2. Copy $BACKUP_DIR/hermes-brain-$DATE.zip to new server"
echo "3. Push $BACKUP_DIR to git repo with git-crypt"
echo "4. On new server: run import.sh"
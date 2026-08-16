# QuickKitAI Migration Guide - Current VPS to New VPS

**Last Updated:** 2026-08-16  
**Purpose:** Complete A-to-Z migration guide for moving QuickKitAI system to new VPS  
**Current Location:** 200.97.174.111 (Hostinger VPS)  
**Backup Options:** Laptop storage OR new VPS storage

---

## 📊 CURRENT SYSTEM INVENTORY

### What You Have (251MB+ data)

| Component | Size | Location | GitHub? | Migration Status |
|-----------|------|----------|---------|------------------|
| **Code Repository** | 331MB | /opt/data/quickkitai_mvp | ✅ YES | ✅ Complete |
| **Memory (MEMORY.md)** | 4.6KB | /opt/data/profiles/swarm/memories/ | ❌ NO | Manual copy needed |
| **Chat History (state.db)** | 251MB | /opt/data/profiles/swarm/state.db | ❌ NO | Full backup needed |
| **Skills (199 skills)** | 63MB | /opt/data/profiles/swarm/skills/ | ❌ NO | Full backup needed |
| **Auth & Tokens** | 20KB | /opt/data/profiles/swarm/auth.json | ❌ NO | Secure copy needed |
| **Config Files** | 4.4KB | /opt/data/profiles/swarm/config.yaml | ❌ NO | Copy needed |
| **Cron Jobs** | 2.2MB | /opt/data/profiles/swarm/cron/ | ❌ NO | Full backup needed |
| **Property DB** | 32KB | /opt/data/quickkitai_mvp/data/property_inventory.db | ❌ NO | Copy needed |
| **Leads/Deals DB** | 32KB | /opt/data/quickkitai_mvp/data/quickkitai.db | ❌ NO | Copy needed |
| **Environment Vars** | ~1KB | /opt/data/profiles/swarm/.env | ❌ NO | Secure copy needed |
| **PM2 Processes** | Config | ~/.pm2/ | ❌ NO | Recreate needed |

---

## 🎯 MIGRATION STRATEGY

### Recommended Approach: **Hermes Native Backup + Manual Transfer**

```
Step 1: Create Hermes backup (includes everything)
Step 2: Transfer backup to laptop OR new VPS
Step 3: Install Hermes on new VPS
Step 4: Import backup
Step 5: Verify and restore services
```

---

## 📦 PHASE 1: BACKUP CURRENT SYSTEM

### 1.1 Create Complete Hermes Backup

```bash
# Stop services first (optional but recommended)
pm2 stop all

# Create full backup (includes config, sessions, skills, memory, cron, auth)
hermes backup -o /opt/data/hermes-full-backup-$(date +%Y%m%d).zip

# This creates: hermes-full-backup-20260816.zip
# Size: ~150-200MB compressed
```

**What's included:**
- ✅ config.yaml (model settings, provider config)
- ✅ state.db (all chat history - 251MB)
- ✅ auth.json (API keys, tokens)
- ✅ .env (environment variables)
- ✅ skills/ (all 199 skills)
- ✅ memories/ (MEMORY.md, USER.md)
- ✅ cron/ (scheduled jobs)
- ✅ projects.db (project tracking)

### 1.2 Create Quick State Snapshot (Alternative)

```bash
# Fast backup of critical files only
hermes backup --quick -o /opt/data/hermes-quick-$(date +%Y%m%d).zip

# Size: ~50MB (excludes large session history)
```

### 1.3 Manual Backup of Critical Files

```bash
# Create manual backup directory
mkdir -p /opt/data/manual-backup-$(date +%Y%m%d)

# Copy critical files
cp /opt/data/profiles/swarm/config.yaml /opt/data/manual-backup-*/
cp /opt/data/profiles/swarm/auth.json /opt/data/manual-backup-*/
cp /opt/data/profiles/swarm/.env /opt/data/manual-backup-*/
cp /opt/data/profiles/swarm/state.db /opt/data/manual-backup-*/
cp /opt/data/profiles/swarm/memories/MEMORY.md /opt/data/manual-backup-*/
cp /opt/data/profiles/swarm/memories/USER.md /opt/data/manual-backup-*/

# Copy databases
cp /opt/data/quickkitai_mvp/data/property_inventory.db /opt/data/manual-backup-*/
cp /opt/data/quickkitai_mvp/data/quickkitai.db /opt/data/manual-backup-*/

# Copy skills
cp -r /opt/data/profiles/swarm/skills /opt/data/manual-backup-*/

# Copy cron
cp -r /opt/data/profiles/swarm/cron /opt/data/manual-backup-*/

# Create archive
cd /opt/data
tar -czf manual-backup-$(date +%Y%m%d).tar.gz manual-backup-*/
```

### 1.4 Export Chat History (Optional)

```bash
# Export all sessions to markdown
hermes sessions export --format markdown --output /opt/data/sessions-export/

# Export specific session
hermes sessions export --session <session-id> --format markdown --output /opt/data/session-<id>.md
```

---

## 💾 PHASE 2: TRANSFER TO LAPTOP (RECOMMENDED)

### Option A: Secure Copy (SCP) from Laptop

**From your laptop terminal:**

```bash
# Create backup directory on laptop
mkdir -p ~/QuickKitAI-Backup

# Download full backup
scp root@200.97.174.111:/opt/data/hermes-full-backup-*.zip ~/QuickKitAI-Backup/

# Download manual backup
scp root@200.97.174.111:/opt/data/manual-backup-*.tar.gz ~/QuickKitAI-Backup/

# Download code repository
scp -r root@200.97.174.111:/opt/data/quickkitai_mvp ~/QuickKitAI-Backup/

# Verify files
ls -lh ~/QuickKitAI-Backup/
```

### Option B: rsync (Faster for Large Files)

```bash
# From laptop - sync entire /opt/data directory
rsync -avz --progress root@200.97.174.111:/opt/data/ ~/QuickKitAI-Backup/

# Or specific large files
rsync -avz root@200.97.174.111:/opt/data/profiles/swarm/state.db ~/QuickKitAI-Backup/
```

### Option C: Download via Web (If SSH Not Available)

```bash
# On current VPS - start temporary HTTP server
cd /opt/data
python3 -m http.server 8888

# Access from laptop browser
# http://200.97.174.111:8888/

# Download files manually
```

---

## 🆕 PHASE 3: SETUP NEW VPS

### 3.1 Prerequisites

**New VPS Requirements:**
- Ubuntu 22.04 or 24.04 LTS
- Minimum 2GB RAM (4GB recommended)
- Minimum 20GB storage
- SSH access with root privileges

### 3.2 Install Basic Tools

```bash
# Update system
apt update && apt upgrade -y

# Install essential tools
apt install -y curl git wget unzip python3 python3-pip nodejs npm

# Install Node.js 20+ (required for Hermes)
curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
apt install -y nodejs

# Verify installations
python3 --version  # Should be 3.10+
node --version     # Should be 20+
npm --version
```

### 3.3 Install Hermes Agent

```bash
# Install Hermes
curl -fsSL https://hermes-agent.nousresearch.com/install | bash

# Reload shell
source ~/.bashrc

# Verify installation
hermes --version
hermes status
```

### 3.4 Configure Hermes Initial Setup

```bash
# Run initial setup wizard
hermes setup

# This will:
# - Ask for model provider (select Nous Portal or OpenRouter)
# - Configure API keys
# - Set up messaging platform (Telegram)
# - Configure terminal backend
```

### 3.5 Stop Hermes (Before Import)

```bash
hermes stop
```

---

## 📥 PHASE 4: RESTORE BACKUP

### 4.1 Upload Backup to New VPS

**From laptop:**

```bash
# Upload full backup
scp ~/QuickKitAI-Backup/hermes-full-backup-*.zip root@NEW_VPS_IP:/opt/data/

# Or upload manual backup
scp ~/QuickKitAI-Backup/manual-backup-*.tar.gz root@NEW_VPS_IP:/opt/data/
```

**From current VPS (if both accessible):**

```bash
scp /opt/data/hermes-full-backup-*.zip root@NEW_VPS_IP:/opt/data/
```

### 4.2 Import Hermes Backup

```bash
# SSH into new VPS
ssh root@NEW_VPS_IP

# Import full backup
hermes import /opt/data/hermes-full-backup-*.zip

# This restores:
# - config.yaml
# - state.db (all chat history)
# - auth.json
# - .env
# - skills/
# - memories/
# - cron/
```

### 4.3 Manual Restore (Alternative)

```bash
# Extract manual backup
cd /opt/data
tar -xzf manual-backup-*.tar.gz

# Copy files to correct locations
cp manual-backup-*/config.yaml /opt/data/profiles/swarm/
cp manual-backup-*/auth.json /opt/data/profiles/swarm/
cp manual-backup-*/.env /opt/data/profiles/swarm/
cp manual-backup-*/state.db /opt/data/profiles/swarm/
cp manual-backup-*/MEMORY.md /opt/data/profiles/swarm/memories/
cp manual-backup-*/USER.md /opt/data/profiles/swarm/memories/

# Restore databases
cp manual-backup-*/property_inventory.db /opt/data/quickkitai_mvp/data/
cp manual-backup-*/quickkitai.db /opt/data/quickkitai_mvp/data/

# Restore skills
cp -r manual-backup-*/skills /opt/data/profiles/swarm/

# Restore cron
cp -r manual-backup-*/cron /opt/data/profiles/swarm/

# Fix permissions
chown -R hermes:hermes /opt/data/profiles/swarm/
chmod 600 /opt/data/profiles/swarm/auth.json
chmod 600 /opt/data/profiles/swarm/.env
```

### 4.4 Clone Code Repository

```bash
# Clone from GitHub
cd /opt/data
git clone https://github.com/princepinku143c-cyber/quickkitai-mvp.git

cd quickkitai-mvp

# Install Python dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Install Node dependencies (for dashboard)
npm install

# Run tests to verify
python3 -m pytest tests/
```

### 4.5 Restore PM2 Processes

```bash
# Install PM2
npm install -g pm2

# Start agent manager
cd /opt/data/quickkitai_mvp
pm2 start agent_manager.py --name "agent-manager" --interpreter python3

# Start dashboard
pm2 start "npm run serve -- -s dashboard-react-deploy -l 8080" --name "dashboard"

# Save PM2 configuration
pm2 save

# Setup PM2 to start on boot
pm2 startup
```

---

## ✅ PHASE 5: VERIFICATION

### 5.1 Verify Hermes Installation

```bash
# Check Hermes status
hermes status

# Should show:
# - Model configured
# - API keys loaded
# - Skills available
# - Memory intact

# Check memory
hermes memory

# Should show your MEMORY.md and USER.md content

# Check sessions
hermes sessions list

# Should show your chat history
```

### 5.2 Verify QuickKitAI Services

```bash
# Check agent manager
curl http://localhost:5000/health

# Should return: {"status": "healthy", "agents": 34}

# Check dashboard
curl http://localhost:8080

# Should return HTML

# Check property inventory
cd /opt/data/quickkitai_mvp
python3 -c "from agents.property_inventory import PropertyInventory; inv = PropertyInventory(); print(inv.get_stats())"

# Should show property statistics
```

### 5.3 Verify Cron Jobs

```bash
# Check cron jobs
hermes cron list

# Should show your scheduled jobs

# Test one cron job
hermes cron run <job-id>
```

### 5.4 Verify Messaging Platform

```bash
# Check Telegram connection
hermes gateway status

# Should show Telegram connected

# Send test message
hermes gateway send "Migration successful! ✅"
```

---

## 🔧 PHASE 6: POST-MIGRATION FIXES

### 6.1 Update Configuration (If Needed)

```bash
# Update model (if switching providers)
hermes model

# Update API keys (if using new keys)
hermes config set api.openai_key "new-key"

# Update Telegram bot token (if changed)
hermes config set telegram.bot_token "new-token"
```

### 6.2 Rebuild Node Modules (If Issues)

```bash
cd /opt/data/quickkitai_mvp
rm -rf node_modules
npm install
```

### 6.3 Rebuild Python Environment (If Issues)

```bash
cd /opt/data/quickkitai_mvp
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 6.4 Fix Permissions

```bash
# Fix all permissions
chown -R hermes:hermes /opt/data/quickkitai_mvp
chown -R hermes:hermes /opt/data/profiles/swarm

# Fix specific files
chmod 600 /opt/data/profiles/swarm/auth.json
chmod 600 /opt/data/profiles/swarm/.env
chmod 644 /opt/data/profiles/swarm/config.yaml
```

---

## 🚀 PHASE 7: START SERVICES

### 7.1 Start Hermes

```bash
hermes start

# Check status
hermes status
```

### 7.2 Start PM2 Services

```bash
pm2 start all

# Check status
pm2 status
```

### 7.3 Verify Everything Running

```bash
# Check all services
pm2 status
hermes status
curl http://localhost:5000/health
curl http://localhost:8080
```

---

## 📋 MIGRATION CHECKLIST

### Before Migration
- [ ] Create full Hermes backup
- [ ] Create manual backup of critical files
- [ ] Verify backup integrity
- [ ] Download backup to laptop
- [ ] Prepare new VPS

### During Migration
- [ ] Install Ubuntu on new VPS
- [ ] Install Python, Node.js
- [ ] Install Hermes Agent
- [ ] Run hermes setup
- [ ] Import Hermes backup
- [ ] Clone code repository
- [ ] Install dependencies
- [ ] Restore databases
- [ ] Restore PM2 processes

### After Migration
- [ ] Verify Hermes status
- [ ] Verify chat history
- [ ] Verify memory files
- [ ] Verify skills
- [ ] Verify cron jobs
- [ ] Verify agent manager
- [ ] Verify dashboard
- [ ] Verify Telegram connection
- [ ] Test send message
- [ ] Update DNS (if needed)
- [ ] Update Cloudflare (if needed)

---

## 🆘 TROUBLESHOOTING

### Issue: "hermes command not found"

```bash
# Reload shell
source ~/.bashrc

# Or add to PATH manually
export PATH="$HOME/.local/bin:$PATH"
```

### Issue: "ModuleNotFoundError: No module named 'flask'"

```bash
cd /opt/data/quickkitai_mvp
source .venv/bin/activate
pip install flask
```

### Issue: "State.db is locked"

```bash
# Stop Hermes
hermes stop

# Wait 5 seconds
sleep 5

# Remove lock files
rm -f /opt/data/profiles/swarm/state.db-shm
rm -f /opt/data/profiles/swarm/state.db-wal

# Start Hermes
hermes start
```

### Issue: "Chat history not showing"

```bash
# Verify state.db exists
ls -lh /opt/data/profiles/swarm/state.db

# Check if backup was imported correctly
hermes sessions list

# If empty, restore manually
cp /opt/data/backup/state.db /opt/data/profiles/swarm/state.db
```

### Issue: "Skills not loading"

```bash
# Check skills directory
ls /opt/data/profiles/swarm/skills/

# Rebuild skills
hermes skills rebuild

# Reload
hermes reload
```

---

## 📞 SUPPORT

If you encounter issues:

1. Check Hermes logs: `hermes logs`
2. Check PM2 logs: `pm2 logs`
3. Check system logs: `journalctl -u hermes`
4. Contact Hermes support: https://hermes-agent.nousresearch.com/docs

---

## 🎯 QUICK MIGRATION COMMANDS (Copy-Paste Ready)

### On Current VPS:

```bash
# Create backup
hermes backup -o /opt/data/hermes-backup.zip

# Create manual backup
mkdir -p /opt/data/manual-backup
cp /opt/data/profiles/swarm/config.yaml /opt/data/manual-backup/
cp /opt/data/profiles/swarm/auth.json /opt/data/manual-backup/
cp /opt/data/profiles/swarm/.env /opt/data/manual-backup/
cp /opt/data/profiles/swarm/state.db /opt/data/manual-backup/
cp -r /opt/data/profiles/swarm/skills /opt/data/manual-backup/
cp -r /opt/data/profiles/swarm/cron /opt/data/manual-backup/
cd /opt/data && tar -czf manual-backup.tar.gz manual-backup/
```

### On Laptop:

```bash
# Download from current VPS
scp root@200.97.174.111:/opt/data/hermes-backup.zip ~/
scp root@200.97.174.111:/opt/data/manual-backup.tar.gz ~/
```

### On New VPS:

```bash
# Install Hermes
curl -fsSL https://hermes-agent.nousresearch.com/install | bash
source ~/.bashrc

# Setup
hermes setup
hermes stop

# Import backup
hermes import /opt/data/hermes-backup.zip

# Clone code
cd /opt/data
git clone https://github.com/princepinku143c-cyber/quickkitai-mvp.git
cd quickkitai_mvp
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm install

# Start
hermes start
pm2 start all
```

---

## 📊 EXPECTED OUTCOME

After successful migration:

✅ **All 34 agents working**  
✅ **All chat history preserved**  
✅ **All memories intact**  
✅ **All skills available**  
✅ **All cron jobs scheduled**  
✅ **Dashboard accessible**  
✅ **Agent manager running**  
✅ **Telegram connected**  
✅ **Property inventory loaded**  
✅ **Leads/deals database restored**  

**Total migration time:** 30-60 minutes (depending on internet speed)  
**Backup size:** ~200-300MB  
**Storage needed on new VPS:** ~1GB (including all dependencies)

---

**Last Verified:** 2026-08-16  
**Status:** Ready for migration  
**Backup Location:** /opt/data/ (create before migration)

---

**Need Help?**  
Check: `/opt/data/quickkitai_mvp/MIGRATION_GUIDE.md`  
Or ask Hermes: "Help me migrate to new VPS"

#!/bin/bash
# QuickKitAI Migration Verification Script
# Run on NEW server after import to verify 100% system health
# Usage: ./verify.sh

set -e

echo "=== QuickKitAI Migration Verification ==="
date

PASS=0
FAIL=0

check() {
  local name="$1"
  local cmd="$2"
  echo -n "  [$name] "
  if eval "$cmd" >/dev/null 2>&1; then
    echo "✓ PASS"
    ((PASS++))
  else
    echo "✗ FAIL"
    ((FAIL++))
  fi
}

# 1. Base tools
echo ""
echo "=== 1. Base Tools ==="
check "ffmpeg" "which ffmpeg"
check "node" "which node"
check "npm" "which npm"
check "uv" "which uv"
check "git-crypt" "which git-crypt"
check "bun" "which bun || [ -f /opt/data/bun_bin/bun-linux-x64 ]"

# 2. Custom scripts
echo ""
echo "=== 2. Custom Scripts ==="
for s in cfd cfd_bin cloudflared qt_start run_cf_url.sh start_laptop_cdp.sh start_laptop_cf.sh tirith; do
  check "bin/$s" "[ -f /opt/data/bin/$s ]"
done
check "bun_bin" "[ -f /opt/data/bun_bin/bun-linux-x64 ]"

# 3. Hermes
echo ""
echo "=== 3. Hermes Agent ==="
check "hermes CLI" "which hermes"
check "hermes config" "hermes config list 2>/dev/null | grep -q ."
check "hermes skills" "hermes skills list 2>/dev/null | grep -q quickkitai"
check "hermes memory" "hermes memory stats 2>/dev/null | grep -q ."

# 4. PM2 processes
echo ""
echo "=== 4. PM2 Processes ==="
export PM2_HOME=/opt/data/profiles/swarm/home/.pm2
PM2_CMD="~/.npm-global/bin/pm2"
check "dashboard-full" "$PM2_CMD list 2>/dev/null | grep -q 'dashboard-full.*online'"
check "dashboard-react" "$PM2_CMD list 2>/dev/null | grep -q 'dashboard-react.*online'"
check "agent-manager" "$PM2_CMD list 2>/dev/null | grep -q 'agent-manager.*online'"
check "hermes-gateway" "$PM2_CMD list 2>/dev/null | grep -q 'hermes-gateway.*online'"

# 5. Dashboard HTTP
echo ""
echo "=== 5. Dashboard HTTP ==="
check "dashboard :8803" "curl -sf --max-time 5 http://localhost:8803/health 2>/dev/null | grep -q ."
check "nginx :8083" "curl -sf --max-time 5 http://localhost:8083/ 2>/dev/null | grep -q ."
check "VNC :6080" "curl -sf --max-time 5 http://localhost:6080/ 2>/dev/null | grep -q ."
check "websockify :6081" "curl -sf --max-time 5 http://localhost:6081/ 2>/dev/null | grep -q ."

# 6. External URLs
echo ""
echo "=== 6. External URLs ==="
check "dashboard.quickkitai.com" "curl -sf --max-time 10 https://dashboard.quickkitai.com/ 2>/dev/null | grep -q ."
check "laptop-cdp tunnel" "curl -sf --max-time 10 https://laptop-cdp.quickkitai.com/json/version 2>/dev/null | grep -q . || curl -sf --max-time 10 -H 'Host: laptop-cdp.quickkitai.com' https://laptop-cdp.quickkitai.com/json/version 2>/dev/null | grep -q ."

# 7. VNC/Live stack
echo ""
echo "=== 7. VNC/Live Stack ==="
check "Chrome VNC process" "ps aux | grep -E 'chrome|chromium' | grep -v grep | grep -q ."
check "x11vnc :5900" "ss -tln 2>/dev/null | grep -q ':5900' || netstat -tln 2>/dev/null | grep -q ':5900'"
check "noVNC websockify" "ps aux | grep websockify | grep -v grep | grep -q ."

# 8. CRM (Twenty)
echo ""
echo "=== 8. CRM ==="
check "twenty-crm docker" "docker ps 2>/dev/null | grep -i twenty | grep -q ."

# 9. Memory stack
echo ""
echo "=== 9. Memory Stack ==="
check "GBrain" "[ -d /opt/data/gbrain ]"
check "Honcho" "[ -d /opt/data/honcho-self-hosted ]"

# 10. Cron jobs
echo ""
echo "=== 10. Cron Jobs ==="
check "cron list" "cronjob list 2>/dev/null | grep -q ."
check "watchdog a803bebc" "cronjob list 2>/dev/null | grep -q a803bebc"
check "24x7 monitor 85e9944" "cronjob list 2>/dev/null | grep -q 85e9944"

# 11. Secrets
echo ""
echo "=== 11. Secrets (git-crypt) ==="
check ".gitattributes exists" "[ -f /opt/data/quickkitai_mvp/.gitattributes ]"
check "git-crypt status" "cd /opt/data/quickkitai_mvp && git-crypt status 2>/dev/null | grep -q ."

# 12. Rules file
echo ""
echo "=== 12. Rules ==="
check ".hermes.md exists" "[ -f /opt/data/.hermes.md ]"
check ".hermes.md size > 0" "[ -s /opt/data/.hermes.md ]"

# Summary
echo ""
echo "=== VERIFICATION SUMMARY ==="
echo "PASS: $PASS"
echo "FAIL: $FAIL"
TOTAL=$((PASS + FAIL))
PCT=0
[ $TOTAL -gt 0 ] && PCT=$((PASS * 100 / TOTAL))
echo "Score: $PCT% ($PASS/$TOTAL)"

if [ $FAIL -eq 0 ]; then
  echo ""
  echo "🎉 ALL CHECKS PASSED — Migration 100% successful!"
  exit 0
else
  echo ""
  echo "⚠ $FAIL checks failed — review above"
  exit 1
fi
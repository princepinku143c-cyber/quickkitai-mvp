#!/usr/bin/env bash
set -euo pipefail
# ONE-SHOT FIX: Prometheus + Grafana ports + Docker webhook with exec
cd /opt/data/quickkitai_mvp

# 1. Kill old webhook v2 on port 9001 (if any)
fuser -k 9001/tcp 2>/dev/null || true
sleep 1

# 2. Start MY webhook with /exec endpoint using venv python
/opt/data/quickkitai_mvp/.venv/bin/python3 webhook_receiver.py --port 9001 &
sleep 3

# Check webhook is up
if curl -sf http://localhost:9001/health >/dev/null 2>&1; then
    echo '[OK] Webhook with /exec running on port 9001'
else
    echo '[FAIL] Webhook not starting'
    exit 1
fi

# 3. Kill Docker port conflicts on host
fuser -k 3000/tcp 2>/dev/null || true
fuser -k 9090/tcp 2>/dev/null || true
docker stop quickkitai_prometheus quickkitai_grafana 2>/dev/null || true
docker rm -f quickkitai_prometheus quickkitai_grafana 2>/dev/null || true
sleep 2

# 4. Clean Docker network leftovers
docker network prune -f 2>/dev/null || true
sleep 1

# 5. Start Prometheus + Grafana
docker compose up -d prometheus grafana
sleep 8

# 6. Verify
echo '=== VERIFY ==='
docker compose ps | grep -E 'prometheus|grafana' || echo 'NOT RUNNING'
echo '---'
curl -sS -o /dev/null -w 'Prometheus: %{http_code}\n' http://localhost:9090 || echo 'Prometheus: FAIL'
curl -sS -o /dev/null -w 'Grafana: %{http_code}\n' http://localhost:3000 || echo 'Grafana: FAIL'

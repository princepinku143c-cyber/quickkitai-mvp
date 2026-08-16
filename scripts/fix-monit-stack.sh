#!/usr/bin/env bash
set -euo pipefail

cd /opt/data/quickkitai_mvp

echo '=== 1) KILLING PORT CONFLICTS ==='
fuser -k 3000/tcp 2>/dev/null || true
pkill -f quickkitai_grafana 2>/dev/null || true
pkill -f quickkitai_prometheus 2>/dev/null || true
sleep 2

echo '=== 2) COMPOSE FILE SAHI HAI KYA? ==='
mkdir -p prometheus

cat > prometheus/prometheus.yml << 'CFGEOF'
global:
  scrape_interval: 15s
scrape_configs:
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']
  - job_name: 'agent_manager'
    static_configs:
      - targets: ['172.17.0.1:8087']
CFGEOF

echo '=== 3) DOCKER COMPOSE DOWN CLEAN ==='
docker compose down prometheus grafana 2>/dev/null || true
sleep 3

echo '=== 4) START PROMETHEUS + GRAFANA ==='
docker compose up -d prometheus grafana
sleep 8

echo '=== 5) VERIFY ==='
docker compose ps | grep -E 'prometheus|grafana' || true

echo '--- HEALTH ---'
curl -sS -o /dev/null -w 'Prometheus: %{http_code}\n' http://localhost:9090 || echo 'Prometheus: FAIL'
sleep 2
curl -sS -o /dev/null -w 'Grafana: %{http_code}\n' http://localhost:3000 || echo 'Grafana: FAIL'

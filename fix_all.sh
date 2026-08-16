#!/bin/bash
set -euo pipefail

echo "=== STEP 1: Fix PostgreSQL - Create missing user and databases ==="
docker exec quickkitai_postgres psql -U postgres -c "CREATE ROLE quickkitai WITH LOGIN PASSWORD 'quickkitai_secure_2026';" 2>/dev/null || echo "Role may exist, continuing..."
docker exec quickkitai_postgres psql -U postgres -c "CREATE DATABASE n8n OWNER quickkitai;" 2>/dev/null || echo "DB n8n may exist"
docker exec quickkitai_postgres psql -U postgres -c "GRANT ALL PRIVILEGES ON DATABASE quickkitai TO quickkitai;" 2>/dev/null
docker exec quickkitai_postgres psql -U postgres -c "GRANT ALL PRIVILEGES ON DATABASE n8n TO quickkitai;" 2>/dev/null

echo "=== STEP 2: Fix docker-compose.yml healthcheck URLs ==="
cd /opt/data/quickkitai_mvp
# Fix Twenty CRM healthcheck: port 3000 not 3001, endpoint /healthz
sed -i 's|http://localhost:3001/healthz|http://localhost:3000/healthz|g' docker-compose.yml
# Fix Qdrant healthcheck: /healthzz -> /healthz
sed -i 's|/healthzz|/healthz|g' docker-compose.yml

echo "=== STEP 3: Restart affected containers ==="
docker compose restart quickkitai_postgres quickkitai_n8n quickkitai_twenty quickkitai_qdrant

echo "=== STEP 4: Wait and verify ==="
sleep 15
echo "--- Postgres users ---"
docker exec quickkitai_postgres psql -U postgres -c "\du" 2>/dev/null || echo "Postgres still fixing..."
echo "--- Container status ---"
docker compose ps --format "table {{.Service}}\t{{.State}}\t{{.Health}}"

echo "=== STEP 5: Test n8n health ==="
curl -s -o /dev/null -w "%{http_code}" http://localhost:5678/healthz && echo " - n8n healthz OK" || echo " - n8n healthz FAIL"

echo "=== STEP 6: Test Twenty CRM health ==="
curl -s -o /dev/null -w "%{http_code}" http://localhost:3001/healthz && echo " - Twenty CRM healthz OK" || echo " - Twenty CRM healthz FAIL"

echo "=== STEP 7: Test Qdrant health ==="
curl -s -o /dev/null -w "%{http_code}" http://localhost:6333/healthz && echo " - Qdrant healthz OK" || echo " - Qdrant healthz FAIL"

echo "=== ALL DONE ==="
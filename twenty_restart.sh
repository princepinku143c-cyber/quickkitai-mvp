#!/bin/bash
# Restart Twenty and check all processes
echo "=== RESTART TWENTY ==="
cd /opt/data/quickkitai_mvp && docker compose restart twenty 2>&1
echo ""
echo "Waiting 30s for startup..."
sleep 30
echo "=== PROCESSES ==="
docker exec quickkitai_twenty sh -c "ps aux 2>/dev/null | head -15" 2>/dev/null
echo ""
echo "=== TABLES NOW? ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT table_schema, table_name FROM information_schema.tables WHERE table_schema='core' AND table_name IN ('user','workspace','keyValuePair') LIMIT 10;" 2>/dev/null
echo ""
echo "=== HTTP CHECK ==="
curl -s -o /dev/null -w "HTTP: %{http_code}" --max-time 5 http://localhost:3001/
echo ""

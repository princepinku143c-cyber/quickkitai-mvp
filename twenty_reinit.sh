#!/bin/bash
# Drop and recreate database
echo "=== DROP CORE SCHEMA ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "DROP SCHEMA IF EXISTS core CASCADE;" 2>/dev/null
echo "Dropped. Restarting..."
cd /opt/data/quickkitai_mvp && docker compose restart twenty 2>&1
echo "Waiting 45s for full init..."
sleep 45
echo "=== TABLES ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT table_schema, table_name FROM information_schema.tables WHERE table_schema='core' LIMIT 15;" 2>/dev/null
echo ""
echo "=== HTTP ==="
curl -s -o /dev/null -w "HTTP: %{http_code}" --max-time 5 http://localhost:3001/
echo ""

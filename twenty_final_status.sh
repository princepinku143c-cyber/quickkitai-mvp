#!/bin/bash
echo "=== FINAL SYSTEM STATUS ==="
echo ""
echo "--- DOCKER CONTAINERS ---"
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | grep -E "twenty|n8n|postgres|redis|qdrant|grafana|prometheus"
echo ""
echo "--- TWENTY HTTP ---"
curl -s -o /dev/null -w "Twenty UI: HTTP %{http_code}" --max-time 5 http://localhost:3001/
echo ""
echo "--- N8N HTTP ---"
curl -s -o /dev/null -w "n8n: HTTP %{http_code}" --max-time 5 http://localhost:5678/
echo ""
echo "--- DATABASE ---"
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT table_schema, count(*) FROM information_schema.tables WHERE table_schema='core' GROUP BY table_schema;" 2>/dev/null
echo ""
echo "--- READY ---"
echo "Twenty CRM: http://$HOSTNAME:3001"
echo "n8n: http://$HOSTNAME:5678"
echo "Grafana: http://$HOSTNAME:3030"

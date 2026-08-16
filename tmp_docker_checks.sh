#!/bin/sh
echo "=== KUMA MONITORS ==="
curl -s --connect-timeout 5 http://localhost:3001/api/v1/monitors 2>&1
echo ""
echo "=== GRAFANA DATASOURCES ==="
curl -s --connect-timeout 5 http://localhost:3000/api/datasources 2>&1
echo ""
echo "=== PROMETHEUS UP ==="
curl -s --connect-timeout 5 'http://localhost:9090/api/v1/query?query=up' 2>&1
echo ""
echo "=== N8N WORKFLOWS ==="
curl -s --connect-timeout 5 http://localhost:5678/rest/workflows -H "X-N8N-API-KEY: qkai_Yih9XkCAQvOmLU1h0wBCOQ==" 2>&1 | head -c 2000
echo ""
echo "=== GRAFANA HEALTH ==="
curl -s --connect-timeout 5 http://localhost:3000/api/health 2>&1
echo ""

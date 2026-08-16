#!/bin/bash
echo "Waiting 20 more seconds..."
sleep 20
echo "=== HTTP CHECK ==="
curl -s -o /dev/null -w "HTTP: %{http_code}" --max-time 5 http://localhost:3001/
echo ""
echo "=== DOCKER STATUS ==="
docker ps --filter name=quickkitai_twenty --format "{{.Names}} {{.Status}}"
echo ""
echo "=== LOGS ==="
docker logs quickkitai_twenty --tail 5 2>&1
echo ""

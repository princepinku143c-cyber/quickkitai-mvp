#!/bin/bash
echo "=== N8N WORKFLOWS ==="
curl -s -u admin:quickkitai_admin_2026 http://localhost:5678/rest/workflows 2>/dev/null | python3 -c "
import sys,json
try:
    d=json.load(sys.stdin)
    data=d.get('data',[])
    print(f'Total: {len(data)} workflows')
    for w in data:
        print(f'  - {w.get(\"name\",\"?\")} (id={w.get(\"id\",\"?\")})')
except Exception as e: print(f'Error: {e}')
" 2>/dev/null
echo ""
echo "=== TWENTY ==="
curl -s -o /dev/null -w "HTTP %{http_code}" --max-time 5 http://localhost:3001/ 2>&1
echo ""
docker ps --filter name=twenty --format "{{.Names}} {{.Status}}"

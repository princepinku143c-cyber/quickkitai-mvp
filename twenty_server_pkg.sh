#!/bin/bash
# Find twenty-server migration commands
echo "=== SERVER PACKAGE ==="
docker exec quickkitai_twenty sh -c "cat /app/packages/twenty-server/package.json 2>/dev/null | grep -E '\"command|\"migrate|\"worker|\"start' | head -10" 2>/dev/null
echo ""
echo "=== DIST STRUCTURE ==="
docker exec quickkitai_twenty sh -c "ls /app/packages/twenty-server/dist/ 2>/dev/null | head -10" 2>/dev/null
echo ""
echo "=== WORKER CMD ==="
docker exec quickkitai_twenty sh -c "cat /app/packages/twenty-server/package.json 2>/dev/null | python3 -c \"import sys,json; d=json.load(sys.stdin); [print(k,v) for k,v in d.get('scripts',{}).items() if 'worker' in k.lower() or 'migrate' in k.lower() or 'start' in k.lower()]\"" 2>/dev/null
echo ""

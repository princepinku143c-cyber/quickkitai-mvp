#!/bin/bash
echo "=== ENTRYPOINT ==="
docker exec quickkitai_twenty sh -c "head -30 /app/entrypoint.sh" 2>/dev/null
echo ""
echo "=== LOGS ==="
docker logs quickkitai_twenty --tail 10 2>&1

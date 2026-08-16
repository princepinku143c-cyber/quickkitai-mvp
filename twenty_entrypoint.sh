#!/bin/bash
# Check entrypoint flow
echo "=== ENTRYPOINT ==="
docker exec quickkitai_twenty sh -c "cat /app/entrypoint.sh 2>/dev/null" | head -30
echo ""
echo "=== SERVER LOGS ==="
docker logs quickkitai_twenty --tail 15 2>&1 | grep -i "migrate\|error\|listen\|started\|database" | head -10
echo ""
echo "=== TEST DB CONNECT ==="
docker exec quickkitai_twenty sh -c "node -e \"const {Client} = require('pg'); const c = new Client({connectionString: 'postgres://twenty:twenty_secure_2026@twenty-db:5432/twenty'}); c.connect().then(()=>console.log('DB OK')).catch(e=>console.log('DB FAIL',e.message))\"" 2>/dev/null
echo ""

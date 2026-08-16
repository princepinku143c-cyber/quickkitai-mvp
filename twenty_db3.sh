#!/bin/bash
# Check core schema
echo "=== SCHEMAS ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "\dn" 2>/dev/null
echo ""
echo "=== TABLES IN CORE ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT table_schema, table_name FROM information_schema.tables WHERE table_schema='core' LIMIT 15;" 2>/dev/null
echo ""
echo "=== TWENTY LOGS ==="
docker logs quickkitai_twenty --tail 5 2>&1 | grep -i "listen\|started\|error" | head -5
echo ""
echo "=== TEST SERVER ==="
curl -s --max-time 5 -o /dev/null -w "%{http_code}" http://localhost:3001/
echo ""

#!/bin/bash
# Check PostgreSQL databases in twenty container
echo "=== LIST DATABASES ==="
docker exec quickkitai_twenty_db psql -U postgres -c "\l" 2>/dev/null | head -20
echo ""
echo "=== CHECK twenty DB TABLES ==="
docker exec quickkitai_twenty_db psql -U postgres -d twenty -c "SELECT table_schema, table_name FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog','information_schema') LIMIT 10;" 2>/dev/null
echo ""
echo "=== ALSO CHECK quickkitai DB ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT current_database(), current_user;" 2>/dev/null
echo ""

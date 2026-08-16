#!/usr/bin/env bash
# QuickKitAI — Start actual compose services that exist in docker-compose.yml
set -euo pipefail
cd /opt/data/quickkitai_mvp
echo 'Starting postgres redis qdrant n8n ...'
docker compose up -d postgres redis qdrant n8n
docker compose ps
echo '---'
echo 'Verify:'
echo ' - n8n:      http://200.97.174.111:5678'
echo ' - Postgres: localhost:5432'
echo ' - Redis:    localhost:6379'
echo ' - Qdrant:   http://200.97.174.111:6333'

#!/usr/bin/env bash
set -euo pipefail
cd /opt/data/quickkitai_mvp

# 1) Fix docker-compose.yml: overwrite with working monit stack
cat > docker-compose.yml << 'EOF'
version: '3.8'

services:
  postgres:
    image: postgres:16-alpine
    container_name: quickkitai_postgres
    environment:
      POSTGRES_DB: quickkitai
      POSTGRES_USER: quickkitai
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-quickkitai_secure_2026}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U quickkitai -d quickkitai"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - quickkitai_net

  redis:
    image: redis:7-alpine
    container_name: quickkitai_redis
    command: redis-server --appendonly yes --maxmemory 256mb --maxmemory-policy allkeys-lru
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - quickkitai_net

  qdrant:
    image: qdrant/qdrant:v1.12.0
    container_name: quickkitai_qdrant
    environment:
      QDRANT__SERVICE__HTTP_PORT: 6333
      QDRANT__SERVICE__GRPC_PORT: 6334
    volumes:
      - qdrant_data:/qdrant/storage
    ports:
      - "6333:6333"
      - "6334:6334"
    healthcheck:
      test: ["CMD", "wget", "-q", "--spider", "http://localhost:6333/healthzz"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - quickkitai_net

  n8n:
    image: n8nio/n8n:1.65.0
    container_name: quickkitai_n8n
    environment:
      N8N_HOST: 0.0.0.0
      N8N_PORT: 5678
      N8N_PROTOCOL: http
      N8N_EDITOR_BASE_URL: http://localhost:5678
      WEBHOOK_URL: http://localhost:5678
      GENERIC_TIMEZONE: Asia/Kolkata
      DB_TYPE: postgresdb
      DB_POSTGRESDB_HOST: postgres
      DB_POSTGRESDB_PORT: 5432
      DB_POSTGRESDB_DATABASE: quickkitai
      DB_POSTGRESDB_USER: quickkitai
      DB_POSTGRESDB_PASSWORD: ${POSTGRES_PASSWORD:-quickkitai_secure_2026}
      N8N_BASIC_AUTH_ACTIVE: "true"
      N8N_BASIC_AUTH_USER: admin
      N8N_BASIC_AUTH_PASSWORD: ${N8N_PASSWORD:-quickkitai_admin_2026}
      N8N_METRICS: "true"
      QUEUE_BULL_REDIS_HOST: redis
      QUEUE_BULL_REDIS_PORT: 6379
      QUEUE_BULL_REDIS_DB: 1
      EXECUTIONS_MODE: queue
    ports:
      - "5678:5678"
    volumes:
      - n8n_data:/home/node/.n8n
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "wget", "-q", "--spider", "http://localhost:5678/healthz"]
      interval: 30s
      timeout: 10s
      retries: 3
    networks:
      - quickkitai_net

  prometheus:
    image: prom/prometheus:v2.53.0
    container_name: quickkitai_prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    networks:
      - quickkitai_net

  grafana:
    image: grafana/grafana:11.1.0
    container_name: quickkitai_grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_USER=admin
      - GF_SECURITY_ADMIN_PASSWORD=quickkitai_grafana_2026
    volumes:
      - grafana_data:/var/lib/grafana
    depends_on:
      - prometheus
    networks:
      - quickkitai_net

volumes:
  postgres_data:
  redis_data:
  qdrant_data:
  n8n_data:
  prometheus_data:
  grafana_data:

networks:
  quickkitai_net:
    driver: bridge
EOF

# 2) Prometheus config with correct Docker bridge IP
mkdir -p prometheus
cat > prometheus/prometheus.yml << 'EOF'
global:
  scrape_interval: 15s
scrape_configs:
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']
  - job_name: 'agent_manager'
    static_configs:
      - targets: ['172.17.0.1:8087']
EOF

# 3) Start monitoring stack
docker compose up -d prometheus grafana
docker compose ps

echo '---'
echo 'Verify:'
curl -sS -o /dev/null -w 'Prometheus: %{http_code}\n' http://localhost:9090 || true
curl -sS -o /dev/null -w 'Grafana: %{http_code}\n' http://localhost:3000 || true

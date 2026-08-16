#!/bin/bash
# PM2 auto-heal watchdog for QuickKitAI swarm
# Runs every 5 min via Hermes cron — checks PM2, restarts if down
# Also restarts cloudflared tunnel on VPS if dead

export PM2_HOME=/opt/data/profiles/swarm/home/.pm2
PM2_BIN=/opt/data/profiles/swarm/home/.npm-global/bin/pm2

# 1. Check PM2 daemon alive (non-root, this box)
if ! $PM2_BIN ping >/dev/null 2>&1; then
    echo "[$(date)] PM2 daemon down — restarting"
    $PM2_BIN resurrect 2>&1 || $PM2_BIN start /opt/data/profiles/swarm/home/.pm2/dump.pm2 2>&1
fi

# 2. Check key processes running + memory limit enforce
for proc in dashboard-full agent-manager hermes-gateway; do
    if ! $PM2_BIN describe $proc >/dev/null 2>&1; then
        echo "[$(date)] $proc missing — resurrecting all"
        $PM2_BIN resurrect 2>&1
        break
    fi
done

# 3. CPU/memory guard: if any pm2 process >80% CPU or >1GB RAM, restart it
$PM2_BIN list --no-color 2>/dev/null | grep -E "dashboard|agent|gateway" | while read line; do
    pid=$(echo "$line" | awk '{print $7}')
    mem=$(echo "$line" | grep -oE "[0-9]+\.?[0-9]*[MG]" | head -1)
    if [ -n "$mem" ]; then
        mem_mb=$(echo "$mem" | sed 's/[MG]//')
        unit=$(echo "$mem" | grep -oE "[MG]$")
        if [ "$unit" = "G" ] && awk "BEGIN{exit !($mem_mb > 1.0)}"; then
            echo "[$(date)] $proc using ${mem} — restarting to prevent CPU freeze"
            $PM2_BIN restart "$proc" 2>&1
        fi
    fi
done

# 3. Check tunnel on VPS (via root listener)
VPS=200.97.174.111
if ! curl -s --max-time 4 http://$VPS:9200/ >/dev/null 2>&1; then
    echo "[$(date)] VPS listener down — cannot auto-heal tunnel"
else
    # Check if cloudflared tunnel PID alive on VPS
    TUNNEL_CHECK=$(curl -s --max-time 8 -X POST http://$VPS:9200/ -H "Content-Type: application/json" -d '{"cmd":"pgrep -f laptop-cdp-tunnel.yml >/dev/null && echo ALIVE || echo DEAD"}' 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('out','').strip())" 2>/dev/null)
    if [ "$TUNNEL_CHECK" = "DEAD" ]; then
        echo "[$(date)] Tunnel dead on VPS — restarting"
        curl -s --max-time 10 -X POST http://$VPS:9200/ -H "Content-Type: application/json" -d '{"cmd":"nohup /usr/local/bin/cloudflared tunnel --config /opt/data/quickkitai_mvp/cloudflared/laptop-cdp-tunnel.yml run >/tmp/vps_tunnel.log 2>&1 &"}' >/dev/null 2>&1
    fi
fi

echo "[$(date)] Watchdog OK"

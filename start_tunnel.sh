#!/bin/bash
exec /opt/data/bin/cloudflared tunnel --config /opt/data/profiles/swarm/.cloudflared/laptop-cdp-config.yml run

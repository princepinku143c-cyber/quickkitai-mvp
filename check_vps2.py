#!/usr/bin/env python3
"""Check VPS state."""
import sys
sys.path.insert(0, '/opt/data/quickkitai_mvp')
from vps_webhook import exec_cmd

r = exec_cmd('hostname && echo "---ROOT---" && ls /opt/data/quickkitai_mvp/ 2>&1 && echo "---AGENTS---" && ls /opt/data/quickkitai_mvp/agents/ 2>&1 && echo "---ADK---" && ls /opt/data/quickkitai_mvp/agents_adk/ 2>&1 && echo "---CONFIG---" && ls /opt/data/quickkitai_mvp/config/ 2>&1', timeout=15)
print('SUCCESS:', r.get('success'))
print('OUT:', r.get('out', '')[:3000])
print('ERR:', r.get('err', '')[:500])
print('CODE:', r.get('code'))

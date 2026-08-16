import subprocess, os

def sh(cmd):
    r = subprocess.run(['bash','-c', cmd], capture_output=True, text=True, timeout=60)
    return (r.returncode, (r.stdout or r.stderr).strip()[-150:])

print("=== VERIFY #2 ===")
rc, out = sh("/opt/data/quickkitai_mvp/.venv-features/bin/python -c 'import browser_use, paperqa; print(\"browser_use+paperqa OK\")'")
print("py:", rc, out)
rc, out = sh("/opt/data/profiles/swarm/home/.local/bin/aider --version 2>&1 | head -1")
print("aider:", rc, out)
rc, out = sh("/opt/data/profiles/swarm/home/.npm-global/bin/mmdc --version 2>&1 | head -1")
print("mermaid:", rc, out)

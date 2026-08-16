#!/usr/bin/env python3
"""Check python and requests."""
import sys, os
print("Python:", sys.executable)
print("Version:", sys.version)

# Try importing requests
try:
    import requests
    print("requests: OK at", os.path.dirname(requests.__file__))
except ImportError as e:
    print("requests: NOT FOUND")
    # Try installing
    import subprocess
    r = subprocess.run([sys.executable, "-m", "uv", "pip", "install", "requests"], capture_output=True, text=True)
    print(r.stdout[-200:] if r.stdout else "")
    print(r.stderr[-200:] if r.stderr else "")

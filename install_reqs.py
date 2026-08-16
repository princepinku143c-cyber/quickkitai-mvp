#!/usr/bin/env python3
"""Install requests and test."""
import subprocess, sys

result = subprocess.run(
    [sys.executable, "-m", "uv", "pip", "install", "requests", "--system"],
    capture_output=True, text=True
)
print(result.stdout)
print(result.stderr)

try:
    import requests
    print("requests imported OK")
except ImportError as e:
    print(f"FAILED: {e}")

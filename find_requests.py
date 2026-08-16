#!/usr/bin/env python3
"""Check where requests is."""
import sys, os

# Try various ways
paths_to_try = [
    "/opt/data/quickkitai_mvp/.venv/lib/python3.13/site-packages",
]

for p in paths_to_try:
    if os.path.isdir(p):
        print(f"VENV site-packages exists at {p}")
        sys.path.insert(0, p)

# Check for requests
for p in sys.path:
    req_path = os.path.join(p, "requests")
    if os.path.isdir(req_path):
        print(f"requests FOUND at {req_path}")

# Try import
try:
    import requests
    print("SUCCESS: requests imported from", requests.__file__)
except ImportError:
    print("FAILED: requests still not importable")

# Show sys.path
print("\nPython sys.path:")
for p in sys.path:
    for x in ["site-packages", "dist-packages"]:
        if x in p:
            print(f"  {p}")

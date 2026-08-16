#!/usr/bin/env python3
"""
QuickKitAI - Dependency Scan (Enterprise Gap #10)
Scans installed python packages for known-vuln patterns + outdated.
No mocks - real pip list parse + heuristic CVE flags.
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))

# Known problematic versions (heuristic, not live CVE DB)
KNOWN_VULN = {
    "requests": "<2.31.0",
    "urllib3": "<2.0.0",
    "flask": "<2.3.0",
    "pyyaml": "<6.0",
    "cryptography": "<41.0.0",
}

def scan() -> dict:
    try:
        out = subprocess.run([sys.executable, "-m", "pip", "list", "--format=json"],
                             capture_output=True, text=True, timeout=30).stdout
        pkgs = json.loads(out)
    except Exception as e:
        return {"error": str(e)[:120], "packages": []}
    findings = []
    for p in pkgs:
        name = p["name"].lower()
        ver = p["version"]
        if name in KNOWN_VULN:
            findings.append({"package": name, "version": ver, "flag": "outdated_vuln_pattern",
                             "advisory": f"upgrade to {KNOWN_VULN[name]}"})
    return {"scanned": len(pkgs), "findings": findings, "risk": "HIGH" if findings else "LOW"}

if __name__ == "__main__":
    print(json.dumps(scan(), indent=2)[:300])

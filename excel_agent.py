#!/usr/bin/env python3
"""
Excel Agent - Actually calls Hermes agent from Excel via Office Scripts HTTP
Usage in Excel: =HERMES("your prompt here")
Setup: Excel Name Manager → HERMES → =LAMBDA(prompt, GetAgentResponse(prompt))
"""
import json, urllib.request, os

HERMES_API = "http://127.0.0.1:4860/api/agent/run"  # dashboard-first, local
# For remote: use https://dashboard.quickkitai.com/api/agent/run (auth needed)

def call_agent(prompt):
    """Called by Excel Office Script via Power Automate or direct fetch."""
    payload = {"prompt": prompt, "profile": "swarm"}
    try:
        req = urllib.request.Request(HERMES_API, data=json.dumps(payload).encode(),
            headers={"Content-Type":"application/json"}, method="POST", timeout=30)
        resp = json.loads(urllib.request.urlopen(req, timeout=35).read().decode("utf-8","ignore"))
        return resp.get("response", resp.get("result", "NO_RESPONSE"))[:500]
    except Exception as e:
        return f"ERR: {e}"

# Office Scripts TypeScript (paste in Excel):
OFFICE_SCRIPT = '''
function main(workbook: ExcelScript.Workbook, prompt: string) {
    const url = "http://127.0.0.1:4860/api/agent/run";
    const response = fetch(url, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({prompt: prompt, profile: "swarm"})
    }).then(r => r.json());
    return response.then(d => d.response || "NO_RESPONSE");
}
'''

if __name__ == "__main__":
    # Test locally (if dashboard API up)
    print("Excel Agent ready. Office Script:")
    print(OFFICE_SCRIPT)
    print("\nTo use: Excel → Insert → Office Scripts → Paste → Name Manager: HERMES = LAMBDA(prompt, GetAgentResponse(prompt))")

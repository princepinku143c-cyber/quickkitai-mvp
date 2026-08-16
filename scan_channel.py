#!/usr/bin/env python3
import subprocess, json
r = subprocess.run([".venv/bin/python", "-m", "yt_dlp", "--flat-playlist", "-J", "https://youtube.com/@tonbisaigarage"], capture_output=True, text=True, timeout=120)
try:
    d = json.loads(r.stdout)
    entries = d.get("entries", [])
    print("TOTAL VIDEOS:", len(entries))
    # Save fresh
    with open("/tmp/tonbi_fresh.txt", "w") as f:
        for e in entries:
            f.write(f"{e.get('id','')}|{e.get('title','')}|{e.get('view_count',0)}\n")
    print("Saved:", len(entries), "videos to /tmp/tonbi_fresh.txt")
except Exception as e:
    print("ERR:", e)
    print(r.stderr[:300])

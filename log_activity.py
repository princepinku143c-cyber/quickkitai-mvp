#!/usr/bin/env python3
"""
QUICKKITAI ACTIVITY LOGGER
- Appends every action to activity_log.md (compact)
- Called after each major task
- Usage: log_activity.py "ACTION" "files" "result"
"""
import sys, datetime, os

LOG = "/opt/data/quickkitai_mvp/activity_log.md"

def log(action, files="", result=""):
    now = datetime.datetime.now().strftime("%m-%d %H:%M")
    line = f"[{now}] {action}"
    if files:
        line += f" | files: {files}"
    if result:
        line += f" | result: {result}"
    line += "\n"
    
    # Insert under today's section or create new
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    entry = f"\n## {today} (auto)\n{line}"
    
    with open(LOG, "a") as f:
        f.write(entry)
    print(f"LOGGED: {line.strip()}")

if __name__ == "__main__":
    args = sys.argv[1:]
    log(args[0] if args else "unknown", args[1] if len(args)>1 else "", args[2] if len(args)>2 else "")

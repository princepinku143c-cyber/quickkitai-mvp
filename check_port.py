#!/usr/bin/env python3
"""Check what's listening on port 9000."""
import os

proc_dir = "/proc"
for pid_str in os.listdir(proc_dir):
    if not pid_str.isdigit():
        continue
    try:
        fd_dir = f"/proc/{pid_str}/fd"
        for fd_name in os.listdir(fd_dir):
            try:
                link = os.readlink(f"{fd_dir}/{fd_name}")
                if "9000" in link and "tcp" in link:
                    cmdline = open(f"/proc/{pid_str}/cmdline", "rb").read().replace(b"\x00", b" ").decode()
                    print(f"PID={pid_str} FD={fd_name}: {link}")
                    print(f"  CMD: {cmdline[:300]}")
            except OSError:
                pass
    except PermissionError:
        pass

# Also check /proc/net/tcp
with open("/proc/net/tcp") as f:
    for line in f:
        parts = line.strip().split()
        if len(parts) >= 10:
            local = parts[1]
            port_hex = local.split(":")[1] if ":" in local else ""
            if port_hex == "2328":  # 9000 in hex
                print(f"LISTENER: {line.strip()}")

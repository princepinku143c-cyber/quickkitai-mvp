#!/usr/bin/env python3
"""Kill process on port 9000 using /proc."""
import os
import signal

# Check if port is in use
port_hex = "2328"  # 9000 in hex
with open("/proc/net/tcp") as f:
    for line in f:
        parts = line.strip().split()
        if len(parts) >= 10 and parts[1].endswith(":" + port_hex):
            print(f"Port 9000 in use: {line.strip()}")
            # Get socket inode
            inode = parts[9]
            print(f"  Socket inode: {inode}")

# Find the PID from socket inode
for pid_str in os.listdir("/proc"):
    if not pid_str.isdigit():
        continue
    try:
        fd_dir = f"/proc/{pid_str}/fd"
        for fd_name in os.listdir(fd_dir):
            try:
                link = os.readlink(f"{fd_dir}/{fd_name}")
                if "socket:[" in link and f":{port_hex}" in link:
                    # Also check if it's actually listening on 9000
                    cmdline = open(f"/proc/{pid_str}/cmdline", "rb").read().replace(b"\x00", b" ").decode()
                    print(f"Killing PID {pid_str}: {cmdline[:200]}")
                    os.kill(int(pid_str), signal.SIGKILL)
                    print(f"  Killed")
            except (OSError, FileNotFoundError):
                pass
    except PermissionError:
        pass

print("Done clearing port 9000")

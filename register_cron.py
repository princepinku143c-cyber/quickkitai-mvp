#!/usr/bin/env python3
"""
QuickKitAI Sync Cron Registration Script

Registers a cron job that runs the sync pipeline every 15 minutes.
Uses 'crontab' command to install the job for the current user.

Usage:
  python3 register_cron.py              # Show current status
  python3 register_cron.py --install    # Install the cron job
  python3 register_cron.py --remove     # Remove the cron job
  python3 register_cron.py --path /custom/path/to/sync_agent_pipeline.py
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_PIPELINE = ROOT / "sync_agent_pipeline.py"
CRON_PATTERN = "quickkitai-sync-agent"
CRON_SCHEDULE = "*/15 * * * *"


def get_pipeline_path() -> Path:
    """Determine the actual path to the pipeline script."""
    for i, arg in enumerate(sys.argv):
        if arg == "--path" and i + 1 < len(sys.argv):
            return Path(sys.argv[i + 1])
    return DEFAULT_PIPELINE


def get_current_crontab() -> list[str]:
    """Get the current user's crontab as a list of lines."""
    try:
        result = subprocess.run(
            ["crontab", "-l"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            return result.stdout.splitlines()
        return []
    except (subprocess.SubprocessError, FileNotFoundError):
        return []


def set_crontab(lines: list[str]) -> bool:
    """Set the user's crontab."""
    content = "\n".join(lines) + "\n" if lines else "\n"
    try:
        proc = subprocess.run(
            ["crontab"],
            input=content,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if proc.returncode != 0:
            print(f"  ⚠ Failed to set crontab: {proc.stderr.strip()}", file=sys.stderr)
            return False
        return True
    except (subprocess.SubprocessError, FileNotFoundError) as e:
        print(f"  ⚠ crontab command not available: {e}", file=sys.stderr)
        return False


def find_cron_lines(lines: list[str]) -> list[tuple[int, str]]:
    """Find existing cron lines matching our pattern."""
    matches = []
    for i, line in enumerate(lines):
        line_stripped = line.strip()
        if line_stripped and not line_stripped.startswith("#"):
            if CRON_PATTERN in line_stripped:
                matches.append((i, line_stripped))
    return matches


def show_status() -> None:
    """Show current cron status."""
    print(f"🔍 QuickKitAI Sync Cron Status")
    print(f"   Pipeline: {get_pipeline_path()}")
    print(f"   Pattern:  {CRON_PATTERN}")
    print(f"   Schedule: {CRON_SCHEDULE}")
    print()

    crontab = get_current_crontab()
    matches = find_cron_lines(crontab)

    if matches:
        for idx, line in matches:
            print(f"   ✅ Found: {line}")
    else:
        print("   ❌ No cron job registered for QuickKitAI sync")


def install_cron() -> bool:
    """Install the cron job."""
    pipeline = get_pipeline_path()

    if not pipeline.exists():
        print(f"  ⚠ Pipeline script not found: {pipeline}", file=sys.stderr)
        return False

    python_bin = sys.executable
    cron_cmd = f"{python_bin} {pipeline.resolve()} --quiet"

    crontab = get_current_crontab()
    matches = find_cron_lines(crontab)

    if matches:
        print("   Cron job already exists. Updating...")
        # Remove old entries
        lines_to_remove = {idx for idx, _ in matches}
        crontab = [line for i, line in enumerate(crontab) if i not in lines_to_remove]

    # Add header comment and new entry
    crontab.append(f"# QuickKitAI sync pipeline (every 15 min) — {CRON_PATTERN}")
    crontab.append(f"{CRON_SCHEDULE} {cron_cmd}")

    if not set_crontab(crontab):
        return False

    print(f"   ✅ Cron job installed:")
    print(f"      {CRON_SCHEDULE} {cron_cmd}")
    print(f"      Runs every 15 minutes")
    return True


def remove_cron() -> bool:
    """Remove the cron job."""
    crontab = get_current_crontab()
    matches = find_cron_lines(crontab)

    if not matches:
        print("   No QuickKitAI cron job found to remove.")
        return True

    # Find and remove the comment line too (the one right before the cron entry)
    lines_to_remove = set()
    for idx, _ in matches:
        lines_to_remove.add(idx)
        # Also remove a preceding comment line if it exists and matches
        if idx > 0 and crontab[idx - 1].strip().startswith("#") and CRON_PATTERN in crontab[idx - 1]:
            lines_to_remove.add(idx - 1)

    crontab = [line for i, line in enumerate(crontab) if i not in lines_to_remove]

    if not set_crontab(crontab):
        return False

    print(f"   ✅ Cron job removed ({len(matches)} entry/entries)")
    return True


def main() -> int:
    action = "status"
    for arg in sys.argv[1:]:
        if arg in ("--install", "--remove"):
            action = arg.lstrip("-")
        if arg == "--help" or arg == "-h":
            print(__doc__)
            return 0

    print(f"📅 QuickKitAI Sync Cron Manager")
    print(f"   Pipeline: {get_pipeline_path().resolve()}")
    print()

    if action == "install":
        success = install_cron()
    elif action == "remove":
        success = remove_cron()
    else:
        show_status()
        success = True

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())

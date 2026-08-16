#!/usr/bin/env python3
"""Wrapper to start the webhook server with a specific port."""
import os
import sys

os.environ.setdefault("WEBHOOK_PORT", "9001")
os.environ.setdefault("WEBHOOK_HOST", "0.0.0.0")

# Import and run the receiver
sys.path.insert(0, "/opt/data/quickkitai_mvp")
import webhook_receiver
webhook_receiver.main()

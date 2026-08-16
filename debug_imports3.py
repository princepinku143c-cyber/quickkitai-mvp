#!/usr/bin/env python3
"""Quick dependency check."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Check base_agent import chain
try:
    from agents.base_agent import BaseAgent
    print("base_agent imported OK")
except Exception as e:
    print(f"base_agent import failed: {e}")
    import traceback
    traceback.print_exc()

# Check ranking_data import
try:
    from agents.ranking_data import TARGET_KEYWORDS, SOURCES, get_store, save_check, get_latest
    print("ranking_data imported OK")
except Exception as e:
    print(f"ranking_data import failed: {e}")

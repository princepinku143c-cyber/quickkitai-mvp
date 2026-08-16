#!/usr/bin/env python3
"""
EARLY STOP - Wasted Toolcall Optimizer
- Stops agent when answer found (no extra calls)
- Token budget per task
- Saves API cost + speeds response
"""
import json, os

CONFIG = "/opt/data/quickkitai_mvp/early_stop_config.json"

def load_config():
    if os.path.exists(CONFIG):
        with open(CONFIG) as f:
            return json.load(f)
    return {
        "max_tool_calls": 8,        # Hard limit per task
        "stop_on_answer": True,     # Stop when final answer detected
        "token_budget": 4000,       # Soft limit
        "reflection_prompt": (
            "If you already have enough information to fully answer the user's "
            "request, STOP calling tools and give the final answer now. Do NOT "
            "make redundant tool calls. Being efficient is prioritized."
        )
    }

def save_config(cfg):
    with open(CONFIG, 'w') as f:
        json.dump(cfg, f, indent=2)

def get_reflection_prompt():
    """Inject into system prompt for early stop."""
    cfg = load_config()
    return cfg["reflection_prompt"]

def check_stop(tool_calls_made, tokens_used):
    """Returns True if agent should stop."""
    cfg = load_config()
    if tool_calls_made >= cfg["max_tool_calls"]:
        return True, "max_tool_calls reached"
    if tokens_used >= cfg["token_budget"]:
        return True, "token_budget reached"
    return False, ""

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "show":
        cfg = load_config()
        print(json.dumps(cfg, indent=2))
        print("\nReflection prompt (inject into system):")
        print(get_reflection_prompt())
    elif len(sys.argv) > 1 and sys.argv[1] == "test":
        stop, reason = check_stop(8, 3500)
        print(f"Stop? {stop} | Reason: {reason}")

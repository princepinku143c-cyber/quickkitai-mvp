"""KeyRouterSkill Health Check & Rotation — standalone runner.
Runs the full health check workflow and reports results to stdout."""
import json
import os
import sys

# Ensure we can import from smart_skills
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from smart_skills.skills.key_router_skill import KeyRouterSkill

def main():
    pool_path = "/opt/data/profiles/swarm/key_pool.json"

    # 1. Instantiate the skill
    skill = KeyRouterSkill(pool_path=pool_path)

    # 2. Check pool status
    status = skill.pool_status()
    print("=== POOL STATUS ===")
    print(json.dumps(status.data if status.success else {"error": status.error}, indent=2))

    pool = skill._pool
    raw_keys = pool.get("_raw_keys", [])

    if not raw_keys:
        print("\n❌ No keys configured in pool. No health check possible.")
        print("=> If you have OpenCode Zen API keys, use:")
        print("   key_router = KeyRouterSkill()")
        print("   key_router.configure(['your_key_here'])")
        sys.exit(0)

    # 3. Check active key
    active_idx = pool.get("active_index", 0)
    active_key = raw_keys[active_idx] if active_idx < len(raw_keys) else None

    if not active_key:
        print(f"\n❌ Active index {active_idx} out of range (pool has {len(raw_keys)} keys)")
        sys.exit(1)

    # Check health using the module-level function
    from smart_skills.skills.key_router_skill import _check_key_health
    healthy, error_msg = _check_key_health(active_key)

    print(f"\n=== HEALTH CHECK: Key[{active_idx}] ===")
    print(f"Healthy: {healthy}")
    if error_msg:
        print(f"Error: {error_msg}")

    # 4. If 429 detected, rotate
    if not healthy and error_msg and error_msg.startswith("429"):
        print("\n⚠️  429 RATE LIMIT DETECTED — Rotating keys...")
        
        # Mark current key unhealthy
        pool["keys"][active_idx]["healthy"] = False
        pool["keys"][active_idx]["last_error"] = error_msg
        pool["keys"][active_idx]["last_check"] = __import__('datetime').datetime.now(
            __import__('datetime').timezone.utc
        ).isoformat(timespec="seconds")

        # Rotate
        rotate_result = skill.rotate()
        print(f"Rotate result: {json.dumps(rotate_result.data if rotate_result.success else rotate_result.error, indent=2)}")

        # Apply
        apply_result = skill.apply_active_key()
        print(f"Apply result: {json.dumps(apply_result.data if apply_result.success else apply_result.error, indent=2)}")

        new_idx = pool.get("active_index", 0)
        print(f"\n🔄 KEY SWAP EVENT: index {active_idx} → index {new_idx}")
        print(f"Reason: OpenCode Zen API returned HTTP 429 (rate limit exceeded) on key[{active_idx}]")
        
        # Add to history
        pool.setdefault("history", []).append({
            "ts": __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(timespec="seconds"),
            "from_index": active_idx,
            "to_index": new_idx,
            "reason": "429_rate_limit",
            "error": error_msg,
        })
        skill._pool = pool
        from smart_skills.skills.key_router_skill import _save_pool
        _save_pool(pool, pool_path)
        
        # Print final pool status
        print("\n=== UPDATED POOL STATUS ===")
        status2 = skill.pool_status()
        print(json.dumps(status2.data if status2.success else {"error": status2.error}, indent=2))

    elif not healthy:
        print(f"\n⚠️  Key[{active_idx}] unhealthy but not 429 ({error_msg}) — not rotating automatically.")
        # Still record the failure
        pool["keys"][active_idx]["healthy"] = False
        pool["keys"][active_idx]["last_error"] = error_msg
        pool["keys"][active_idx]["last_check"] = __import__('datetime').datetime.now(
            __import__('datetime').timezone.utc
        ).isoformat(timespec="seconds")
        from smart_skills.skills.key_router_skill import _save_pool
        _save_pool(pool, pool_path)
    else:
        print("\n✅ Key is healthy — no rotation needed.")
        # Update last_check
        pool["keys"][active_idx]["healthy"] = True
        pool["keys"][active_idx]["last_error"] = None
        pool["keys"][active_idx]["last_check"] = __import__('datetime').datetime.now(
            __import__('datetime').timezone.utc
        ).isoformat(timespec="seconds")
        from smart_skills.skills.key_router_skill import _save_pool
        _save_pool(pool, pool_path)

    print("\n=== DONE ===")

if __name__ == "__main__":
    main()

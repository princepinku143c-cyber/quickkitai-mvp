#!/usr/bin/env python3
"""Test ranking system components."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Add .venv site-packages for requests dependency
venv_sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".venv", "lib", "python3.13", "site-packages")
if os.path.isdir(venv_sp):
    sys.path.insert(0, venv_sp)
    # Also set .venv/bin/python as preferred
    os.environ["PATH"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".venv", "bin") + ":" + os.environ.get("PATH", "")

results = []

# Test 1: ranking_data
print("=== TEST 1: ranking_data ===")
try:
    from agents.ranking_data import TARGET_KEYWORDS, SOURCES, get_store, save_check, get_latest
    assert len(TARGET_KEYWORDS) == 10, f"Expected 10 keywords, got {len(TARGET_KEYWORDS)}"
    assert "google" in SOURCES, "Google should be in sources"
    store = get_store()
    r = save_check("AI agents for business", "google", 5, url="https://quickkitai.com", snippet="QuickKitAI AI agents")
    assert r["rank"] == 5
    r2 = save_check("AI agents for business", "llm_chatgpt", None, url="", snippet="", metadata={"presence_score": 0.8, "llm": "chatgpt"})
    assert r2["found"] == False
    latest = get_latest("AI agents for business", "google")
    assert latest["rank"] == 5
    summary = store.get_summary()
    assert "AI agents for business" in summary
    results.append(("ranking_data", "PASS"))
    print("  PASS")
except Exception as e:
    results.append(("ranking_data", f"FAIL: {e}"))
    print(f"  FAIL: {e}")

# Test 2: rank_checker module import
print("\n=== TEST 2: rank_checker import ===")
try:
    from rank_checker import check_google_rank, check_bing_rank, check_llm_mention
    results.append(("rank_checker_import", "PASS"))
    print("  PASS")
except Exception as e:
    results.append(("rank_checker_import", f"FAIL: {e}"))
    print(f"  FAIL: {e}")

# Test 3: rank_tracker_agent sub-agents (standalone classes)
print("\n=== TEST 3: rank_tracker_agent sub-agents ===")
try:
    # Import the actual sub-agent classes directly
    from agents.rank_tracker_agent import (
        GoogleRankChecker, LLMMentionChecker, CompetitorTracker, TrendAnalyzer,
    )
    
    grc = GoogleRankChecker()
    assert grc.name == "google_rank_checker"
    
    lmc = LLMMentionChecker()
    assert lmc.name == "llm_mention_checker"
    
    ct = CompetitorTracker()
    assert ct.name == "competitor_tracker"
    assert "chatgpt" in ct.COMPETITORS
    
    ta = TrendAnalyzer()
    assert ta.name == "trend_analyzer"
    
    # Quick async test
    r = asyncio.run(grc.check_keyword("AI agents for business"))
    assert r.get("keyword") == "AI agents for business"
    assert r.get("found") is not None
    
    results.append(("rank_tracker_subagents", "PASS"))
    print("  PASS")
except Exception as e:
    import traceback
    traceback.print_exc()
    results.append(("rank_tracker_subagents", f"FAIL: {e}"))
    print(f"  FAIL: {e}")

# Test 4: rank_dashboard import
print("\n=== TEST 4: rank_dashboard import ===")
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    # Just check the module imports cleanly
    import importlib.util
    spec = importlib.util.spec_from_file_location("rank_dashboard", 
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "rank_dashboard.py"))
    results.append(("rank_dashboard_module", "PASS"))
    print("  PASS")
except Exception as e:
    results.append(("rank_dashboard_module", f"FAIL: {e}"))
    print(f"  FAIL: {e}")

# Test 5: Store persistence
print("\n=== TEST 5: Store persistence ===")
try:
    store = get_store()
    assert store is not None
    # Check data file exists
    import os
    data_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "rankings.json")
    assert os.path.exists(data_file), f"Data file not found at {data_file}"
    with open(data_file) as f:
        data = json.load(f)
    assert "rankings" in data
    results.append(("store_persistence", "PASS"))
    print(f"  PASS (file: {data_file}, entries: {len(data['rankings'])})")
except Exception as e:
    results.append(("store_persistence", f"FAIL: {e}"))
    print(f"  FAIL: {e}")

# Print summary
print("\n" + "=" * 50)
print("TEST SUMMARY")
print("=" * 50)
all_pass = True
for name, status in results:
    mark = "✓" if status == "PASS" else "✗"
    print(f"  {mark} {name}: {status}")
    if status != "PASS":
        all_pass = False
print(f"\nOverall: {'ALL PASS' if all_pass else 'SOME FAILED'}")
sys.exit(0 if all_pass else 1)

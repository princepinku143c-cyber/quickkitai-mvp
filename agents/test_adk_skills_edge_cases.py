#!/usr/bin/env python3
"""
Edge-Case Full Test Suite for ADK Skills
Tests all 4 skills (ClientOnboarding, Reporting, GoogleSearchConsole, AIOverview)
with: bad inputs, missing fields, None data, LLM failures, type mismatches.
"""
import asyncio
import json
import sys
import os
import traceback

# Add parent to path so we can import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ──────────────────────────────────────────────
# 0. Monkey-patch the API key BEFORE importing
#    so real API calls don't leak / we can test
#    LLM failure behaviour deterministically.
# ──────────────────────────────────────────────
import agents.adk_skills as skills_module

# Save original for LLM-failure tests
_original_llm_call = skills_module.llm_call
_original_url = skills_module.API_URL
_original_key = skills_module.API_KEY

results = {"passed": 0, "failed": 0, "tests": []}


def record(name: str, passed: bool, detail: str = ""):
    results["tests"].append({"name": name, "passed": passed, "detail": detail})
    if passed:
        results["passed"] += 1
    else:
        results["failed"] += 1
    status = "PASS" if passed else "FAIL"
    print(f"  [{status}] {name}" + (f"  — {detail}" if detail else ""))


# ──────────────────────────────────────────────
# Helper: run an async skill method
# ──────────────────────────────────────────────
async def run_skill(skill_instance, context, label="unnamed"):
    try:
        result = await skill_instance.execute(context)
        return result, None
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"


async def test_all():
    # ==========================================================
    # A. ClientOnboardingSkill  —  form_data with company_name / services_needed
    # ==========================================================
    print("\n═══ ClientOnboardingSkill ═══")
    skill = skills_module.ClientOnboardingSkill()

    # A1  Happy path
    r, err = await run_skill(skill, {"form_data": {"company_name": "Acme", "services_needed": ["SEO", "CRM"]}}, "A1 happy")
    record("A1  happy path (valid dict, valid fields)", err is None and r and r.get("success") and r["company"] == "Acme" and r["services"] == ["SEO", "CRM"])

    # A2  Empty context  → company defaults to "Unknown" via .get("company_name", "Unknown")
    r, err = await run_skill(skill, {}, "A2 empty context")
    record("A2  empty context dict", err is None and r and r.get("success") and r["company"] == "Unknown" and r["services"] == [])

    # A3  context = None → normalized to {} → same as A2
    r, err = await run_skill(skill, None, "A3 context=None")
    record("A3  context=None", err is None and r and r.get("success") and r["company"] == "Unknown" and r["services"] == [])

    # A4  context = string
    r, err = await run_skill(skill, "garbage", "A4 context=str")
    record("A4  context=str (non-dict)", err is None and r and r.get("success"))

    # A5  context = list
    r, err = await run_skill(skill, [1, 2, 3], "A5 context=list")
    record("A5  context=list (non-dict)", err is None and r and r.get("success"))

    # A6  form_data missing entirely → company defaults to "Unknown"
    r, err = await run_skill(skill, {"no_form_here": True}, "A6 form_data missing")
    record("A6  form_data missing", err is None and r and r.get("success") and r["company"] == "Unknown" and r["services"] == [])

    # A7  form_data = None → `None or {}` yields {} → company defaults to "Unknown"
    r, err = await run_skill(skill, {"form_data": None}, "A7 form_data=None")
    record("A7  form_data=None", err is None and r and r.get("success") and r["company"] == "Unknown" and r["services"] == [])

    # A8  form_data = list → isinstance check catches → {} → company defaults to "Unknown"
    r, err = await run_skill(skill, {"form_data": ["a", "b"]}, "A8 form_data=list")
    record("A8  form_data=list (non-dict, caught by isinstance)", err is None and r and r.get("success") and r["company"] == "Unknown" and r["services"] == [])

    # A9  company_name = None
    r, err = await run_skill(skill, {"form_data": {"company_name": None}}, "A9 company_name=None")
    record("A9  company_name=None", err is None and r and r.get("success") and r["company"] == "")

    # A10 company_name = number
    r, err = await run_skill(skill, {"form_data": {"company_name": 123}}, "A10 company_name=int")
    record("A10 company_name=int (non-string)", err is None and r and r.get("success") and r["company"] == "123")

    # A11 company_name = list
    r, err = await run_skill(skill, {"form_data": {"company_name": ["a", "b"]}}, "A11 company_name=list")
    record("A11 company_name=list (non-string)", err is None and r and r.get("success") and "['a', 'b']" in r["company"])

    # A12 services_needed entirely missing
    r, err = await run_skill(skill, {"form_data": {"company_name": "Co"}}, "A12 services_needed missing")
    record("A12 services_needed missing", err is None and r and r.get("success") and r["services"] == [])

    # A13 services_needed = None
    r, err = await run_skill(skill, {"form_data": {"services_needed": None}}, "A13 services_needed=None")
    record("A13 services_needed=None", err is None and r and r.get("success") and r["services"] == [])

    # A14 services_needed = string (not list)
    r, err = await run_skill(skill, {"form_data": {"services_needed": "SEO"}}, "A14 services_needed=str")
    record("A14 services_needed=str (non-list)", err is None and r and r.get("success") and r["services"] == ["SEO"])

    # A15 services_needed = int
    r, err = await run_skill(skill, {"form_data": {"services_needed": 42}}, "A15 services_needed=int")
    record("A15 services_needed=int (wrapped to [str(int)])", err is None and r and r.get("success") and r["services"] == ["42"], detail=f"got {r['services']}" if r else "None")

    # A16 services_needed = empty list
    r, err = await run_skill(skill, {"form_data": {"services_needed": []}}, "A16 services_needed=[]")
    record("A16 services_needed=[]", err is None and r and r.get("success") and r["services"] == [])

    # A17 services_needed with mixed types
    r, err = await run_skill(skill, {"form_data": {"services_needed": ["SEO", 42, None]}}, "A17 services_needed mixed")
    record("A17 services_needed with mixed types", err is None and r and r.get("success"))

    # ==========================================================
    # B. ReportingSkill  —  client_id / period_days
    # ==========================================================
    print("\n═══ ReportingSkill ═══")
    skill2 = skills_module.ReportingSkill()

    # B1 Happy path
    r, err = await run_skill(skill2, {"client_id": "ClientA", "period_days": 30}, "B1 happy")
    record("B1  happy path", err is None and r and r.get("success") and r["client"] == "ClientA" and r["period_days"] == 30)

    # B2  Empty context → client defaults to "Unknown" via .get("client_id", "Unknown")
    r, err = await run_skill(skill2, {}, "B2 empty")
    record("B2  empty context", err is None and r and r.get("success") and r["client"] == "Unknown" and r["period_days"] == 30)

    # B3 context=None → normalized to {} → same as B2
    r, err = await run_skill(skill2, None, "B3 None context")
    record("B3  context=None", err is None and r and r.get("success") and r["client"] == "Unknown" and r["period_days"] == 30)

    # B4 client_id missing → defaults to "Unknown"
    r, err = await run_skill(skill2, {"period_days": 7}, "B4 client_id missing")
    record("B4  client_id missing", err is None and r and r.get("success") and r["client"] == "Unknown")

    # B5 client_id = None
    r, err = await run_skill(skill2, {"client_id": None}, "B5 client_id=None")
    record("B5  client_id=None", err is None and r and r.get("success") and r["client"] == "")

    # B6 client_id = number
    r, err = await run_skill(skill2, {"client_id": 999}, "B6 client_id=int")
    record("B6  client_id=int (non-string)", err is None and r and r.get("success") and r["client"] == "999")

    # B7 client_id = list
    r, err = await run_skill(skill2, {"client_id": ["x", "y"]}, "B7 client_id=list")
    record("B7  client_id=list", err is None and r and r.get("success") and "['x', 'y']" in r["client"])

    # B8 period_days missing
    r, err = await run_skill(skill2, {"client_id": "C"}, "B8 period_days missing")
    record("B8  period_days missing (default 30)", err is None and r and r.get("success") and r["period_days"] == 30)

    # B9 period_days = None
    r, err = await run_skill(skill2, {"period_days": None}, "B9 period_days=None")
    record("B9  period_days=None (default 30)", err is None and r and r.get("success") and r["period_days"] == 30)

    # B10 period_days = "15" (string convertible to int) → int("15") = 15
    r, err = await run_skill(skill2, {"period_days": "15"}, "B10 period_days=str")
    actual = r["period_days"] if r else "N/A"
    record("B10 period_days=str-convertible (int('15') → 15)", err is None and r and r.get("success") and r["period_days"] == 15,
           detail=f"got {actual}")

    # B11 period_days = unparseable string
    r, err = await run_skill(skill2, {"period_days": "not-a-number"}, "B11 period_days=badstr")
    actual = r["period_days"] if r else "N/A"
    record("B11 period_days=unparseable (default 30)", err is None and r and r.get("success") and r["period_days"] == 30,
           detail=f"got {actual}")

    # B12 period_days = float
    r, err = await run_skill(skill2, {"period_days": 30.5}, "B12 period_days=float")
    actual = r["period_days"] if r else "N/A"
    record("B12 period_days=float (not int)", err is None and r and r.get("success"),
           detail=f"got {actual}")

    # B13 period_days = list
    r, err = await run_skill(skill2, {"period_days": [7]}, "B13 period_days=list")
    actual = r["period_days"] if r else "N/A"
    record("B13 period_days=list (unparseable, default 30)", err is None and r and r.get("success") and r["period_days"] == 30,
           detail=f"got {actual}")

    # B14 period_days = 0
    r, err = await run_skill(skill2, {"period_days": 0}, "B14 period_days=0")
    record("B14 period_days=0", err is None and r and r.get("success") and r["period_days"] == 0)

    # B15 period_days = negative
    r, err = await run_skill(skill2, {"period_days": -1}, "B15 period_days=-1")
    record("B15 period_days=-1 (edge: negative)", err is None and r and r.get("success") and r["period_days"] == -1)

    # ==========================================================
    # C. GoogleSearchConsoleSkill  —  keywords
    # ==========================================================
    print("\n═══ GoogleSearchConsoleSkill ═══")
    skill3 = skills_module.GoogleSearchConsoleSkill()

    # C1 Happy path
    r, err = await run_skill(skill3, {"keywords": ["ai agents", "machine learning"]}, "C1 happy")
    record("C1  happy path", err is None and r and r.get("success") and r["keywords"] == ["ai agents", "machine learning"])

    # C2 Empty context
    r, err = await run_skill(skill3, {}, "C2 empty")
    record("C2  empty context (defaults to ['ai agents'])", err is None and r and r.get("success") and r["keywords"] == ["ai agents"])

    # C3 context=None
    r, err = await run_skill(skill3, None, "C3 None context")
    record("C3  context=None (defaults)", err is None and r and r.get("success") and r["keywords"] == ["ai agents"])

    # C4 keywords missing
    r, err = await run_skill(skill3, {"not_keywords": True}, "C4 keywords missing")
    record("C4  keywords missing (defaults)", err is None and r and r.get("success") and r["keywords"] == ["ai agents"])

    # C5 keywords = None
    r, err = await run_skill(skill3, {"keywords": None}, "C5 keywords=None")
    record("C5  keywords=None (defaults)", err is None and r and r.get("success") and r["keywords"] == ["ai agents"])

    # C6 keywords = string
    r, err = await run_skill(skill3, {"keywords": "just one keyword"}, "C6 keywords=str")
    record("C6  keywords=str (wrapped into list)", err is None and r and r.get("success") and r["keywords"] == ["just one keyword"])

    # C7 keywords = int
    r, err = await run_skill(skill3, {"keywords": 42}, "C7 keywords=int")
    record("C7  keywords=int (wrapped)", err is None and r and r.get("success") and r["keywords"] == ["42"])

    # C8 keywords = empty list
    r, err = await run_skill(skill3, {"keywords": []}, "C8 keywords=[]")
    record("C8  keywords=[]", err is None and r and r.get("success") and r["keywords"] == [])

    # C9 keywords with non-string items
    r, err = await run_skill(skill3, {"keywords": ["SEO", 42, None, True]}, "C9 keywords mixed types")
    record("C9  keywords with mixed types", err is None and r and r.get("success") and r["keywords"] == ["SEO", "42", "None", "True"])

    # ==========================================================
    # D. AIOverviewSkill  —  query / platforms
    # ==========================================================
    print("\n═══ AIOverviewSkill ═══")
    skill4 = skills_module.AIOverviewSkill()

    # D1 Happy path
    r, err = await run_skill(skill4, {"query": "brand name", "platforms": ["chatgpt"]}, "D1 happy")
    record("D1  happy path", err is None and r and r.get("success") and r["query"] == "brand name" and r["platforms"] == ["chatgpt"])

    # D2 Empty context
    r, err = await run_skill(skill4, {}, "D2 empty")
    record("D2  empty context (default query+platforms)", err is None and r and r.get("success") and r["query"] == "AI agents" and r["platforms"] == ["chatgpt", "gemini", "perplexity"])

    # D3 context=None
    r, err = await run_skill(skill4, None, "D3 None context")
    record("D3  context=None (defaults)", err is None and r and r.get("success"))

    # D4 query missing
    r, err = await run_skill(skill4, {"platforms": ["gemini"]}, "D4 query missing")
    record("D4  query missing (default 'AI agents')", err is None and r and r.get("success") and r["query"] == "AI agents")

    # D5 query = None
    r, err = await run_skill(skill4, {"query": None}, "D5 query=None")
    record("D5  query=None (default 'AI agents')", err is None and r and r.get("success") and r["query"] == "AI agents")

    # D6 query = number
    r, err = await run_skill(skill4, {"query": 123}, "D6 query=int")
    record("D6  query=int (converted to str)", err is None and r and r.get("success") and r["query"] == "123")

    # D7 query = list
    r, err = await run_skill(skill4, {"query": ["a", "b"]}, "D7 query=list")
    record("D7  query=list", err is None and r and r.get("success") and "['a', 'b']" in r["query"])

    # D8 platforms missing
    r, err = await run_skill(skill4, {"query": "test"}, "D8 platforms missing")
    record("D8  platforms missing (defaults)", err is None and r and r.get("success") and r["platforms"] == ["chatgpt", "gemini", "perplexity"])

    # D9 platforms = None
    r, err = await run_skill(skill4, {"platforms": None}, "D9 platforms=None")
    record("D9  platforms=None (defaults)", err is None and r and r.get("success") and r["platforms"] == ["chatgpt", "gemini", "perplexity"])

    # D10 platforms = string
    r, err = await run_skill(skill4, {"platforms": "gemini"}, "D10 platforms=str")
    record("D10 platforms=str (wrapped into list)", err is None and r and r.get("success") and r["platforms"] == ["gemini"])

    # D11 platforms = int → wrapped to [7] (raw_platforms, not str-converted platforms list)
    r, err = await run_skill(skill4, {"platforms": 7}, "D11 platforms=int")
    record("D11 platforms=int (wrapped to [int])", err is None and r and r.get("success") and r["platforms"] == [7],
           detail=f"got {r['platforms']}" if r else "None")

    # D12 platforms = empty list
    r, err = await run_skill(skill4, {"platforms": []}, "D12 platforms=[]")
    record("D12 platforms=[]", err is None and r and r.get("success") and r["platforms"] == [])

    # D13 platforms with mixed items
    r, err = await run_skill(skill4, {"platforms": ["chatgpt", None, 99]}, "D13 platforms mixed")
    record("D13 platforms with mixed items", err is None and r and r.get("success"))

    # ==========================================================
    # E. LLM failure tests  —  API key / URL broken
    # ==========================================================
    print("\n═══ LLM Failure / Edge Cases ═══")

    # E1 Temporarily break the API URL
    skills_module.API_URL = "https://nonexistent-api.example.com/invalid"
    r, err = await run_skill(skill, {"form_data": {"company_name": "Test"}}, "E1 broken URL")
    skills_module.API_URL = _original_url  # restore
    record("E1  broken API URL (llm_call catches)", err is None and r and r.get("success"))

    # E2 Temporarily break the API key
    skills_module.API_KEY = "bad-key-12345"
    r, err = await run_skill(skill, {"form_data": {"company_name": "Test"}}, "E2 bad API key")
    skills_module.API_KEY = _original_key  # restore
    record("E2  bad API key (llm_call catches)", err is None and r and r.get("success"))

    # E3 Test llm_call directly with non-string
    try:
        result = skills_module.llm_call(42)
        record("E3  llm_call(int)", isinstance(result, str) and len(result) > 0)
    except Exception as ex:
        record("E3  llm_call(int)", False, detail=str(ex))

    # E4 Test llm_call with None
    try:
        result = skills_module.llm_call(None)
        record("E4  llm_call(None)", isinstance(result, str) and len(result) > 0)
    except Exception as ex:
        record("E4  llm_call(None)", False, detail=str(ex))

    # E5 Test llm_call with empty string
    try:
        result = skills_module.llm_call("")
        record("E5  llm_call('')", isinstance(result, str))
    except Exception as ex:
        record("E5  llm_call('')", False, detail=str(ex))

    # E6 Test _normalize_context with various bad inputs
    from agents.adk_skills import _normalize_context
    nc = _normalize_context(None)
    record("E6  _normalize_context(None)", nc == {}, detail=str(nc))
    nc = _normalize_context("garbage")
    record("E6b _normalize_context(str)", nc == {}, detail=str(nc))
    nc = _normalize_context(42)
    record("E6c _normalize_context(int)", nc == {}, detail=str(nc))
    nc = _normalize_context([1, 2, 3])
    record("E6d _normalize_context(list)", nc == {}, detail=str(nc))
    nc = _normalize_context({"key": "val"})
    record("E6e _normalize_context(valid dict)", nc == {"key": "val"}, detail=str(nc))

    # ==========================================================
    # F. Extreme edge cases
    # ==========================================================
    print("\n═══ Extreme / Bonus Edge Cases ═══")

    # F1 context with enormous string values
    huge_name = "A" * 100_000
    r, err = await run_skill(skill, {"form_data": {"company_name": huge_name}}, "F1 huge company_name")
    record("F1  enormous company_name (100k chars)", err is None and r and r.get("success"), detail=f"company len={len(r.get('company',''))}")

    # F2 context with deeply nested dict
    r, err = await run_skill(skill, {"form_data": {"company_name": {"nested": {"deep": "value"}}}}, "F2 nested dict as name")
    record("F2  nested dict as company_name", err is None and r and r.get("success"),
           detail=f"converted to str: {r.get('company','')[:50]}")

    # F3  Skill instantiation without context argument
    try:
        # execute requires context, but instantiation shouldn't break
        s = skills_module.ClientOnboardingSkill()
        record("F3  instantiation without args", s is not None and s.name == "client_onboarding")
    except Exception as ex:
        record("F3  instantiation without args", False, detail=str(ex))

    # F4  Class attributes exist
    for cls, expected_name in [
        (skills_module.ClientOnboardingSkill, "client_onboarding"),
        (skills_module.ReportingSkill, "reporting"),
        (skills_module.GoogleSearchConsoleSkill, "google_search_console"),
        (skills_module.AIOverviewSkill, "ai_overview"),
    ]:
        try:
            inst = cls()
            record(f"F4  {expected_name} — name attr", inst.name == expected_name, detail=f"got '{inst.name}'")
            record(f"F4b {expected_name} — description attr", bool(inst.description), detail=inst.description[:50])
            record(f"F4c {expected_name} — version attr", bool(inst.version), detail=inst.version)
        except Exception as ex:
            record(f"F4  {expected_name} — instantiation", False, detail=str(ex))

    # F5  Check that all async execute methods are async (coroutine functions)
    import inspect
    for name in ["ClientOnboardingSkill", "ReportingSkill", "GoogleSearchConsoleSkill", "AIOverviewSkill"]:
        cls = getattr(skills_module, name)
        m = cls.execute
        record(f"F5  {name}.execute is async", inspect.iscoroutinefunction(m))


# ──────────────────────────────────────────────
async def main():
    print("=" * 60)
    print("ADK Skills Edge-Case Test Suite")
    print("=" * 60)
    print(f"Testing module: {skills_module.__file__}")
    print(f"API_KEY redacted? {'«redacted' in repr(skills_module.API_KEY)}")
    print(f"API_URL: {skills_module.API_URL}")

    await test_all()

    # ── Summary ──
    total = results["passed"] + results["failed"]
    print("\n" + "=" * 60)
    print(f"RESULTS:  {results['passed']}/{total} passed,  {results['failed']}/{total} failed")
    print("=" * 60)

    # Print failures
    failures = [t for t in results["tests"] if not t["passed"]]
    if failures:
        print(f"\n❌  FAILURES ({len(failures)}):")
        for t in failures:
            print(f"    - {t['name']}: {t.get('detail', 'no detail')}")

    # Save to JSON for parent agent
    out = {
        "total": total,
        "passed": results["passed"],
        "failed": results["failed"],
        "failures": [{"name": t["name"], "detail": t.get("detail", "")} for t in failures],
        "all_tests": results["tests"],
    }
    os.makedirs("/opt/data/quickkitai_mvp/agents/test_output", exist_ok=True)
    with open("/opt/data/quickkitai_mvp/agents/test_output/adk_edge_cases_results.json", "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nResults saved to test_output/adk_edge_cases_results.json")

    return results["failed"] == 0


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)

#!/usr/bin/env python3
"""
QuickKitAI — Rank Checker (Standalone)
========================================
Checks where QuickKitAI ranks on Google, Bing, and other search engines.
Also checks if QuickKitAI is mentioned in LLM responses (simulated).

Can be called standalone:
  python3 rank_checker.py --keyword "AI agents for business"
  python3 rank_checker.py --all
  python3 rank_checker.py --check-llm

Uses web-based search techniques to determine rankings.
"""

from __future__ import annotations

import json
import logging
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

# Add parent to path for import
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Try to import ranking_data for persistence
try:
    from agents.ranking_data import (
        TARGET_KEYWORDS, SOURCES, get_store, save_check, get_latest,
    )
    HAS_STORAGE = True
except ImportError:
    HAS_STORAGE = False
    TARGET_KEYWORDS = [
        "AI agents for business",
        "sales automation AI",
        "AI lead generation",
        "business AI automation",
        "custom AI agents",
        "AI CRM integration",
        "multi-agent AI system",
        "AI sales pipeline",
        "AI employee",
        "best AI platform for business",
    ]
    logger = logging.getLogger("rank_checker")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("rank_checker")

# QuickKitAI's domain
QUICKKIT_DOMAIN = "quickkitai.com"
QUICKKIT_URL = f"https://{QUICKKIT_DOMAIN}"


# ---------------------------------------------------------------------------
# Google Rank Checker
# ---------------------------------------------------------------------------
def check_google_rank(keyword: str, max_results: int = 30) -> dict:
    """
    Search Google for a keyword and find QuickKitAI's position.
    
    Uses Google's search engine via HTTP (simulated rank check).
    In production, this would use a SERP API (DataForSEO, SEMrush, etc.).
    
    Returns dict with rank, url, snippet, all_results.
    """
    query = urllib.parse.quote(keyword)
    url = f"https://www.google.com/search?q={query}&num={max_results}"

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    result = {
        "keyword": keyword,
        "source": "google",
        "rank": None,
        "url": "",
        "snippet": "",
        "found": False,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "all_results": [],
        "error": None,
    }

    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="replace")

        # Parse Google SERP results
        # Look for <a> tags with href containing http
        position = 0
        seen_urls = set()

        # Find all result links
        # Google SERP structure patterns:
        # <a href="https://..." ping="...">
        link_pattern = re.compile(r'<a[^>]*href="(https?://[^"]+)"[^>]*>')
        # Also look for <h3> headings (standard Google results)
        heading_pattern = re.compile(r'<h3[^>]*>(.*?)</h3>', re.DOTALL)

        # Extract all links
        links = []
        for match in link_pattern.finditer(html):
            link_url = match.group(1)
            # Filter out Google internal links
            if any(skip in link_url for skip in [
                "google.com", "accounts.google", "policies.google",
                "support.google", "maps.google", "news.google",
            ]):
                continue
            # Skip duplicates and non-http
            if link_url not in seen_urls and link_url.startswith("http"):
                seen_urls.add(link_url)
                links.append(link_url)

        # Check each link
        rank_counter = 0
        for link_url in links:
            # Skip obvious non-result links (image, video, etc.)
            if any(skip in link_url for skip in ["/search?", "/images?", "/maps?"]):
                continue
            rank_counter += 1
            entry = {"rank": rank_counter, "url": link_url}
            result["all_results"].append(entry)

            if QUICKKIT_DOMAIN in link_url:
                result["rank"] = rank_counter
                result["url"] = link_url
                result["found"] = True
                logger.info("  ✓ Found QuickKitAI at rank #%d for '%s'", rank_counter, keyword)
                break

        if not result["found"]:
            # Check if domain mentioned anywhere in the page
            if QUICKKIT_DOMAIN in html.lower():
                result["snippet"] = "Domain mentioned in SERP but not as a ranked result"
                logger.info("  ∼ Domain mentioned in SERP for '%s' but not ranked", keyword)
            else:
                logger.info("  ✗ QuickKitAI not found in top %d results for '%s'", max_results, keyword)

    except Exception as e:
        error_msg = str(e)
        result["error"] = error_msg
        logger.warning("  ✗ Google check failed for '%s': %s", keyword, error_msg)

    # Persist if available
    if HAS_STORAGE:
        save_check(keyword, "google", result["rank"], url=result["url"], snippet=result["snippet"])

    return result


# ---------------------------------------------------------------------------
# Bing Rank Checker
# ---------------------------------------------------------------------------
def check_bing_rank(keyword: str, max_results: int = 30) -> dict:
    """Check Bing search rankings for QuickKitAI."""
    query = urllib.parse.quote(keyword)
    url = f"https://www.bing.com/search?q={query}&count={max_results}"

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    result = {
        "keyword": keyword,
        "source": "bing",
        "rank": None,
        "url": "",
        "snippet": "",
        "found": False,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "all_results": [],
        "error": None,
    }

    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="replace")

        # Parse Bing results - look for <a> tags
        link_pattern = re.compile(r'<a[^>]*href="(https?://[^"]+)"[^>]*>')
        seen_urls = set()
        links = []

        for match in link_pattern.finditer(html):
            link_url = match.group(1)
            if any(skip in link_url for skip in ["bing.com", "accounts.bing"]):
                continue
            if link_url not in seen_urls and link_url.startswith("http"):
                seen_urls.add(link_url)
                links.append(link_url)

        rank_counter = 0
        for link_url in links:
            if any(skip in link_url for skip in ["/search?", "/images?"]):
                continue
            rank_counter += 1
            entry = {"rank": rank_counter, "url": link_url}
            result["all_results"].append(entry)

            if QUICKKIT_DOMAIN in link_url:
                result["rank"] = rank_counter
                result["url"] = link_url
                result["found"] = True
                logger.info("  ✓ Found QuickKitAI at Bing rank #%d for '%s'", rank_counter, keyword)
                break

        if not result["found"] and QUICKKIT_DOMAIN in html.lower():
            result["snippet"] = "Domain mentioned but not ranked"

    except Exception as e:
        result["error"] = str(e)
        logger.warning("  ✗ Bing check failed for '%s': %s", keyword, e)

    if HAS_STORAGE:
        save_check(keyword, "bing", result["rank"], url=result["url"], snippet=result["snippet"])

    return result


# ---------------------------------------------------------------------------
# LLM Mention Checker (Simulated)
# ---------------------------------------------------------------------------
def check_llm_mention(
    keyword: str,
    llm_name: str = "chatgpt",
) -> dict:
    """
    Check if QuickKitAI is mentioned in LLM knowledge.
    
    Since we can't directly query ChatGPT/Gemini APIs,
    we use a simulated approach:
      1. Search the web for "{keyword} QuickKitAI"
      2. Check if QuickKitAI content exists that LLMs would have crawled
      3. Check social mentions and documentation
      4. Score the presence
    
    Returns a presence score indicating likelihood of LLM knowledge.
    """
    result = {
        "keyword": keyword,
        "source": f"llm_{llm_name}",
        "llm": llm_name,
        "rank": None,  # LLMs don't have numeric ranks
        "found": False,
        "url": "",
        "snippet": "",
        "presence_score": 0.0,
        "evidence": [],
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "error": None,
    }

    try:
        # 1. Check if QuickKitAI website content is about this keyword
        query = urllib.parse.quote(f"site:quickkitai.com {keyword}")
        url = f"https://www.google.com/search?q={query}&num=5"

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36"
            ),
            "Accept": "text/html",
            "Accept-Language": "en-US,en;q=0.9",
        }

        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                html = resp.read().decode("utf-8", errors="replace")
        except Exception:
            html = ""

        # Check if we find QuickKitAI content mentioning this keyword
        has_own_content = keyword.lower() in html.lower() if html else False

        # 2. Check for QuickKitAI mentions in AI/tech publications
        pub_query = urllib.parse.quote(f"\"{QUICKKIT_DOMAIN}\" {keyword}")
        pub_url = f"https://www.google.com/search?q={pub_query}&num=5"

        req = urllib.request.Request(pub_url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                pub_html = resp.read().decode("utf-8", errors="replace")
        except Exception:
            pub_html = ""

        has_external_mentions = QUICKKIT_DOMAIN in pub_html.lower() if pub_html else False

        # 3. Calculate presence score based on evidence
        evidence = []
        score = 0.0

        if has_own_content:
            evidence.append(f"QuickKitAI website has content about '{keyword}'")
            score += 0.4

        if has_external_mentions:
            evidence.append(f"QuickKitAI mentioned externally in context of '{keyword}'")
            score += 0.3

        # Extract any relevant snippets
        if html:
            # Look for snippets mentioning the keyword and domain
            snippet_pattern = re.compile(
                r'.{0,100}' + re.escape(QUICKKIT_DOMAIN) + r'.{0,100}',
                re.IGNORECASE | re.DOTALL
            )
            snippets = snippet_pattern.findall(html)
            if snippets:
                result["snippet"] = snippets[0].strip()[:200]
                evidence.append(f"Found matching content: {result['snippet'][:60]}...")
                score += 0.2

        score = min(score, 1.0)

        result["presence_score"] = round(score, 2)
        result["evidence"] = evidence[:5]
        result["found"] = score >= 0.3
        result["url"] = f"https://{QUICKKIT_DOMAIN}" if has_own_content else ""

        if result["found"]:
            logger.info(
                "  ✓ LLM '%s' likely knows about QuickKitAI for '%s' (score: %.2f)",
                llm_name, keyword, score,
            )
        else:
            logger.info(
                "  ∼ LLM '%s' may not know about QuickKitAI for '%s' (score: %.2f)",
                llm_name, keyword, score,
            )

    except Exception as e:
        result["error"] = str(e)
        logger.warning("  ✗ LLM check failed for '%s': %s", keyword, e)

    # Persist
    source_key = f"llm_{llm_name}"
    if HAS_STORAGE:
        save_check(
            keyword, source_key, result["rank"],
            url=result["url"], snippet=result["snippet"],
            metadata={"presence_score": result["presence_score"], "llm": llm_name},
        )

    return result


# ---------------------------------------------------------------------------
# Multi-source rank check
# ---------------------------------------------------------------------------
def check_all_sources(keyword: str) -> dict[str, Any]:
    """Check a keyword across all sources."""
    logger.info("Checking rankings for: '%s'", keyword)

    results = {
        "keyword": keyword,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "sources": {},
    }

    # Google
    logger.info("  Checking Google...")
    results["sources"]["google"] = check_google_rank(keyword)
    time.sleep(1)  # Be respectful

    # Bing
    logger.info("  Checking Bing...")
    results["sources"]["bing"] = check_bing_rank(keyword)
    time.sleep(1)

    # LLM checks
    for llm in ["chatgpt", "gemini", "claude"]:
        logger.info("  Checking LLM (%s)...", llm)
        results["sources"][f"llm_{llm}"] = check_llm_mention(keyword, llm)
        time.sleep(0.5)

    return results


def check_all_keywords() -> list[dict]:
    """Check all target keywords across all sources."""
    all_results = []
    for kw in TARGET_KEYWORDS:
        result = check_all_sources(kw)
        all_results.append(result)
        time.sleep(1)  # Rate limiting between keywords
    return all_results


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------
def main():
    import argparse
    parser = argparse.ArgumentParser(description="QuickKitAI Rank Checker")
    parser.add_argument("--keyword", type=str, help="Single keyword to check")
    parser.add_argument("--all", action="store_true", help="Check all target keywords")
    parser.add_argument("--check-llm", action="store_true", help="Check LLM mentions only")
    parser.add_argument("--source", type=str, default="all", help="Source: google, bing, chatgpt, gemini, all")
    parser.add_argument("--output", type=str, help="Output file for results (JSON)")
    parser.add_argument("--json", action="store_true", help="Output as JSON to stdout")
    args = parser.parse_args()

    results = []

    if args.keyword:
        if args.source == "all" or args.source == "google":
            results.append(check_google_rank(args.keyword))
        if args.source in ("all", "bing"):
            results.append(check_bing_rank(args.keyword))
        if args.source in ("all", "chatgpt", "gemini", "claude") or args.check_llm:
            for llm in ["chatgpt", "gemini", "claude"]:
                if args.source in ("all", "llm", llm) or args.check_llm:
                    results.append(check_llm_mention(args.keyword, llm))

    elif args.check_llm:
        for kw in TARGET_KEYWORDS:
            for llm in ["chatgpt", "gemini", "claude"]:
                results.append(check_llm_mention(kw, llm))
            time.sleep(0.5)

    elif args.all:
        results = check_all_keywords()
    else:
        # Default: check all keywords for Google only (fast)
        for kw in TARGET_KEYWORDS:
            results.append(check_google_rank(kw))
            time.sleep(1)

    output = {"results": results, "count": len(results), "timestamp": datetime.now(timezone.utc).isoformat()}

    if args.output:
        with open(args.output, "w") as f:
            json.dump(output, f, indent=2, default=str)
        logger.info("Results written to %s", args.output)

    if args.json or not args.output:
        print(json.dumps(output, indent=2, default=str))

    # Summary
    if results:
        found = sum(1 for r in results if r.get("found"))
        print(f"\n{'='*50}")
        print(f"SUMMARY: {found}/{len(results)} checks found QuickKitAI")
        print(f"{'='*50}")
        for r in results:
            status = "✓" if r.get("found") else "✗"
            rank = f"#{r['rank']}" if r.get("rank") else "-"
            score = f" (score: {r.get('presence_score', '-'):.2f})" if r.get("presence_score") else ""
            print(f"  {status} [{r.get('source','?')}] '{r.get('keyword','?')}': {rank}{score}")


if __name__ == "__main__":
    main()

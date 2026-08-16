#!/usr/bin/env python3
"""
QuickKitAI — SEO Content Generator
====================================
Generates SEO-optimized blog posts for QuickKitAI using OpenCode Zen API
(DeepSeek V4 Flash Free model).

For each target keyword, calls the LLM to produce a structured blog post
with frontmatter (title, date, keyword, slug, meta description) and body
content with H2/H3 sections. Saves as markdown files and builds an INDEX.md.

Usage:
    python3 content_generator.py                  # Generate all 10 articles
    python3 content_generator.py --test            # Test with first keyword only
    python3 content_generator.py --deploy-vps      # Deploy generated content to VPS
"""

import json
import logging
import os
import sys
import time
import urllib.error
import urllib.request
import base64
import hmac
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# ── Logging ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("content_generator")

# ── Configuration ────────────────────────────────────────────────────────
ZEN_API_URL = "https://opencode.ai/zen/v1/chat/completions"
ZEN_MODEL = "mimo-v2.5-free"
ZEN_USER_AGENT = "OpenCode/1.0 (Zen Client)"

# We don't need an API key for the free model — it's open access
ZEN_API_KEY = ""  # Free tier — no auth required for deepseek-v4-flash-free

BASE_DIR = Path(__file__).resolve().parent
CONTENT_DIR = BASE_DIR / "content"
CONTENT_DIR.mkdir(parents=True, exist_ok=True)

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

# SEO-optimized prompt template for each keyword
BLOG_PROMPT_TEMPLATE = """Write an SEO-optimized blog post for QuickKitAI (autonomous AI agents for business automation, sales, CRM, lead generation).

Target keyword: "{keyword}"

Write 400-600 words with:
- Title (include keyword, max 60 chars)
- Meta description (150-160 chars, include keyword)
- Body with ## H2 sections, keyword in first paragraph and naturally throughout
- End with a soft CTA for QuickKitAI

Output format:

TITLE: <title>
META: <meta description>
BODY:
<markdown body with ## headings>

Do not explain, reason, or include any extra text outside the format above."""


# ── OpenCode Zen API Call ──────────────────────────────────────────────

def call_llm(prompt: str, max_retries: int = 3) -> str:
    """Call the OpenCode Zen API (DeepSeek V4 Flash Free) and return content."""
    
    payload = {
        "model": ZEN_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You write concise SEO blog posts. Output the requested content directly in the format specified. Do not explain your process, do not reason, do not think aloud — just output the content."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.3,
        "max_tokens": 4096,
        "stream": False,
    }

    headers = {
        "Content-Type": "application/json",
        "User-Agent": ZEN_USER_AGENT,
    }
    if ZEN_API_KEY:
        headers["Authorization"] = f"Bearer {ZEN_API_KEY}"

    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(
                ZEN_API_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            
            logger.info(f"  Calling Zen API (attempt {attempt + 1}/{max_retries})...")
            resp = urllib.request.urlopen(req, timeout=180)
            response_data = json.loads(resp.read().decode("utf-8"))

            finish_reason = response_data.get("choices", [{}])[0].get("finish_reason", "")
            
            # Extract the message content
            choice = response_data.get("choices", [{}])[0]
            message = choice.get("message", {})
            
            content = message.get("content", "")
            reasoning_content = message.get("reasoning_content", "")
            
            # Log token usage if provided
            usage = response_data.get("usage", {})
            if usage:
                reasoning_tokens = 0
                if "completion_tokens_details" in usage:
                    reasoning_tokens = usage["completion_tokens_details"].get("reasoning_tokens", 0)
                logger.info(f"  Tokens: {usage.get('total_tokens', '?')} total "
                            f"({usage.get('prompt_tokens', '?')} prompt + "
                            f"{usage.get('completion_tokens', '?')} completion, "
                            f"{reasoning_tokens} reasoning)")
                
            if content and content.strip():
                return content.strip()
            
            # Content is empty — model spent all tokens on reasoning
            if reasoning_content and finish_reason == "length":
                logger.warning(f"  Hit token limit — all {usage.get('completion_tokens', '?')} tokens used for reasoning")
                
            logger.warning(f"  Empty content on attempt {attempt + 1}")
            if attempt < max_retries - 1:
                wait = 2 ** attempt
                logger.info(f"  Retrying in {wait}s...")
                time.sleep(wait)

        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")[:500]
            logger.error(f"  HTTP {e.code}: {error_body}")
            if attempt < max_retries - 1:
                wait = 2 ** attempt
                logger.info(f"  Retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise
        except (urllib.error.URLError, json.JSONDecodeError, KeyError) as e:
            logger.error(f"  API error: {e}")
            if attempt < max_retries - 1:
                wait = 2 ** attempt
                logger.info(f"  Retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise

    return ""


def parse_blog_output(text: str) -> Optional[dict]:
    """Parse the plain text format: TITLE:/META:/BODY: sections."""
    text = text.strip()
    
    title = ""
    meta = ""
    body = ""
    
    # Try TITLE: / META: / BODY: format
    title_match = re.search(r'(?:^|\n)\s*TITLE\s*:\s*(.+?)(?:\n|$)', text, re.IGNORECASE | re.DOTALL)
    if title_match:
        title = title_match.group(1).strip()
    
    meta_match = re.search(r'(?:^|\n)\s*META\s*:\s*(.+?)(?:\n|$)', text, re.IGNORECASE | re.DOTALL)
    if meta_match:
        meta = meta_match.group(1).strip()
    
    body_match = re.search(r'(?:^|\n)\s*BODY\s*:\s*\n*(.+?)$', text, re.IGNORECASE | re.DOTALL)
    if body_match:
        body = body_match.group(1).strip()
    
    # If no TITLE/META/BODY found, try treating whole thing as body and extract first H1 as title
    if not title:
        h1_match = re.search(r'^#\s+(.+?)$', text, re.MULTILINE)
        if h1_match:
            title = h1_match.group(1).strip()
    
    if not body and title:
        # Use everything after the first heading as body
        body_match = re.search(r'^#\s+.+?\n(.+)$', text, re.DOTALL | re.MULTILINE)
        if body_match:
            body = body_match.group(1).strip()
        else:
            body = text
    
    if title and body:
        return {
            "title": title[:60],
            "meta_description": meta[:160] if meta else f"Learn how {title.lower()} can transform your business with QuickKitAI's autonomous AI agents.",
            "slug": slugify(title),
            "keywords": [],
            "body": body,
        }
    
    return None


def build_frontmatter(title: str, keyword: str, slug: str, meta_description: str, keywords: list) -> str:
    """Build YAML frontmatter for the markdown file."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    kw_list = "\n".join(f"  - {k}" for k in keywords)
    
    return f"""---
title: "{title}"
date: {today}
keyword: "{keyword}"
slug: "{slug}"
meta_description: "{meta_description}"
keywords:
{kw_list}
---"""


def slugify(text: str) -> str:
    """Convert text to URL-friendly slug."""
    slug = text.lower().strip()
    slug = re.sub(r'[^\w\s-]', '', slug)
    slug = re.sub(r'[-\s]+', '-', slug)
    return slug.strip('-')


def generate_article(keyword: str) -> Optional[dict]:
    """Generate one SEO-optimized blog post for the given keyword."""
    logger.info(f"\n{'='*60}")
    logger.info(f"  Generating article for: {keyword}")
    logger.info(f"{'='*60}")
    
    prompt = BLOG_PROMPT_TEMPLATE.format(keyword=keyword)
    
    try:
        raw = call_llm(prompt)
        if not raw:
            logger.error(f"  Empty response from LLM for '{keyword}'")
            return None
        
        # Log first 200 chars of response for debugging
        logger.info(f"  Response preview: {raw[:200]}...")
        
        # Parse the plain-text output
        article = parse_blog_output(raw)
        if not article:
            logger.error(f"  Could not parse article from LLM response for '{keyword}'")
            logger.debug(f"  Raw response:\n{raw[:1000]}")
            return None
        
        # Fill in missing fields
        if not article.get("keywords"):
            article["keywords"] = [keyword]
        
        # Ensure keyword is in keywords list
        if keyword not in article["keywords"]:
            article["keywords"].insert(0, keyword)
        
        # Build markdown content with frontmatter
        frontmatter = build_frontmatter(
            title=article["title"],
            keyword=keyword,
            slug=article["slug"],
            meta_description=article["meta_description"],
            keywords=article["keywords"],
        )
        
        markdown_content = f"{frontmatter}\n\n{article['body']}\n"
        
        # Save to file
        slug = article["slug"]
        filename = f"blog-post-{slug}.md"
        filepath = CONTENT_DIR / filename
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(markdown_content)
        
        # Calculate word count
        body_words = len(article["body"].split())
        
        result = {
            "keyword": keyword,
            "title": article["title"],
            "slug": slug,
            "filename": filename,
            "filepath": str(filepath),
            "word_count": body_words,
            "meta_description": article["meta_description"],
            "success": True,
        }
        
        logger.info(f"  Saved: {filename}")
        logger.info(f"     Title: {article['title']}")
        logger.info(f"     Words: {body_words}")
        logger.info(f"     Slug: {slug}")
        
        return result
    
    except Exception as e:
        logger.error(f"  Error generating article for '{keyword}': {e}")
        import traceback
        logger.error(traceback.format_exc())
        return None


def build_index(articles: list) -> str:
    """Build INDEX.md with links to all generated articles."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    
    lines = [
        "---",
        f"title: \"QuickKitAI Blog Content Index\"",
        f"generated: {today}",
        "description: \"SEO-optimized blog posts generated for QuickKitAI rank tracking\"",
        f"article_count: {len(articles)}",
        "---",
        "",
        "# QuickKitAI Blog Content Index",
        "",
        f"Generated on: **{today}**",
        "",
        "## Article Summary",
        "",
        "| # | Keyword | Title | Slug | Words | Status |",
        "|---|---------|-------|------|-------|--------|",
    ]
    
    for i, a in enumerate(articles, 1):
        status = "PASS" if a.get("success") else "FAIL"
        kw = a.get("keyword", "?")
        title = a.get("title", "?")
        slug = a.get("slug", "?")
        words = a.get("word_count", 0)
        lines.append(f"| {i} | {kw} | {title} | {slug} | {words} | {status} |")
    
    lines.extend([
        "",
        "## Articles",
        "",
    ])
    
    for a in articles:
        if a.get("success"):
            filename = a.get("filename", "")
            title = a.get("title", "")
            kw = a.get("keyword", "")
            desc = a.get("meta_description", "")
            words = a.get("word_count", 0)
            lines.append(f"### [{title}]({filename})")
            lines.append(f"")
            lines.append(f"- **Keyword:** {kw}")
            lines.append(f"- **Word count:** {words}")
            lines.append(f"- **Meta:** {desc}")
            lines.append(f"")
    
    return "\n".join(lines)


def generate_all(test_mode: bool = False) -> list:
    """Generate articles for all (or first) keywords."""
    keywords = [TARGET_KEYWORDS[0]] if test_mode else TARGET_KEYWORDS
    mode = "TEST MODE (1 article)" if test_mode else "FULL (10 articles)"
    logger.info(f"\n{'#'*60}")
    logger.info(f"# Starting Content Generation — {mode}")
    logger.info(f"{'#'*60}")
    
    articles = []
    
    for idx, keyword in enumerate(keywords, 1):
        result = generate_article(keyword)
        if result:
            articles.append(result)
        else:
            articles.append({
                "keyword": keyword,
                "title": "ERROR",
                "slug": "error",
                "filename": "",
                "word_count": 0,
                "success": False,
                "meta_description": "",
            })
        
        # Brief pause between requests to avoid rate limiting
        if idx < len(keywords):
            logger.info(f"  Waiting 2 seconds before next article...")
            time.sleep(2)
    
    return articles


def deploy_to_vps():
    """Deploy generated content to VPS via webhook."""
    VPS_URL = "http://200.97.174.111:9001"
    SECRET = "269fa8a81890ce71333a8a1a8dde0c9989214549f87e722e35a4e81c4aee5a19"
    
    logger.info("\n" + "="*60)
    logger.info("  Deploying content to VPS...")
    logger.info("="*60)
    
    # Read all markdown files in content directory
    files = list(CONTENT_DIR.glob("*.md"))
    
    for fpath in files:
        remote_path = f"/opt/data/quickkitai_mvp/content/{fpath.name}"
        logger.info(f"  Deploying: {fpath.name} -> {remote_path}")
        
        with open(fpath, "rb") as f:
            content = f.read()
        encoded = base64.b64encode(content).decode()
        
        # Write via base64 decode using webhook exec
        cmd = f"mkdir -p /opt/data/quickkitai_mvp/content && echo '{encoded}' | base64 -d > {remote_path} && chmod 644 {remote_path}"
        
        payload = {"action": "exec", "command": cmd, "timeout": 30}
        body = json.dumps(payload).encode()
        sig = "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
        
        req = urllib.request.Request(
            f"{VPS_URL}/deploy",
            data=body,
            headers={
                "Content-Type": "application/json",
                "X-Signature": sig
            },
            method="POST"
        )
        
        try:
            resp = urllib.request.urlopen(req, timeout=40)
            result = json.loads(resp.read().decode())
            if result.get("success"):
                logger.info(f"    Deployed OK")
            else:
                logger.error(f"    Deploy failed: {result.get('error', '?')}")
        except Exception as e:
            logger.error(f"    Deploy error: {e}")
    
    logger.info("  Deployment complete!")


def main():
    test_mode = "--test" in sys.argv
    deploy_mode = "--deploy-vps" in sys.argv
    
    # Step 1: Generate articles
    articles = generate_all(test_mode=test_mode)
    
    if not articles:
        logger.error("No articles generated!")
        sys.exit(1)
    
    # Step 2: Build and save index
    index_content = build_index(articles)
    index_path = CONTENT_DIR / "INDEX.md"
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(index_content)
    logger.info(f"\n  INDEX.md saved to: {index_path}")
    
    # Step 3: Summary
    success_count = sum(1 for a in articles if a.get("success"))
    fail_count = sum(1 for a in articles if not a.get("success"))
    
    logger.info(f"\n{'='*60}")
    logger.info(f"  GENERATION COMPLETE")
    logger.info(f"   Total: {len(articles)} articles")
    logger.info(f"   PASS: {success_count}")
    logger.info(f"   FAIL: {fail_count}")
    logger.info(f"   Location: {CONTENT_DIR}")
    logger.info(f"{'='*60}")
    
    # Show sample output
    if success_count > 0:
        first = next(a for a in articles if a.get("success"))
        logger.info(f"\n  Sample Output — Article 1:")
        logger.info(f"   Title: {first['title']}")
        logger.info(f"   Keyword: {first['keyword']}")
        logger.info(f"   Slug: {first['slug']}")
        logger.info(f"   Words: {first['word_count']}")
        logger.info(f"   File: {first['filename']}")
        logger.info(f"   Meta: {first['meta_description']}")
    
    print(f"\n{'='*60}")
    print(f"PASS: {success_count}/{len(articles)} articles created successfully!")
    print(f"FAIL: {fail_count}/{len(articles)} failed")
    print(f"Content directory: {CONTENT_DIR}/")
    if success_count > 0:
        print(f"\nFirst article preview:")
        first = next(a for a in articles if a.get("success"))
        print(f"  Title: {first['title']}")
        print(f"  File: {first['filename']}")
        print(f"  Words: {first['word_count']}")
    print(f"{'='*60}")
    
    # Step 4: Deploy to VPS
    if deploy_mode:
        deploy_to_vps()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Debug script 4 - find where the actual post starts in reasoning_content."""
import urllib.request, json

API_KEY = "sk-MLPOiMIdGnxlMHhBL8GVPKCUB3NBEMT8Bx2j2gr5VbROqaaaKvTdHxqW8d0ClbP7"
API_URL = "https://opencode.ai/zen/v1/chat/completions"

prompt = """Write a complete blog post about "How AI Agents Work With LLMs: The Tech Behind Intelligent Automation" for QuickKitAI.com.

The post should be in markdown, 600-800 words, with H2 and H3 subheadings. Include practical examples.

Start with this exact frontmatter:

---
title: "How AI Agents Work With LLMs: The Tech Behind Intelligent Automation"
keyword: "how ai agents work with llms"
date: 2026-07-22
cluster: "ai-agents-fundamentals"
slug: "how-ai-agents-work-with-llms"
meta: "Learn how AI agents leverage LLMs for reasoning, planning, and execution to automate business workflows."
word_count: ~700
---

# How AI Agents Work With LLMs: The Tech Behind Intelligent Automation

Write the complete post now."""

data = {
    'model': 'deepseek-v4-flash-free',
    'messages': [
        {"role": "system", "content": "You are an expert SEO content writer for QuickKitAI.com."},
        {"role": "user", "content": prompt}
    ],
    'max_tokens': 2800,
    'temperature': 0.7
}

req = urllib.request.Request(
    API_URL,
    data=json.dumps(data).encode(),
    headers={
        'Authorization': f'Bearer {API_KEY}',
        'Content-Type': 'application/json',
        'User-Agent': 'OpenCode/1.0 (Zen Client)'
    }
)
resp = urllib.request.urlopen(req, timeout=180)
result = json.loads(resp.read())

msg = result['choices'][0]['message']
content = msg.get('content', '')
reasoning = msg.get('reasoning_content', '')

# If content is empty but reasoning has content, find the actual post in reasoning
if not content.strip() and reasoning.strip():
    # The reasoning content has "Thinking." prefix followed by analysis
    # Then the actual blog post is embedded in it
    # Let's find where the markdown frontmatter starts
    
    # Search for patterns that indicate the start of the actual post
    import re
    # Find the first YAML frontmatter starting with ---
    fm_match = re.search(r'^---\s*$', reasoning, re.MULTILINE)
    if fm_match:
        start = fm_match.start()
        actual_post = reasoning[start:]
        print(f"Found frontmatter at position {start}")
        print(f"Post starts with: {actual_post[:100]}")
        print(f"Post length: {len(actual_post)}")
        print(f"Post ends with: {actual_post[-200:]}")
        
        # Also check for word count
        parts = actual_post.split('---', 2)
        if len(parts) >= 3:
            body = parts[2]
            print(f"Body word count: {len(body.split())}")
    else:
        print("No frontmatter found in reasoning")
        # Maybe the post starts with # heading
        h1_match = re.search(r'^#\s', reasoning, re.MULTILINE)
        if h1_match:
            start = h1_match.start()
            actual_post = reasoning[start:]
            print(f"Found H1 at position {start}")
            print(f"Post starts with: {actual_post[:100]}")
            print(f"Post length: {len(actual_post)}")
        else:
            print("No H1 found either")
            print(reasoning[:3000])

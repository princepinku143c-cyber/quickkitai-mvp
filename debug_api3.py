#!/usr/bin/env python3
"""Debug script 3 - extract from reasoning_content."""
import urllib.request, json

API_KEY = "sk-MLPOiMIdGnxlMHhBL8GVPKCUB3NBEMT8Bx2j2gr5VbROqaaaKvTdHxqW8d0ClbP7"
API_URL = "https://opencode.ai/zen/v1/chat/completions"

prompt = """Write a complete SEO-optimized blog post for QuickKitAI.com about "How AI Agents Work With LLMs: The Tech Behind Intelligent Automation".

Return ONLY the post content starting with the frontmatter. Here is the exact format:

---
title: "How AI Agents Work With LLMs: The Tech Behind Intelligent Automation"
keyword: "how ai agents work with llms"
date: 2026-07-22
cluster: "ai-agents-fundamentals"
slug: "how-ai-agents-work-with-llms"
meta: "Learn how AI agents leverage LLMs for reasoning, planning, and execution."
word_count: ~700
---

# How AI Agents Work With LLMs: The Tech Behind Intelligent Automation

[Write the full blog post here, minimum 600 words]"""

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

print(f"Content: {len(content)} chars")
print(f"Reasoning: {len(reasoning)} chars")
print()
print("=== REASONING CONTENT (first 2000 chars) ===")
print(reasoning[:2000])
print()
print("=== REASONING CONTENT (last 500 chars) ===")
print(reasoning[-500:])

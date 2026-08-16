#!/usr/bin/env python3
"""Debug script 2 - test with frontmatter prompt."""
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
meta: "Learn how AI agents leverage LLMs for reasoning, planning, and execution to automate business workflows."
word_count: ~700
---

# How AI Agents Work With LLMs: The Tech Behind Intelligent Automation

[Write the full blog post here, minimum 600 words]

Requirements:
- Write 600-800 words of professional content
- Use H2 and H3 subheadings
- Include specific, actionable advice
- Professional business tone
- Reference QuickKitAI.com naturally
- Strong conclusion"""

data = {
    'model': 'deepseek-v4-flash-free',
    'messages': [
        {"role": "system", "content": "You are an expert SEO content writer for QuickKitAI.com, a platform for AI agents for business. Write professionally, using proper Markdown formatting with H2 and H3 sections."},
        {"role": "user", "content": prompt}
    ],
    'max_tokens': 2800,
    'temperature': 0.7,
    'stream': False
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

print(f"content length: {len(content)}")
print(f"content[:100]: {repr(content[:100])}")
print(f"content[-100:]: {repr(content[-100:])}")
print()
print(f"reasoning_content length: {len(reasoning)}")

# Check if content starts with reasoning
if reasoning:
    if content.startswith(reasoning):
        print("CONTENT STARTS WITH REASONING - stripping...")
        content = content[len(reasoning):].strip()
        print(f"After strip, content[:100]: {repr(content[:100])}")

if content.strip():
    print(f"\nBody word count: {len(content.split())}")
else:
    print("\nCONTENT IS EMPTY!")
    print(f"Full msg keys: {list(msg.keys())}")

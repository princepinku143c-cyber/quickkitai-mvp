#!/usr/bin/env python3
"""Debug script to check API response format."""
import urllib.request, json

API_KEY = "sk-MLPOiMIdGnxlMHhBL8GVPKCUB3NBEMT8Bx2j2gr5VbROqaaaKvTdHxqW8d0ClbP7"
API_URL = "https://opencode.ai/zen/v1/chat/completions"

prompt = """Write a complete blog post about how AI agents work with LLMs for business automation.

Requirements:
- 600-800 words of professional content
- H2 and H3 subheadings
- Practical examples

Just write the post, starting with a title like: # How AI Agents Work With LLMs
No frontmatter needed. Start directly with the H1 heading."""

data = {
    'model': 'deepseek-v4-flash-free',
    'messages': [
        {"role": "system", "content": "You are an expert content writer for QuickKitAI.com."},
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

print("FULL RESPONSE KEYS:", list(result.keys()))
print()
msg = result['choices'][0]['message']
print("MESSAGE KEYS:", list(msg.keys()))
print()

content = msg.get('content', '')
reasoning = msg.get('reasoning_content', '')

print(f"content length: {len(content)}")
print(f"content[:200]: {repr(content[:200])}")
print()
print(f"reasoning_content length: {len(reasoning)}")
print(f"reasoning_content[:200]: {repr(reasoning[:200])}")
print()

# If both empty, check if there's something else
if not content.strip() and not reasoning.strip():
    print("BOTH ARE EMPTY! Checking full message:")
    print(json.dumps(msg, indent=2)[:1000])

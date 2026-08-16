#!/usr/bin/env python3
"""Test which models produce content without spending all tokens on reasoning."""
import urllib.request, json, time

PROMPT = """Write an SEO-optimized blog post for QuickKitAI.

Target keyword: "AI agents for business"

Write 400-600 words with:
- Title (include keyword, max 60 chars)
- Meta description (150-160 chars)
- Body with ## H2 sections
- End with CTA for QuickKitAI

Output format:
TITLE: <title>
META: <meta>
BODY:
<markdown body>"""

models_to_test = [
    "deepseek-v4-flash-free",
    "gpt-5.4-mini",
    "gpt-5.4-nano",
    "mimo-v2.5-free",
    "north-mini-code-free",
    "gemini-3-flash",
    "claude-haiku-4-5",
]

for model in models_to_test:
    print(f"\n{'='*60}")
    print(f"Testing model: {model}")
    print(f"{'='*60}")
    
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You output the requested content directly. No reasoning, no explanation, no extra text."},
            {"role": "user", "content": PROMPT}
        ],
        "temperature": 0.3,
        "max_tokens": 4096,
    }
    
    try:
        req = urllib.request.Request(
            'https://opencode.ai/zen/v1/chat/completions',
            data=json.dumps(payload).encode(),
            headers={'Content-Type': 'application/json', 'User-Agent': 'OpenCode/1.0 (Zen Client)'},
            method='POST'
        )
        resp = urllib.request.urlopen(req, timeout=120)
        data = json.loads(resp.read().decode())
        
        content = data['choices'][0]['message'].get('content','')
        rc = data['choices'][0]['message'].get('reasoning_content','')
        fin = data['choices'][0].get('finish_reason','')
        usage = data.get('usage',{})
        
        words = len(content.split())
        print(f"  content: {words} words ({len(content)} chars)")
        print(f"  reasoning_content: {len(rc)} chars")
        print(f"  finish_reason: {fin}")
        print(f"  tokens: {usage}")
        print(f"  preview: {content[:200]}...")
    except Exception as e:
        print(f"  ERROR: {e}")
    
    time.sleep(1)

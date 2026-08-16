import urllib.request, json, sys, os

api_key = os.environ.get("ZEN_API_KEY", "sk-MLPOiMIdGnxlMHhBL8GVPKCUB3NBEMT8Bx2j2gr5VbROqaaaKvTdHxqW8d0ClbP7")

data = {
    'model': 'deepseek-v4-flash-free',
    'messages': [{'role': 'user', 'content': 'Say hello in one word'}],
    'max_tokens': 50
}
req = urllib.request.Request(
    'https://opencode.ai/zen/v1/chat/completions',
    data=json.dumps(data).encode(),
    headers={
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
        'User-Agent': 'OpenCode/1.0 (Zen Client)'
    }
)
try:
    resp = urllib.request.urlopen(req, timeout=30)
    result = json.loads(resp.read())
    print("Status:", resp.status)
    print("Response:", json.dumps(result, indent=2)[:500])
except Exception as e:
    print(f"Error: {e}")
    if hasattr(e, 'read'):
        print(e.read().decode())

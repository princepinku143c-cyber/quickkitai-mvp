import json, urllib.request, urllib.parse

BASE = "https://crm.quickkitai.com"
def gql(query, variables=None, token=None):
    url = BASE + "/graphql"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = {"query": query, "variables": variables or {}}
    req = urllib.request.Request(url, data=json.dumps(data).encode(), headers=headers, method="POST")
    try:
        return json.load(urllib.request.urlopen(req, timeout=20))
    except urllib.error.HTTPError as e:
        return {"_error": e.read().decode()[:300], "_code": e.code}

# Try login via common mutation names
cred = json.load(open("/opt/data/quickkitai_mvp/vault/credentials.json"))["crm"]
EMAIL = cred["email"]; PASS = cred["password"]

mutations = [
    "mutation($e:String!,$p:String!){login(email:$e,password:$p){accessToken refreshToken}}",
    "mutation($e:String!,$p:String!){userLogin(email:$e,password:$p){accessToken}}",
    "mutation($i:UserLoginInput!){userLogin(input:$i){accessToken}}",
]
TOK = None
for q in mutations:
    r = gql(q, {"e": EMAIL, "p": PASS})
    if "errors" not in r:
        d = r.get("data", {})
        for k, v in d.items():
            if isinstance(v, dict) and "accessToken" in v:
                TOK = v["accessToken"]
                break
    if TOK:
        print("LOGIN_OK via", q[:30])
        break
    else:
        print("TRY_FAIL:", str(r.get("errors", ""))[:80])

if not TOK:
    print("ALL_LOGIN_FAIL — need admin UI session")
    raise SystemExit(1)

# Create API key
mk = "mutation($n:String!){createApiKey(input:{name:$n}){id secret}}"
r2 = gql(mk, {"n": "quickkitai-bot"}, token=TOK)
if "errors" not in r2:
    secret = r2["data"]["createApiKey"]["secret"]
    print("API_KEY:", secret)
    d = json.load(open("/opt/data/quickkitai_mvp/vault/credentials.json"))
    d.setdefault("crm", {})["api_key"] = secret
    json.dump(d, open("/opt/data/quickkitai_mvp/vault/credentials.json", "w"), indent=2)
    print("VAULT_SAVED")
else:
    print("KEY_FAIL:", str(r2.get("errors", ""))[:120])

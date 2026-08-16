# QuickKitAI Professional Testing - Local VPS Setup Guide

## Tools Installed (VPS /opt/data/profiles/swarm/home/)
1. **Google Chrome** → `~/chrome/opt/google/chrome/chrome`
2. **Java 21** → `~/java21/bin/java`
3. **OWASP ZAP** → `~/zap/zap.sh`
4. **Playwright** → global npm + `@playwright/test` local
5. **k6** → `~/.local/bin/k6`
6. **Lighthouse** → `~/.npm-global/bin/lighthouse`
7. **pip-audit** → venv bin

## How to Run (copy-paste commands)

### 1. Playwright E2E (11 tests)
```bash
cd /opt/data/quickkitai_mvp
export CHROME_PATH=~/chrome/opt/google/chrome/chrome
export PATH=~/.npm-global/bin:$PATH
npx playwright test
```

### 2. Lighthouse (Perf/Acc/BP/SEO)
```bash
export CHROME_PATH=~/chrome/opt/google/chrome/chrome
export PATH=~/.npm-global/bin:$PATH
lighthouse https://dashboard.quickkitai.com \
  --only-categories=performance,accessibility,best-practices,seo \
  --output=json --output-path=lh.json \
  --chrome-flags="--headless --no-sandbox --disable-gpu --disable-dev-shm-usage"
```

### 3. k6 Load Test
```bash
~/.local/bin/k6 run load-test-quick.js --out json=k6.json
```

### 4. OWASP ZAP Security Scan
```bash
export JAVA_HOME=~/java21
export PATH=$JAVA_HOME/bin:$PATH
~/zap/zap.sh -cmd -port 8099 \
  -quickurl https://dashboard.quickkitai.com \
  -quickprogress -quickout zap_report.html
```

### 5. pip-audit (CVE scan)
```bash
/opt/data/quickkitai_mvp/.venv/bin/pip-audit
```

## Results (2026-08-01)
- Playwright: **11/11 PASS**
- Lighthouse: Perf 93, Acc 89, BP 92, SEO 91
- k6: latency 527ms @ 50 VU (was 8.7s)
- ZAP: 1 High, 13 Medium, 7 Low, 13 Info
- pip-audit: 2 CVE (chromadb, httpie - upstream pending)

## Known Issues to Fix Next
1. ZAP High alert (check zap_report.html)
2. 33% k6 requests 429 (rate limit - Cloudflare/agent-mgr)
3. pip-audit CVE wait for upstream fix

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const errorRate = new Rate('errors');

export const options = {
  stages: [
    { duration: '10s', target: 5 },
    { duration: '20s', target: 10 },
    { duration: '10s', target: 0 },
  ],
  thresholds: {
    http_req_duration: ['p(95)<5000'],
    http_req_failed: ['rate<0.10'],
  },
  setupTimeout: '60s',
  // Respect Cloudflare free tier concurrency (~10-15/IP)
  maxRedirects: 0,
};

const BASE_URL = 'http://127.0.0.1:8803';

// Single shared token fetched once (not per-VU)
let sharedToken = null;
export function setup() {
  // Only attempt login once; if 429, continue with public endpoints
  try {
    const loginRes = http.post(`${BASE_URL}/api/login`, JSON.stringify({
      username: 'Prince pinku',
      password: '8908444prince'
    }), { headers: { 'Content-Type': 'application/json' }, timeout: '30s' });
    if (loginRes.status === 200) {
      sharedToken = JSON.parse(loginRes.body).token;
    }
  } catch (e) {}
  return { authToken: sharedToken };
}

export default function (data) {
  const headers = data.authToken ? { 'Authorization': `Bearer ${data.authToken}` } : {};
  let res = http.get(`${BASE_URL}/api/stats`, { timeout: '10s' });
  check(res, { 'stats: 200': (r) => r.status === 200 }) || errorRate.add(1);
  res = http.get(`${BASE_URL}/api/agents`, { headers, timeout: '10s' });
  check(res, { 'agents: 200': (r) => r.status === 200 }) || errorRate.add(1);
  if (data.authToken) {
    res = http.get(`${BASE_URL}/api/crm`, { headers, timeout: '10s' });
    check(res, { 'crm: 200': (r) => r.status === 200 }) || errorRate.add(1);
  }
  sleep(1);
}

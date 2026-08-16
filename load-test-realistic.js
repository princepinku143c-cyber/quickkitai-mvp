import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const errorRate = new Rate('errors');

export const options = {
  stages: [
    { duration: '30s', target: 20 },    // Warm up: 20 users
    { duration: '1m', target: 50 },     // Ramp to 50
    { duration: '2m', target: 100 },    // Ramp to 100
    { duration: '1m', target: 200 },    // Ramp to 200
    { duration: '1m', target: 100 },    // Ramp down
  ],
  thresholds: {
    http_req_duration: ['p(95)<3000'],
    http_req_failed: ['rate<0.05'],
    errors: ['rate<0.05'],
  },
  setupTimeout: '30s',
};

const BASE_URL = 'https://dashboard.quickkitai.com';
const AUTH_URL = `${BASE_URL}/api/login`;
const STATS_URL = `${BASE_URL}/api/stats`;
const AGENTS_URL = `${BASE_URL}/api/agents`;
const CRM_URL = `${BASE_URL}/api/crm`;
const WORKFLOWS_URL = `${BASE_URL}/api/workflows`;
const HEALTH_URL = `${BASE_URL}/api/health`;
const FACTORY_TEMPLATES = `${BASE_URL}/api/factory/templates`;
const FACTORY_WORKFLOWS = `${BASE_URL}/api/factory/workflows`;

let authToken = null;

export function setup() {
  // Login once to get token
  const loginRes = http.post(AUTH_URL, JSON.stringify({
    username: 'Prince pinku',
    password: '8908444prince'
  }), {
    headers: { 'Content-Type': 'application/json' },
    timeout: '30s',
  });

  if (loginRes.status === 200) {
    const data = JSON.parse(loginRes.body);
    authToken = data.token;
    console.log('✅ Setup: Login successful');
  } else {
    console.log('❌ Setup: Login failed', loginRes.status, loginRes.body);
  }
  return { authToken };
}

export default function (data) {
  const token = data.authToken;
  const headers = token ? { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' } : {};

  // Test 1: Health (public)
  let res = http.get(HEALTH_URL, { timeout: '10s' });
  check(res, { 'health: 200': (r) => r.status === 200 }) || errorRate.add(1);

  // Test 2: Stats (public)
  res = http.get(STATS_URL, { timeout: '10s' });
  check(res, { 'stats: 200': (r) => r.status === 200 }) || errorRate.add(1);

  // Test 3-7: Auth endpoints (only if token available)
  if (token) {
    res = http.get(AGENTS_URL, { headers, timeout: '10s' });
    check(res, { 'agents: 200': (r) => r.status === 200 }) || errorRate.add(1);

    res = http.get(CRM_URL, { headers, timeout: '10s' });
    check(res, { 'crm: 200': (r) => r.status === 200 }) || errorRate.add(1);

    res = http.get(WORKFLOWS_URL, { headers, timeout: '10s' });
    check(res, { 'workflows: 200': (r) => r.status === 200 }) || errorRate.add(1);

    res = http.get(FACTORY_TEMPLATES, { headers, timeout: '10s' });
    check(res, { 'factory/templates: 200': (r) => r.status === 200 }) || errorRate.add(1);

    res = http.get(FACTORY_WORKFLOWS, { headers, timeout: '10s' });
    check(res, { 'factory/workflows: 200': (r) => r.status === 200 }) || errorRate.add(1);
  }

  sleep(1);
}

export function teardown(data) {
  console.log('Load test completed');
}
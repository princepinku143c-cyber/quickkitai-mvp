import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const errorRate = new Rate('errors');

export const options = {
  stages: [
    { duration: '1m', target: 10 },     // Warm up: 10 users
    { duration: '2m', target: 25 },     // Ramp to 25
    { duration: '3m', target: 50 },     // Ramp to 50 (max safe for VPS)
    { duration: '2m', target: 25 },     // Ramp down
    { duration: '1m', target: 0 },      // Cool down
  ],
  thresholds: {
    http_req_duration: ['p(95)<5000'],
    http_req_failed: ['rate<0.10'],
    errors: ['rate<0.10'],
  },
  setupTimeout: '30s',
};

const BASE_URL = 'https://dashboard.quickkitai.com';
const AUTH_URL = `${BASE_URL}/api/login`;
const STATS_URL = `${BASE_URL}/api/stats`;
const AGENTS_URL = `${BASE_URL}/api/agents`;
const CRM_URL = `${BASE_URL}/api/crm`;
const WORKFLOWS_URL = `${BASE_URL}/api/workflows`;
const FACTORY_TEMPLATES = `${BASE_URL}/api/factory/templates`;
const FACTORY_WORKFLOWS = `${BASE_URL}/api/factory/workflows`;

let authToken = null;

export function setup() {
  const loginRes = http.post(AUTH_URL, JSON.stringify({
    username: 'Prince pinku',
    password: '8908444prince'
  }), {
    headers: { 'Content-Type': 'application/json' },
    timeout: '30s',
  });

  if (loginRes.status === 200) {
    authToken = JSON.parse(loginRes.body).token;
    console.log('✅ Setup: Login OK');
  } else {
    console.log('❌ Setup: Login failed', loginRes.status);
  }
  return { authToken };
}

export default function (data) {
  const token = data.authToken;
  const headers = token ? { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' } : {};

  // Health (public)
  let res = http.get(`${BASE_URL}/api/health`, { timeout: '10s' });
  check(res, { 'health: 200': (r) => r.status === 200 }) || errorRate.add(1);

  // Stats (public)
  res = http.get(STATS_URL, { timeout: '10s' });
  check(res, { 'stats: 200': (r) => r.status === 200 }) || errorRate.add(1);

  // Auth endpoints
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

  sleep(2);
}

export function teardown(data) {
  console.log('Load test completed');
}
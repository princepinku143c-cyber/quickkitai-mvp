import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const errorRate = new Rate('errors');

export const options = {
  stages: [
    { duration: '30s', target: 10 },   // Ramp up to 10 users
    { duration: '1m', target: 50 },    // Ramp up to 50 users
    { duration: '2m', target: 100 },   // Ramp up to 100 users
    { duration: '1m', target: 200 },   // Ramp up to 200 users
    { duration: '1m', target: 500 },   // Ramp up to 500 users
    { duration: '2m', target: 1000 },  // Ramp up to 1000 users
    { duration: '1m', target: 0 },     // Ramp down
  ],
  thresholds: {
    http_req_duration: ['p(95)<2000'], // 95% of requests < 2s
    http_req_failed: ['rate<0.01'],    // <1% error rate
    errors: ['rate<0.01'],
  },
};

const BASE_URL = 'https://dashboard.quickkitai.com';
const AUTH_URL = `${BASE_URL}/api/login`;
const STATS_URL = `${BASE_URL}/api/stats`;
const AGENTS_URL = `${BASE_URL}/api/agents`;
const CRM_URL = `${BASE_URL}/api/crm`;
const WORKFLOWS_URL = `${BASE_URL}/api/workflows`;
const HEALTH_URL = `${BASE_URL}/api/health`;

let authToken = null;
let clientId = null;

export function setup() {
  // Login to get auth token
  const loginRes = http.post(AUTH_URL, JSON.stringify({
    username: 'Prince pinku',
    password: '8908444prince'
  }), {
    headers: { 'Content-Type': 'application/json' },
  });

  if (loginRes.status === 200) {
    const data = JSON.parse(loginRes.body);
    authToken = data.token;
    clientId = data.client_id;
    console.log('Setup: Login successful, token acquired');
  } else {
    console.log('Setup: Login failed', loginRes.status, loginRes.body);
  }
  return { authToken, clientId };
}

export default function (data) {
  const token = data.authToken;
  const headers = token ? { 'Authorization': `Bearer ${token}` } : {};

  // Test 1: Health check (no auth)
  let res = http.get(HEALTH_URL);
  check(res, { 'health: 200': (r) => r.status === 200 }) || errorRate.add(1);

  // Test 2: Stats endpoint (public)
  res = http.get(STATS_URL);
  check(res, { 'stats: 200': (r) => r.status === 200 }) || errorRate.add(1);

  // Test 3: Agents (auth required)
  if (token) {
    res = http.get(AGENTS_URL, { headers });
    check(res, { 'agents: 200': (r) => r.status === 200 }) || errorRate.add(1);
  }

  // Test 4: CRM (auth required)
  if (token) {
    res = http.get(CRM_URL, { headers });
    check(res, { 'crm: 200': (r) => r.status === 200 }) || errorRate.add(1);
  }

  // Test 5: Workflows (auth required)
  if (token) {
    res = http.get(WORKFLOWS_URL, { headers });
    check(res, { 'workflows: 200': (r) => r.status === 200 }) || errorRate.add(1);
  }

  // Test 6: Factory templates (auth required)
  if (token) {
    res = http.get(`${BASE_URL}/api/factory/templates`, { headers });
    check(res, { 'factory/templates: 200': (r) => r.status === 200 }) || errorRate.add(1);
  }

  // Test 7: Factory workflows (auth required)
  if (token) {
    res = http.get(`${BASE_URL}/api/factory/workflows`, { headers });
    check(res, { 'factory/workflows: 200': (r) => r.status === 200 }) || errorRate.add(1);
  }

  sleep(1);
}

export function teardown(data) {
  console.log('Load test completed');
}
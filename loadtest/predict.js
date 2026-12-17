import http from 'k6/http';
import { check } from 'k6';

const sample = JSON.parse(open('../sample_request.json'));
const extended = __ENV.PROFILE === 'extended';
const peak = extended ? 150 : 120;
const payloads = [
  sample,
  { ...sample, tenure_months: 60, monthly_charges: 40, contract: 'two-year', internet_service: 'dsl', support_calls: 0 },
  { ...sample, tenure_months: 24, monthly_charges: 62, support_calls: 1 },
  { ...sample, tenure_months: 10, contract: 'one-year', support_calls: 0 },
].map((customer) => JSON.stringify(customer));

export const options = {
  scenarios: {
    predictions: {
      executor: 'ramping-arrival-rate',
      startRate: 2,
      timeUnit: '1s',
      preAllocatedVUs: 12,
      maxVUs: 28,
      stages: [
        { duration: '20s', target: 20 },
        { duration: '30s', target: 60 },
        { duration: '40s', target: 100 },
        { duration: '30s', target: peak },
        { duration: extended ? '3m' : '75s', target: peak },
        { duration: '15s', target: 0 },
      ],
    },
  },
  thresholds: {
    http_req_failed: [{ threshold: 'rate<0.05', abortOnFail: true, delayAbortEval: '30s' }],
    checks: ['rate>0.99'],
  },
};

export default function () {
  const response = http.post('http://127.0.0.1:18080/predict', payloads[(__VU + __ITER) % payloads.length], {
    headers: { Host: 'churn.test', 'Content-Type': 'application/json' },
    timeout: '5s',
    redirects: 0,
  });
  check(response, {
    'HTTP 200 and probability in range': (r) => {
      if (r.status !== 200) return false;
      const p = r.json('churn_probability');
      return typeof p === 'number' && p >= 0 && p <= 1;
    },
  });
}

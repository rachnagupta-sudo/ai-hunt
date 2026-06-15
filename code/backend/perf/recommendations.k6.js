// k6 perf harness — TC-PERF-002
//
// NFR-2: GET /api/recommendations p95 < 600ms.
//
// Acceptance threshold pinned at 500ms to leave headroom for the network
// + Vercel Edge hop the FE actually traverses; if the BE alone is at the
// wire 600ms, the user-visible time will be over.
//
// Usage:
//   BASE_URL=https://staging.api.aieditorial.com \
//   AUTH_TOKEN=eyJhbGc... \
//   k6 run code/backend/perf/recommendations.k6.js
//
// AUTH_TOKEN must be a valid Clerk session JWT for a user that has a
// profile. The included `seed-perf-user.md` runbook shows how to mint one.
//
// Stages:
//   - 30s ramp to 10 VUs           (warm cache, prime connections)
//   - 1m  hold at 10 VUs           (steady state — this window owns p95)
//   - 30s ramp to 0
//
// Why a small VU count: NFR-2 is a single-user latency budget, not a
// throughput target. We hold concurrency low so we measure the tail of
// real responses, not lock contention.

import http from "k6/http";
import { check, sleep } from "k6";
import { Trend, Rate } from "k6/metrics";

const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";
const AUTH_TOKEN = __ENV.AUTH_TOKEN || "";
const LIMIT = __ENV.LIMIT || "6";

// Custom metrics — k6's built-ins cover http_req_duration, but we tag a
// dedicated trend so the report cleanly separates THIS endpoint from any
// other call we might add (e.g. /healthz pre-warm).
const recDuration = new Trend("recommendations_duration", true);
const cacheHitRate = new Rate("recommendations_cache_hit_rate");

export const options = {
  // NFR-2 acceptance: p95 < 600ms wire. Pin a tighter local SLO so the
  // run fails on regressions, not just on cliff-edge breaches.
  thresholds: {
    "recommendations_duration": ["p(95)<500", "p(99)<800"],
    "http_req_failed": ["rate<0.01"],
    "checks": ["rate>0.99"],
  },
  stages: [
    { duration: "30s", target: 10 },
    { duration: "1m", target: 10 },
    { duration: "30s", target: 0 },
  ],
  // Discard small response bodies to keep the k6 working set tight.
  discardResponseBodies: false,
};

export function setup() {
  if (!AUTH_TOKEN) {
    throw new Error(
      "AUTH_TOKEN is required (a Clerk session JWT for a user with a profile). " +
        "See code/backend/perf/seed-perf-user.md."
    );
  }
  // Sanity-check the endpoint is reachable before we count failures.
  const probe = http.get(`${BASE_URL}/healthz`);
  check(probe, { "healthz reachable": (r) => r.status === 200 });
  return { ready: probe.status === 200 };
}

export default function () {
  const params = {
    headers: {
      Authorization: `Bearer ${AUTH_TOKEN}`,
      Accept: "application/json",
    },
    tags: { endpoint: "recommendations" },
  };

  const res = http.get(
    `${BASE_URL}/api/recommendations?limit=${LIMIT}`,
    params,
  );

  recDuration.add(res.timings.duration);

  // Parse `cached` so we can report cold vs warm separately.
  let body = null;
  try {
    body = res.json();
  } catch (_) {
    body = null;
  }
  if (body && typeof body.cached === "boolean") {
    cacheHitRate.add(body.cached ? 1 : 0);
  }

  check(res, {
    "status 200": (r) => r.status === 200,
    "has top": () => Array.isArray(body?.top),
    "top is non-empty": () => Array.isArray(body?.top) && body.top.length > 0,
    "has rest array": () => Array.isArray(body?.rest),
    "card has score": () =>
      Array.isArray(body?.top) &&
      body.top.length > 0 &&
      typeof body.top[0].score === "number",
    "card has why_for_you": () =>
      Array.isArray(body?.top) &&
      body.top.length > 0 &&
      typeof body.top[0].why_for_you === "string",
  });

  // Light think-time so we're not pegging at zero — closer to real usage.
  sleep(0.5);
}

export function handleSummary(data) {
  // Compact summary plus the standard k6 stdout report.
  return {
    stdout: defaultTextSummary(data),
    "perf-summary.json": JSON.stringify(data, null, 2),
  };
}

// Tiny copy of k6's default text summary so handleSummary can return both
// the JSON artifact AND keep stdout readable. (Importing
// 'k6/x/summary' would add a build dep we don't need.)
function defaultTextSummary(data) {
  const m = data.metrics;
  const p = (key, p) =>
    m[key]?.values?.[`p(${p})`]?.toFixed(1) ?? "n/a";
  const rate = (key) => {
    const v = m[key]?.values?.rate;
    return v !== undefined ? (v * 100).toFixed(2) + "%" : "n/a";
  };
  return [
    "",
    "  recommendations performance",
    "  ---------------------------",
    `  iterations:                 ${m.iterations?.values?.count ?? 0}`,
    `  http_req_failed:            ${rate("http_req_failed")}`,
    `  cache hit rate:             ${rate("recommendations_cache_hit_rate")}`,
    `  recommendations p50:        ${p("recommendations_duration", 50)} ms`,
    `  recommendations p95:        ${p("recommendations_duration", 95)} ms`,
    `  recommendations p99:        ${p("recommendations_duration", 99)} ms`,
    "",
  ].join("\n");
}

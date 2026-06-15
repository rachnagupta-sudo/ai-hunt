# Perf-bench setup (TC-PERF-002)

The k6 harness at `recommendations.k6.js` benches `GET /api/recommendations`
against staging (or a local stack). It needs:

1. A user with a saved profile (otherwise the endpoint 404s).
2. A valid Clerk session JWT for that user.

## Local stack

```bash
# 1. Start the stack
cd code && make dev

# 2. Apply migrations
make be-migrate

# 3. Seed: create a profile via the API, using a token from your
#    local Clerk dev tenant. Store the token (not the user) — k6 only
#    needs the token.
TOKEN=$(scripts/perf/mint-dev-token.sh user_perf)   # see TODO note

# 4. Make sure the user has a profile
curl -X PUT http://localhost:8000/api/profiles/me \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"department":"software_development","role":"backend",
       "tasks":["coding","debugging","code_review"],
       "priorities":["save_time","automation"]}'

# 5. Run the bench
BASE_URL=http://localhost:8000 AUTH_TOKEN=$TOKEN \
  k6 run code/backend/perf/recommendations.k6.js
```

## Staging

```bash
BASE_URL=https://staging.api.aieditorial.com \
AUTH_TOKEN=$STAGING_PERF_TOKEN \
k6 run code/backend/perf/recommendations.k6.js
```

`STAGING_PERF_TOKEN` is a long-lived Clerk session token for a dedicated
`perf@aieditorial.com` user with a representative profile. Mint and rotate
it via the Clerk dashboard.

## Thresholds

The script enforces:

| Metric                        | Threshold |
|-------------------------------|-----------|
| `recommendations_duration` p95 | < 500 ms |
| `recommendations_duration` p99 | < 800 ms |
| `http_req_failed` rate         | < 1% |
| `checks` rate                  | > 99% |

The 500 ms target is tighter than NFR-2's 600 ms wire to leave headroom for
the Vercel edge → Render hop the FE actually pays.

## Output

- Stdout: a compact summary including p50/p95/p99 and the cache hit rate
  (lets you see how much of the steady-state window is served from D-8's
  5-min cache vs cold compute).
- `perf-summary.json`: full k6 report — drop into observability or attach
  to the PR.

## TODO

- `scripts/perf/mint-dev-token.sh` is referenced above but doesn't exist
  yet. It should hit the local Clerk dev tenant's session-token endpoint
  for the configured perf user. Owned by E01-Th02-S01-T05 (provision
  Clerk dev + prod tenants — `[human]`); until that task lands, copy a
  token from the FE dev console manually.

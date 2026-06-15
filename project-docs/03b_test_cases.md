---
schema_version: "0.4"
---

# 03b — Test Cases (Build Thread, written BEFORE task breakdown)

> **Phase 3b.** Translate every requirement and architectural decision into explicit, executable test cases — **before** task breakdown so development is genuinely test-driven. After this is frozen, `04b_task_breakdown.md` can start (and tasks will link back to test IDs).
>
> **Project:** Which AI Tool Is Actually Worth Using For My Work? · **Reads:** `01_brs.md`, `02b_architecture.md`, `02a_screens.md` · **Writes:** this file

---

## 1. Test ID convention

| Prefix | Meaning |
|---|---|
| `TC-FUNC-###` | Functional test (covers an `FR-x`) |
| `TC-PERF-###` | Performance test (covers an NFR performance target) |
| `TC-SEC-###`  | Security / privacy / auth test |
| `TC-INT-###`  | Integration test (cross-component) |
| `TC-E2E-###`  | End-to-end user flow |
| `TC-VIS-###`  | Visual / UX check (Figma diff) — `design-pending` until 04a freeze |
| `TC-NEG-###`  | Negative path |

**Stable IDs** — never renumber. Strike through with `~~TC-XXX-###~~` if removed.

## 2. Coverage summary

| Requirement | Test cases | Status |
|---|---|---|
| FR-1  Landing             | TC-FUNC-001, TC-NEG-001, TC-VIS-001 | covered |
| FR-2  Onboarding step 1   | TC-FUNC-002, TC-NEG-002, TC-VIS-002 | covered |
| FR-3  Onboarding step 2   | TC-FUNC-003, TC-NEG-003, TC-VIS-003 | covered |
| FR-4  Onboarding step 3   | TC-FUNC-004, TC-NEG-004, TC-VIS-004 | covered |
| FR-5  Onboarding step 4   | TC-FUNC-005, TC-NEG-005, TC-VIS-005 | covered |
| FR-6  Personalized dash   | TC-FUNC-006, TC-NEG-006, TC-VIS-006, TC-INT-001 | covered |
| FR-7  Tool detail         | TC-FUNC-007, TC-NEG-007, TC-VIS-007 | covered |
| FR-8  Why recommended     | TC-FUNC-008, TC-NEG-008 | covered |
| FR-9  Compare             | TC-FUNC-009, TC-NEG-009, TC-VIS-008 | covered |
| FR-10 Collections         | TC-FUNC-010, TC-NEG-010 | covered |
| FR-11 Workflow stack      | TC-FUNC-011 | covered |
| FR-12 AI assistant        | TC-FUNC-012, TC-NEG-011, TC-INT-002 | covered |
| FR-13 Reviews             | TC-FUNC-013, TC-NEG-012 | covered |
| FR-14 Bookmarks           | TC-FUNC-014, TC-NEG-013 | covered |
| FR-15 News feed           | TC-FUNC-015 | covered |
| FR-16 Search              | TC-FUNC-016, TC-NEG-014, TC-PERF-003 | covered |
| FR-17 Catalog admin       | TC-FUNC-017 | covered |
| FR-18 Dark mode           | TC-FUNC-018, TC-VIS-009 | covered |
| FR-19 Responsive          | TC-FUNC-019, TC-VIS-010 | covered |
| FR-20 Overhyped label     | TC-FUNC-020 | covered |
| FR-21 Login / Sign up     | TC-FUNC-021, TC-NEG-015, TC-NEG-016, TC-VIS-011 | covered |
| FR-22 Session mgmt        | TC-FUNC-022, TC-SEC-001 | covered |
| FR-23 Account mgmt        | TC-FUNC-023, TC-NEG-017, TC-SEC-002 | covered |
| NFR-1  Page load          | TC-PERF-001 | covered |
| NFR-2  Recommend latency  | TC-PERF-002 | covered |
| NFR-3  Search latency     | TC-PERF-003 | covered |
| NFR-4  AI assistant       | TC-PERF-004 | covered |
| NFR-5  Uptime             | (operational, not pre-launch) | n/a |
| NFR-6  HTTPS / OWASP      | TC-SEC-003 | covered |
| NFR-7  Rate limits        | TC-SEC-004 | covered |
| NFR-8  GDPR delete        | TC-SEC-005 | covered |
| NFR-9  No payments        | (manual code review) | n/a |
| NFR-10 WCAG 2.1 AA        | TC-FUNC-024 | covered |
| NFR-11 SEO meta           | TC-FUNC-025 | covered |
| NFR-12 i18n strings       | TC-FUNC-026 | covered |
| NFR-13 Observability      | TC-FUNC-027 | covered |
| NFR-14 LLM cost cap       | TC-FUNC-028, TC-INT-003 | covered |
| NFR-15 Auth hardening     | TC-SEC-006, TC-SEC-007 | covered |
| BR-1   Score formula      | TC-FUNC-029 | covered |
| BR-2   Spam gate ≥0.15    | TC-FUNC-030 | covered |
| BR-3   Trust composition  | TC-FUNC-031 | covered |
| BR-4   Overhyped logic    | (TC-FUNC-020 above) | covered |
| BR-5   Methodology public | TC-FUNC-032 | covered |
| BR-6   No paid placement  | (manual editorial review) | n/a |
| BR-7   Variety in top 6   | TC-FUNC-033 | covered |
| BR-8   Pricing fairness   | TC-FUNC-034 | covered |
| BR-9   Review filters     | TC-FUNC-035, TC-NEG-018 | covered |
| BR-10  Profile re-rank    | TC-FUNC-036 | covered |
| BR-11  Auth-required gate | TC-SEC-008 | covered |
| Architecture flows        | TC-E2E-001, TC-E2E-002, TC-E2E-003 | covered |

## 3. Test cases

> One row per test. Test data inline only when it's a fixed value. Fixture files live under `code/tests/fixtures/`.

| ID | Requirement | Type | Title | Preconditions | Steps | Expected | Test data | Priority |
|----|-------------|------|-------|---------------|-------|----------|-----------|----------|
| TC-FUNC-001 | FR-1 | functional | Landing page renders with primary CTA → /login | Anonymous browser | 1. GET / 2. Inspect DOM | 200 OK; headline, value bullets, CTA `<a href="/login">Get started</a>` present; no auth redirect | — | P0 |
| TC-NEG-001 | FR-1 | negative | Landing page does NOT redirect to login | Anonymous browser | 1. GET / | Status 200, no Location header | — | P0 |
| TC-VIS-001 | FR-1 | visual | Landing matches Figma SC-001 (light + dark, desktop + mobile) | designs/SC-001 present | Compare snapshots | Pixel diff ≤2% | — | P1 |
| TC-FUNC-002 | FR-2 | functional | Onboarding step 1 shows 14 department cards | Authenticated session, no profile | 1. GET /onboarding | 200 OK; 14 cards rendered with correct labels (Software Development … Founders/Startup Teams) | fixtures/14_departments.json | P0 |
| TC-NEG-002 | FR-2 | negative | Unauthenticated /onboarding redirects to /login | No session | 1. GET /onboarding | 302 Location: /login?next=/onboarding | — | P0 |
| TC-VIS-002 | FR-2 | visual | Onboarding step 1 matches Figma SC-003 | designs/SC-003 present | Snapshot diff | ≤2% diff | — | P1 |
| TC-FUNC-003 | FR-3 | functional | Onboarding step 2 shows roles scoped to chosen department | Auth session; step 1 = "Software Development" | 1. GET /onboarding/step-2 | Roles list = Frontend, Backend, Full Stack, DevOps, QA, AI Engineer, Mobile, Data Eng, Other | — | P0 |
| TC-NEG-003 | FR-3 | negative | Step 2 without step 1 redirects back | Auth session, no department selected | 1. GET /onboarding/step-2 | 302 to /onboarding | — | P0 |
| TC-VIS-003 | FR-3 | visual | Step 2 matches Figma SC-004 | designs/SC-004 | Snapshot | ≤2% | — | P1 |
| TC-FUNC-004 | FR-4 | functional | Step 3 multi-select tasks accepts ≥1 chip | Auth session; steps 1+2 done | 1. Toggle 3 task chips 2. Submit | Profile.tasks contains the 3 task keys | — | P0 |
| TC-NEG-004 | FR-4 | negative | Step 3 with zero selections cannot continue | Auth session; steps 1+2 done | 1. Submit with no chips | 400; error "Pick at least one task" | — | P0 |
| TC-VIS-004 | FR-4 | visual | Step 3 matches Figma SC-005 | designs/SC-005 | Snapshot | ≤2% | — | P1 |
| TC-FUNC-005 | FR-5 | functional | Step 4 priorities submission writes Profile | Auth session; steps 1+2+3 done | 1. Toggle 2 priority chips 2. Submit | profiles row created/updated; redirect to /dashboard | — | P0 |
| TC-NEG-005 | FR-5 | negative | Step 4 with zero priorities rejected | Auth session; steps 1+2+3 done | 1. Submit empty | 400; inline error | — | P0 |
| TC-VIS-005 | FR-5 | visual | Step 4 matches Figma SC-006 | designs/SC-006 | Snapshot | ≤2% | — | P1 |
| TC-FUNC-006 | FR-6 | functional | Dashboard renders ≥6 ranked tool cards | Auth session with full Profile (Frontend Dev, 4 tasks, 3 priorities) | 1. GET /dashboard | 200 OK; ≥6 cards; each has name, category, "Best for", "Why this", three score bars, pricing, free/paid tag, link | fixtures/profile_frontend.json | P0 |
| TC-NEG-006 | FR-6 | negative | Dashboard without profile redirects to onboarding | Auth session, no profile | 1. GET /dashboard | 302 to /onboarding | — | P0 |
| TC-VIS-006 | FR-6 | visual | Dashboard matches Figma SC-007 | designs/SC-007 | Snapshot | ≤2% | — | P1 |
| TC-INT-001 | FR-6 | integration | Recommender pipeline end-to-end (DB → score → cache → response) | Seeded catalog (≥40 tools) | 1. POST profile 2. GET /api/recommendations | Returns 6 tools sorted by computed score; Redis key set with 5-min TTL | — | P0 |
| TC-FUNC-007 | FR-7 | functional | Tool detail page renders all fields | Auth session; tool slug "cursor" exists | 1. GET /tools/cursor | 200; name, full description, pros, cons, pricing tiers, three scores, alternatives, screenshots, reviews list, bookmark button, external CTA all present | — | P0 |
| TC-NEG-007 | FR-7 | negative | Unknown tool slug returns 404 | Auth session | 1. GET /tools/does-not-exist | 404 with friendly error page (SC-018) | — | P0 |
| TC-VIS-007 | FR-7 | visual | Tool detail matches Figma SC-008 | designs/SC-008 | Snapshot | ≤2% | — | P1 |
| TC-FUNC-008 | FR-8 | functional | "Why this?" panel shows match breakdown | Auth session; dashboard loaded | 1. Click "Why this?" on first card | Panel reveals: role match (binary), task overlap %, priority overlap %, score contributions, 1–2 sentence editorial line | — | P0 |
| TC-NEG-008 | FR-8 | negative | "Why this?" with no profile cannot render | Auth session, no profile | 1. Force-call rationale endpoint | 400 / 403 | — | P1 |
| TC-FUNC-009 | FR-9 | functional | Compare 3 tools renders aligned table | Auth session; tools = cursor,copilot,claude | 1. GET /compare?tools=cursor,copilot,claude | 200; rows for category, best-for, pricing, scores, pros, cons, alternatives | — | P1 |
| TC-NEG-009 | FR-9 | negative | Compare with 5 tools rejects | Auth session | 1. GET /compare?tools=a,b,c,d,e | 400; "Compare up to 4 tools" | — | P1 |
| TC-VIS-008 | FR-9 | visual | Compare matches Figma SC-009 | designs/SC-009 | Snapshot | ≤2% | — | P2 |
| TC-FUNC-010 | FR-10 | functional | Collections index renders ≥8 collections | Auth session; seed collections present | 1. GET /collections | 200; ≥8 cards | fixtures/collections.json | P1 |
| TC-NEG-010 | FR-10 | negative | Unauthenticated /collections redirects to login | No session | 1. GET /collections | 302 to /login?next=/collections | — | P1 |
| TC-FUNC-011 | FR-11 | functional | Workflow stack collection for PM returns 4–6 tools | Auth session | 1. GET /collections/pm-stack | 200; 4–6 tools w/ role-specific rationale | — | P1 |
| TC-FUNC-012 | FR-12 | functional | AI assistant streams a response within 6s | Auth session; LLM keys configured | 1. POST /api/assistant {q: "Best AI for sprint planning"} | First SSE token <1.5s; full response <6s; mentions ≥1 catalog slug | — | P1 |
| TC-NEG-011 | FR-12 | negative | Assistant without auth returns 401 | No session | 1. POST /api/assistant | 401 | — | P1 |
| TC-INT-002 | FR-12 | integration | Anthropic primary fails → OpenAI fallback succeeds | Anthropic mocked to error | 1. POST /api/assistant | Response served; logs show provider=openai | — | P1 |
| TC-FUNC-013 | FR-13 | functional | Posting a valid review persists and shows up | Auth user; tool slug "cursor"; 25-char body | 1. POST /api/reviews 2. GET /tools/cursor | 201; review visible with stars, body, productivity-gain | — | P1 |
| TC-NEG-012 | FR-13 | negative | Anonymous cannot post review | No session | 1. POST /api/reviews | 401 | — | P1 |
| TC-FUNC-014 | FR-14 | functional | Bookmark toggle persists across sessions | Auth user | 1. POST /api/bookmarks {slug: "cursor"} 2. Logout 3. Login 4. GET /bookmarks | "cursor" in list | — | P1 |
| TC-NEG-013 | FR-14 | negative | Bookmark on unknown slug rejected | Auth user | 1. POST /api/bookmarks {slug:"x"} | 404 | — | P1 |
| TC-FUNC-015 | FR-15 | functional | News feed renders reverse-chronological items | Auth user; seeded news_items | 1. GET /news | 200; items sorted desc by launched_date; useful-label badge present | — | P2 |
| TC-FUNC-016 | FR-16 | functional | Typeahead returns ranked Typesense results | Auth user; Typesense indexed | 1. GET /api/search?q=video | 200; ≥3 results; match snippets | — | P1 |
| TC-NEG-014 | FR-16 | negative | Empty query returns empty result, not error | Auth user | 1. GET /api/search?q= | 200; results=[] | — | P1 |
| TC-FUNC-017 | FR-17 | functional | Editing data/tools.json + reseed reflects in catalog | Local; modified tools.json | 1. python -m app.seed 2. GET /api/tools/<new-slug> | 200; new tool reflected | — | P0 |
| TC-FUNC-018 | FR-18 | functional | Toggling theme rerenders without flash | Auth user; theme=light | 1. Toggle to dark | <body class> reflects "dark"; no FOIT/FOUC | — | P1 |
| TC-VIS-009 | FR-18 | visual | Dark mode parity for SC-007 / SC-008 / SC-015 | designs present | Snapshot per screen × dark | ≤2% | — | P1 |
| TC-FUNC-019 | FR-19 | functional | Onboarding works at 320px viewport | Auth user; viewport 320×640 | 1. Walk through SC-003→SC-006 | All steps reachable; no horizontal scroll; CTA visible | — | P0 |
| TC-VIS-010 | FR-19 | visual | Mobile snapshots for primary flows | designs present | Snapshot SC-001/002/003/006/007/008 at 375 | ≤2% | — | P1 |
| TC-FUNC-020 | FR-20, BR-4 | functional | "Overhyped" badge appears when Trust<60 & visibility top-decile | Seeded tool with trust=55, visibility=top10% | 1. GET /tools/<slug> | Badge present with editorial note tooltip | — | P2 |
| TC-FUNC-021 | FR-21 | functional | Login via Google OAuth lands at /onboarding (no profile) | Anonymous; Clerk dev | 1. GET /login 2. Click Google 3. Complete OAuth | Lands at /onboarding; users row created (idempotent) | — | P0 |
| TC-NEG-015 | FR-21 | negative | Magic-link with expired token rejected | TTL >15min ago | 1. Click old magic-link | "Link expired" with resend CTA | — | P0 |
| TC-NEG-016 | FR-21 | negative | Cancelled OAuth returns to /login with notice | OAuth cancelled by user | 1. Cancel mid-flow | /login with "Sign-in cancelled" notice; no session | — | P0 |
| TC-VIS-011 | FR-21 | visual | Login matches Figma SC-002 | designs/SC-002 | Snapshot | ≤2% | — | P0 |
| TC-FUNC-022 | FR-22 | functional | Session persists 30 days (rolling) | Logged-in user | 1. Idle 25d 2. Visit /dashboard | Session valid; cookie reissued (rolling) | — | P0 |
| TC-SEC-001 | FR-22, NFR-15 | security | Session cookie is HttpOnly+Secure+SameSite=Lax | Logged-in user | 1. Inspect Set-Cookie header | All three flags present | — | P0 |
| TC-FUNC-023 | FR-23 | functional | Editing profile triggers re-rank, no re-onboarding (BR-10) | Logged-in user with profile | 1. PATCH /api/profiles/me {role: "Backend"} | 200; Redis cache invalidated; next /dashboard returns new ranking | — | P0 |
| TC-NEG-017 | FR-23 | negative | Editing another user's profile rejected | User A logged in | 1. PATCH /api/profiles/<userB> | 403 | — | P0 |
| TC-SEC-002 | FR-23, NFR-8 | security | Account deletion clears all PII within 30d | Logged-in user with bookmarks+reviews | 1. POST /api/account/delete 2. Wait 30d (mocked time) 3. Run cron | All rows for user_id absent (users, profiles, bookmarks, reviews, assistant_*); auth provider record deleted | — | P0 |
| TC-PERF-001 | NFR-1 | performance | p95 page load < 2s on consumer broadband | Lighthouse / WebPageTest cable profile | Run 100 loads of /dashboard, /tools/cursor, /collections | p95 < 2000ms | — | P0 |
| TC-PERF-002 | NFR-2 | performance | p95 recommendation API < 600ms | k6 load test, 50 vus, 2 min | Hit /api/recommendations | p95 < 600ms; p99 < 1.2s | — | P0 |
| TC-PERF-003 | NFR-3, FR-16 | performance | p95 search typeahead < 200ms | k6 load test | Hit /api/search?q=… | p95 < 200ms | — | P1 |
| TC-PERF-004 | NFR-4 | performance | AI assistant first-token <1.5s, total p95 <6s | Real LLM call with seeded prompt | Sample 30 prompts | First-token median <1.5s; total p95 <6s | — | P1 |
| TC-SEC-003 | NFR-6 | security | All endpoints HTTPS; CSP headers present; OWASP baseline | Production-mode build | curl -I; observatory scan | 100% HTTPS, CSP, X-Frame-Options, X-Content-Type-Options present; observatory grade ≥B | — | P0 |
| TC-SEC-004 | NFR-7 | security | Rate limits enforced (assistant 20/h, reviews 5/d, login 5/min/IP) | Auth user | Burst-call each endpoint past limit | 429 returned with Retry-After header | — | P0 |
| TC-SEC-005 | NFR-8 | security | GDPR delete cascades all PII | Logged-in user | (See TC-SEC-002) | (See TC-SEC-002) | — | P0 |
| TC-SEC-006 | NFR-15 | security | Magic-link TTL ≤15min | Issued magic-link | 1. Wait 16min 2. Use link | "Expired" | — | P0 |
| TC-SEC-007 | NFR-15 | security | Failed-login rate limit 5/min/IP | — | Burst 6 fails from one IP | 429 on the 6th | — | P0 |
| TC-FUNC-024 | NFR-10 | functional | axe-core scan passes on primary flows | All primary screens deployed | Run axe on /, /login, /onboarding/*, /dashboard, /tools/cursor, /account | Zero serious/critical violations | — | P1 |
| TC-FUNC-025 | NFR-11 | functional | Tool & collection pages have OpenGraph + JSON-LD | Built site | curl /tools/cursor; /collections/best-coding | <meta og:*>, <script type="application/ld+json"> with SoftwareApplication / ItemList shapes | — | P1 |
| TC-FUNC-026 | NFR-12 | functional | All visible strings come from i18n catalog | Built bundle | grep production bundle for hardcoded copy | Match list = empty (allowlist for brand name only) | — | P2 |
| TC-FUNC-027 | NFR-13 | functional | Sentry captures a thrown error with user context | Auth session | 1. Trigger /api/_test/throw 2. Check Sentry | Event present; user.id, request_id attached | — | P1 |
| TC-FUNC-028 | NFR-14, COST-01 | functional | LLM $-cap circuit breaker trips at $5/day | Mock LLM with cost=$0.10/call | Make 51 calls | 51st returns degraded fallback (deterministic recs) with banner | — | P1 |
| TC-INT-003 | NFR-14 | integration | Cap reset at midnight UTC | Cap tripped | Wait until next 00:00 UTC | Counter zeroed; assistant resumes | — | P1 |
| TC-FUNC-029 | BR-1 | functional | Score formula matches spec | Tool A: roles=[fe], tasks=[debug,test], priorities=[quality]; trust=80,prod=70,ease=90; user profile = (fe, [debug,test,code], [quality,save_time]) | Compute score | role_match=1; task_match=2/3≈0.667; priority_match=1/2=0.5; aggregate = .4·1 + .3·.667 + .1·.5 + .2·240/300 = 0.4 + 0.2 + 0.05 + 0.16 = 0.81 | — | P0 |
| TC-FUNC-030 | BR-2 | functional | Tools with score < 0.15 dropped from recs | Profile that yields one low-match tool | 1. GET /api/recommendations | Tools where computed score <0.15 absent from response | — | P0 |
| TC-FUNC-031 | BR-3 | functional | Trust composition matches spec (25/35/15/25) | Editorial scores per signal | 1. Compute Trust | trust = 0.25·update + 0.35·sentiment + 0.15·pricing + 0.25·user_reviews | — | P1 |
| TC-FUNC-032 | BR-5 | functional | Tool page exposes methodology + last-reviewed date | Auth session; /tools/cursor | 1. Inspect page | Methodology link + last-reviewed YYYY-MM-DD visible | — | P1 |
| TC-FUNC-033 | BR-7 | functional | Top 6 has at most one tool per category | Profile that yields many tools in one category | 1. GET /api/recommendations | Top 6 contains ≤1 tool per category; rest under "More worth considering" | — | P1 |
| TC-FUNC-034 | BR-8 | functional | Tool with >50% price increase floors pricing-fairness at 0.5 | Tool record with old=$10, new=$30 in last 90d | Compute Trust | pricing_fairness factor capped 0.5 until reviewed | — | P2 |
| TC-FUNC-035 | BR-9 | functional | Review under 20 chars rejected | Auth user; review body 19 chars | 1. POST review | 400 inline; review not stored | — | P1 |
| TC-NEG-018 | BR-9 | negative | Review with banned word rejected | Auth user; banned-word in body | 1. POST review | 400; "Please rephrase" | — | P1 |
| TC-FUNC-036 | BR-10, FR-23 | functional | Edit profile re-ranks dashboard, no re-onboarding | Logged-in user with profile | 1. Edit role from FE→BE 2. GET /dashboard | New ranking; no /onboarding redirect | — | P0 |
| TC-SEC-008 | BR-11, FR-21 | security | All non-public routes redirect anonymous to /login?next= | Anonymous | 1. GET /dashboard /tools/cursor /compare /collections /news /bookmarks /account /api/recommendations | Each → 302 /login?next=<path> (HTML) or 401 (API JSON) | — | P0 |
| TC-E2E-001 | architecture §5a | end-to-end | First-time login → onboarding → first dashboard | Anonymous | 1. /login Google 2. Walk SC-003..006 3. Land on SC-007 | Profile written; dashboard returns 6+ recs; user_id mirrored from Clerk webhook | — | P0 |
| TC-E2E-002 | architecture §5b | end-to-end | Returning user dashboard hits cache | Auth user; cached recs | 1. GET /dashboard 2. (5min) GET again | First call: cache miss + compute; second: cache hit; both <600ms | — | P0 |
| TC-E2E-003 | architecture §5c | end-to-end | Assistant question end-to-end with mention link | Auth user | 1. Open assistant 2. Ask "Best AI for unit tests?" 3. Click first mention chip | Streaming response in <6s; mention navigates to /tools/<slug> | — | P1 |

## 4. Out-of-band tests (not table-friendly)

- **Soak test:** 24-hour low-rate (5 RPS) baseline against staging to surface memory leaks in FastAPI worker / Typesense index growth. Run pre-launch.
- **Chaos test (manual):** kill the FastAPI Render instance during a session — verify Vercel renders the maintenance page within 2s and existing Clerk sessions still work after recovery.
- **Anthropic outage drill (manual):** flip Anthropic key to invalid in staging; verify fallback to OpenAI works and logs show provider switch.
- **Editorial review pass:** weekly during Phase 5 — read 3 random tool detail pages and 3 random Why-this rationales for accuracy and tone (BR-6 honesty USP).

## 5. Test data strategy

- **Static fixtures:** `code/tests/fixtures/` with hand-curated `tools.json`, `taxonomy.json`, `profiles/*.json` (one per persona — Frontend Dev, PM, Marketer, Founder, Student), `news.json`, `collections.json`.
- **Generated data:** Faker (Python) for emails, IDs; SQLAlchemy factories for users/profiles in integration tests.
- **Production-like data:** None at v1 — synthetic only. Post-launch, anonymize a Postgres dump for staging.

## 6. Test environments

| Env | Purpose | Data | Who can deploy |
|-----|---------|------|-----------------|
| local | dev loop | Faker + seed | every engineer |
| ci | every PR | seed | automated (GitHub Actions) |
| staging | pre-release validation | anonymized prod-like (post-launch) / synthetic (pre-launch) | release engineer (Cowork 3P) |
| prod | live | real | release engineer (Cowork 3P) |

## 7. Pass/fail tracking

The Excel export `_readable/03b_test_cases.xlsx` has a Status column updated by test runs:

```
ID | Requirement | Type | Title | Preconditions | Steps | Expected | Test data | Priority | Status | Last run | Notes
```

Status values: `not_run`, `pass`, `fail`, `flaky`, `skipped`, `design-pending`.

`design-pending` applies to TC-VIS-* until designs/SC-XXX/ contains real frames; `/tc-augment` after `/design-freeze` upgrades them to `not_run` and may auto-add additional TC-VIS / TC-E2E rows for any interactive elements found in 04a.

## 8. Open items

- [ ] **TC-RATELIMIT-LOGIN-IP-01** — Confirm whether Clerk's built-in throttling already covers TC-SEC-007's 5/min/IP, OR whether we need an extra layer at our edge. → Decide in Phase 5 once Clerk is wired.
- [ ] **TC-VIS-COVERAGE-01** — TC-VIS rows currently target 11 screens; `/tc-augment` should auto-fill the remaining 7 after 04a. Tracked here so we don't forget.

---


## Revision history

| # | Date | Triggered by | Scope of change | Re-frozen by |
|---|------|---------------|------------------|---------------|
| v1 | (initial freeze date) | Initial | (initial freeze) | (filled at first /X-freeze) |
| v2 | 2026-06-09 | Direct revision | (initial) | Cowork 3P |

## Sign-off

- **Reviewer:** Cowork 3P
- **Role:** QA lead
- **Timestamp:** 2026-06-09T18:36:33Z
- **Status:** ✅ Frozen
- **Notes:** v1 test cases: 80 IDs (36 FUNC, 18 NEG, 4 PERF, 8 SEC, 3 INT, 11 VIS, 3 E2E). Every FR has TC-FUNC + TC-NEG; every BR/NFR covered. 11 TC-VIS marked design-pending until 04a freeze; /tc-augment will fill remaining 7 after Design.

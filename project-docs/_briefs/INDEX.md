# Brief index — Which AI Tool Is Actually Worth Using For My Work?

_Generated 2026-06-11T11:20:46Z._ Mode: **rolling**.

Read `00_PROJECT_OVERVIEW.md` once at session start, then this file to find the next eligible item, then the per-task / per-story brief.

## Status legend
✅ done · 🟡 in_dev · ⏳ pending · 🔒 blocked · 🚫 skipped (designs missing)

## E01

### E01-Th01-S01 — As the developer, I want a working monorepo so that I can run frontend + backend locally with one command.

- ⏳ `E01-Th01-S01-T01` — Init Next.js 14 frontend skeleton  [claude-code]
- ⏳ `E01-Th01-S01-T02` — Init FastAPI backend skeleton  [claude-code]
- ⏳ `E01-Th01-S01-T03` — docker-compose for Postgres + Redis + Typesense  [claude-code] deps: T01, T02
- ⏳ `E01-Th01-S01-T04` — Root README + make targets  [claude-code] deps: T03

### E01-Th01-S02 — As the developer, I want CI on every PR.

- ⏳ `E01-Th01-S02-T01` — GH Actions FE workflow  [claude-code] deps: E01-Th01-S01-T01
- ⏳ `E01-Th01-S02-T02` — GH Actions BE workflow  [claude-code] deps: E01-Th01-S01-T02
- ⏳ `E01-Th01-S02-T03` — Branch protection on `main`  [human] deps: T01, T02

### E01-Th02-S01 — As the operator, I want deploys triggered on merge to main.

- ⏳ `E01-Th02-S01-T01` — Provision Vercel project + env vars  [human]
- ⏳ `E01-Th02-S01-T02` — Provision Render web + private services  [human]
- ⏳ `E01-Th02-S01-T03` — Provision Supabase Postgres  [human]
- ⏳ `E01-Th02-S01-T04` — Provision Upstash Redis  [human]
- ⏳ `E01-Th02-S01-T05` — Provision Clerk dev + prod tenants  [human]
- ⏳ `E01-Th02-S01-T06` — Wire Sentry on FE + BE  [claude-code] deps: T01, T02

## E02

### E02-Th01-S01 — As a visitor, I can log in via Google / GitHub / email magic-link.

- ⏳ `E02-Th01-S01-T01` — Install @clerk/nextjs + ClerkProvider  [claude-code] deps: E01-Th02-S01-T05
- ⏳ `E02-Th01-S01-T02` — Render `/login` route with branded SignIn widget  [claude-code] deps: T01
- ⏳ `E02-Th01-S01-T03` — Configure Clerk to enable Google + GitHub OAuth  [human] deps: E01-Th02-S01-T05
- ⏳ `E02-Th01-S01-T04` — Configure magic-link email template + 15-min TTL  [human] deps: T03
- ⏳ `E02-Th01-S01-T05` — Implement BR-11 auth gate via Next.js middleware  [claude-code] deps: T01
- ⏳ `E02-Th01-S01-T06` — Implement FastAPI Clerk JWT verifier dependency  [claude-code] deps: E01-Th01-S01-T02
- ⏳ `E02-Th01-S01-T07` — Logout button + flow  [claude-code] deps: T01

### E02-Th01-S02 — As the system, I receive Clerk's `user.created` webhook and mirror the user into Postgres.

- ⏳ `E02-Th01-S02-T01` — `users` table migration  [claude-code] deps: E01-Th01-S01-T02
- ⏳ `E02-Th01-S02-T02` — `/api/webhooks/clerk` route  [claude-code] deps: T01
- ⏳ `E02-Th01-S02-T03` — Idempotent `ensure_user(user_id, email)` helper  [claude-code] deps: T02

### E02-Th02-S01 — As an authenticated user without a profile, I complete onboarding and land on a dashboard.

- ⏳ `E02-Th02-S01-T01` — `profiles` table migration  [claude-code] deps: E02-Th01-S02-T01
- ⏳ `E02-Th02-S01-T02` — Seed `taxonomy.json` (14 dept × roles × tasks × priorities)  [claude-code] deps: T01
- ⏳ `E02-Th02-S01-T03` — API: `GET /api/profiles/me`  [claude-code] deps: T01
- ⏳ `E02-Th02-S01-T04` — API: `PUT /api/profiles/me`  [claude-code] deps: T01
- ⏳ `E02-Th02-S01-T05` — API: `GET /api/taxonomy`  [claude-code] deps: T02
- ⏳ `E02-Th02-S01-T06` — UI: `/onboarding` layout w/ progress bar shell  [claude-code] deps: E02-Th01-S01-T05
- ⏳ `E02-Th02-S01-T07` — UI: Step 1 — Department cards  [claude-code] deps: T06, T05
- ⏳ `E02-Th02-S01-T08` — UI: Step 2 — Role chips + Other  [claude-code] deps: T07
- ⏳ `E02-Th02-S01-T09` — UI: Step 3 — Task chips multi-select  [claude-code] deps: T08
- ⏳ `E02-Th02-S01-T10` — UI: Step 4 — Priority chips + submit  [claude-code] deps: T09, T04
- ⏳ `E02-Th02-S01-T11` — Tests: TC-FUNC-002…005 + TC-NEG-002…005  [claude-code] deps: T03..T10

### E02-Th03-S01 — As an authenticated user, I can edit my profile, log out, or delete my account.

- ⏳ `E02-Th03-S01-T01` — API: `PATCH /api/profiles/me` partial updates  [claude-code] deps: E02-Th02-S01-T01
- ⏳ `E02-Th03-S01-T02` — API: `POST /api/account/delete`  [claude-code] deps: T01
- ⏳ `E02-Th03-S01-T03` — Cron: daily hard-delete of users where `deleted_at < now-30d`  [claude-code] deps: T02
- ⏳ `E02-Th03-S01-T04` — UI: `/account` per SC-015  [claude-code] deps: T01
- ⏳ `E02-Th03-S01-T05` — Cache invalidation hook on profile edit  [claude-code] deps: T01, E03-Th02-S01-T04
- ⏳ `E02-Th03-S01-T06` — Tests: TC-FUNC-023, TC-NEG-017, TC-SEC-002, TC-FUNC-036  [claude-code] deps: T01..T05

## E03

### E03-Th01-S01 — As the system, I have a queryable catalog seeded from JSON.

- ⏳ `E03-Th01-S01-T01` — `tools` + `taxonomy` table migrations  [claude-code] deps: E01-Th01-S01-T02
- ⏳ `E03-Th01-S01-T02` — Curate `data/tools.json` with ≥40 tools  [human]
- ⏳ `E03-Th01-S01-T03` — Seed loader script `app.seed`  [claude-code] deps: T01
- ⏳ `E03-Th01-S01-T04` — Hook seed to deploy step on Render  [claude-code] deps: T03
- ⏳ `E03-Th01-S01-T05` — API: `GET /api/tools/{slug}`  [claude-code] deps: T01
- ⏳ `E03-Th01-S01-T06` — Tests: TC-FUNC-017  [claude-code] deps: T03, T05

### E03-Th02-S01 — As an authenticated user with a profile, I see ≥6 ranked tools on my dashboard.

- ⏳ `E03-Th02-S01-T01` — Recommender module: scoring formula  [claude-code] deps: E03-Th01-S01-T01
- ⏳ `E03-Th02-S01-T02` — Recommender module: candidate pre-filter  [claude-code] deps: T01
- ⏳ `E03-Th02-S01-T03` — Recommender module: BR-7 variety dedupe  [claude-code] deps: T02
- ⏳ `E03-Th02-S01-T04` — Redis cache wrapper (Upstash REST)  [claude-code] deps: E01-Th02-S01-T04
- ⏳ `E03-Th02-S01-T05` — API: `GET /api/recommendations?limit=N`  [claude-code] deps: T01..T04
- ⏳ `E03-Th02-S01-T06` — Rationale generator ("Why this — for YOU")  [claude-code] deps: T01
- ⏳ `E03-Th02-S01-T07` — UI: Dashboard SC-007 layout shell  [claude-code] deps: E02-Th01-S01-T05
- ⏳ `E03-Th02-S01-T08` — UI: Tool card component  [claude-code] deps: T07
- ⏳ `E03-Th02-S01-T09` — UI: "Why this?" expand panel  [claude-code] deps: T08, T06
- ⏳ `E03-Th02-S01-T10` — Empty state per EMPTY-DASH-01  [claude-code] deps: T07
- ⏳ `E03-Th02-S01-T11` — Tests: TC-FUNC-006, TC-NEG-006, TC-INT-001, TC-FUNC-029, TC-FUNC-030, TC-FUNC-033, TC-FUNC-008  [claude-code] deps: T01..T10
- ⏳ `E03-Th02-S01-T12` — k6 perf harness for TC-PERF-002  [claude-code] deps: T05

### E03-Th02-S02 — As an authenticated user, I see "Overhyped" badges where applicable.

- ⏳ `E03-Th02-S02-T01` — Visibility-tier ingest (manual editorial flag at v1)  [claude-code] deps: E03-Th01-S01-T01
- ⏳ `E03-Th02-S02-T02` — Overhyped badge in card + tool detail  [claude-code] deps: E03-Th02-S01-T08, E04-Th01-S01-T01
- ⏳ `E03-Th02-S02-T03` — Tests: TC-FUNC-020  [claude-code] deps: T01, T02

## E04

### E04-Th01-S01 — As an authenticated user, I see full context on one tool at /tools/{slug}.

- ⏳ `E04-Th01-S01-T01` — UI: SC-008 layout w/ sticky right rail  [claude-code] deps: E03-Th01-S01-T05
- ⏳ `E04-Th01-S01-T02` — API: `GET /api/tools/{slug}` returns full DTO  [claude-code] deps: E03-Th01-S01-T05
- ⏳ `E04-Th01-S01-T03` — Tabs: Description / Pricing / Reviews / Alternatives  [claude-code] deps: T01
- ⏳ `E04-Th01-S01-T04` — 404 not-found friendly  [claude-code] deps: T01
- ⏳ `E04-Th01-S01-T05` — Tests: TC-FUNC-007, TC-NEG-007  [claude-code] deps: T01..T04

### E04-Th02-S01 — As an authenticated user, I compare 2–4 tools at /compare.

- ⏳ `E04-Th02-S01-T01` — API: `GET /api/compare?slugs=a,b,c,d`  [claude-code] deps: E04-Th01-S01-T02
- ⏳ `E04-Th02-S01-T02` — UI: SC-009 table w/ sticky labels  [claude-code] deps: E04-Th01-S01-T01
- ⏳ `E04-Th02-S01-T03` — Add-tool picker + remove-column  [claude-code] deps: T02, E05-Th01-S01-T05
- ⏳ `E04-Th02-S01-T04` — Tests: TC-FUNC-009, TC-NEG-009  [claude-code] deps: T01..T03

### E04-Th03-S01 — As an authenticated user, I bookmark tools and revisit them at /bookmarks.

- ⏳ `E04-Th03-S01-T01` — `bookmarks` table migration  [claude-code] deps: E03-Th01-S01-T01
- ⏳ `E04-Th03-S01-T02` — API: POST/DELETE/GET /api/bookmarks  [claude-code] deps: T01
- ⏳ `E04-Th03-S01-T03` — UI: Bookmark icon in card + tool detail  [claude-code] deps: T02, E03-Th02-S01-T08
- ⏳ `E04-Th03-S01-T04` — UI: /bookmarks page per SC-014  [claude-code] deps: T03
- ⏳ `E04-Th03-S01-T05` — Tests: TC-FUNC-014, TC-NEG-013  [claude-code] deps: T01..T04

## E05

### E05-Th01-S01 — As an authenticated user, I get sub-200ms typeahead and filter results.

- ⏳ `E05-Th01-S01-T01` — Typesense schema + mapping for tools  [claude-code] deps: E03-Th01-S01-T03
- ⏳ `E05-Th01-S01-T02` — Indexer job: sync Postgres → Typesense  [claude-code] deps: T01
- ⏳ `E05-Th01-S01-T03` — API: `GET /api/search?q=&filters=…`  [claude-code] deps: T02
- ⏳ `E05-Th01-S01-T04` — UI: Top-bar search input w/ debounced typeahead  [claude-code] deps: T03
- ⏳ `E05-Th01-S01-T05` — UI: /search results page per SC-010  [claude-code] deps: T03
- ⏳ `E05-Th01-S01-T06` — Tests: TC-FUNC-016, TC-NEG-014, TC-PERF-003  [claude-code] deps: T01..T05

### E05-Th02-S01 — As an authenticated user, I browse curated collections.

- ⏳ `E05-Th02-S01-T01` — Curate `data/collections.json` (≥8 + per-role stack)  [human] deps: E03-Th01-S01-T02
- ⏳ `E05-Th02-S01-T02` — `collections` table + seed loader  [claude-code] deps: T01
- ⏳ `E05-Th02-S01-T03` — API: `GET /api/collections` and `/api/collections/{slug}`  [claude-code] deps: T02
- ⏳ `E05-Th02-S01-T04` — UI: /collections per SC-011  [claude-code] deps: T03
- ⏳ `E05-Th02-S01-T05` — UI: /collections/{slug} per SC-012  [claude-code] deps: T03
- ⏳ `E05-Th02-S01-T06` — Tests: TC-FUNC-010, TC-NEG-010, TC-FUNC-011  [claude-code] deps: T01..T05

### E05-Th03-S01 — As an authenticated user, I follow a curated news feed.

- ⏳ `E05-Th03-S01-T01` — `news_items` migration + seed loader  [claude-code] deps: E01-Th01-S01-T02
- ⏳ `E05-Th03-S01-T02` — API: `GET /api/news?cursor=`  [claude-code] deps: T01
- ⏳ `E05-Th03-S01-T03` — UI: /news per SC-013  [claude-code] deps: T02
- ⏳ `E05-Th03-S01-T04` — Tests: TC-FUNC-015  [claude-code] deps: T01..T03

## E06

### E06-Th01-S01 — As an authenticated user, I post a review on a tool.

- ⏳ `E06-Th01-S01-T01` — `reviews` table migration  [claude-code] deps: E01-Th01-S01-T02
- ⏳ `E06-Th01-S01-T02` — API: POST /api/reviews + GET list per slug  [claude-code] deps: T01
- ⏳ `E06-Th01-S01-T03` — Banned-word seed list  [human]
- ⏳ `E06-Th01-S01-T04` — UI: Review modal SC-016  [claude-code] deps: T02
- ⏳ `E06-Th01-S01-T05` — UI: Reviews tab on tool detail  [claude-code] deps: E04-Th01-S01-T03, T02
- ⏳ `E06-Th01-S01-T06` — Tests: TC-FUNC-013, TC-NEG-012, TC-FUNC-035, TC-NEG-018  [claude-code] deps: T01..T05

### E06-Th02-S01 — As an authenticated user, I ask the AI assistant which tool fits a task.

- ⏳ `E06-Th02-S01-T01` — LLM client abstraction  [claude-code] deps: E01-Th02-S01-T06
- ⏳ `E06-Th02-S01-T02` — System prompt template w/ catalog summary + user profile  [claude-code] deps: T01
- ⏳ `E06-Th02-S01-T03` — Rate-limit middleware (per-user/hour, per-IP/min)  [claude-code] deps: E03-Th02-S01-T04
- ⏳ `E06-Th02-S01-T04` — $-cap circuit breaker (NFR-14)  [claude-code] deps: T03
- ⏳ `E06-Th02-S01-T05` — API: `POST /api/assistant` with SSE streaming  [claude-code] deps: T01..T04
- ⏳ `E06-Th02-S01-T06` — UI: SC-017 floating launcher + side panel  [claude-code] deps: T05
- ⏳ `E06-Th02-S01-T07` — Suggested-prompt chips per role  [claude-code] deps: T06
- ⏳ `E06-Th02-S01-T08` — Tests: TC-FUNC-012, TC-NEG-011, TC-INT-002, TC-PERF-004, TC-FUNC-028, TC-INT-003  [claude-code] deps: T01..T07

## E07

### E07-Th01-S01 — As any user, I get full parity in dark mode and on mobile.

- ⏳ `E07-Th01-S01-T01` — Theme toggle in avatar menu + system-pref detect  [claude-code] deps: E02-Th03-S01-T04
- ⏳ `E07-Th01-S01-T02` — Audit + fix dark-mode token use across components  [claude-code] deps: (after E03-E06 land)
- ⏳ `E07-Th01-S01-T03` — Mobile QA pass — onboarding through SC-016 at 320–420px  [claude-code] deps: (after E03-E06)
- ⏳ `E07-Th01-S01-T04` — Visual diff harness for TC-VIS-*  [claude-code] deps: T02

### E07-Th02-S01 — As any user, the site meets WCAG AA + SEO + security baseline.

- ⏳ `E07-Th02-S01-T01` — axe-core CI gate + fix violations  [claude-code] deps: (after E03-E06)
- ⏳ `E07-Th02-S01-T02` — OG + JSON-LD on tool detail and collection pages  [claude-code] deps: E04-Th01-S01-T01, E05-Th02-S01-T05
- ⏳ `E07-Th02-S01-T03` — CSP + security headers on Next.js + FastAPI  [claude-code]
- ⏳ `E07-Th02-S01-T04` — Sentry release + source maps + user context  [claude-code] deps: E01-Th02-S01-T06
- ⏳ `E07-Th02-S01-T05` — Privacy + Terms + About static pages  [claude-code]
- ⏳ `E07-Th02-S01-T06` — Tests: TC-SEC-003..007, TC-FUNC-024, TC-FUNC-025, TC-FUNC-027  [claude-code] deps: T01..T05

### E07-Th03-S01 — As a visitor, the landing page communicates value clearly.

- ⏳ `E07-Th03-S01-T01` — UI: SC-001 hero + how-it-works + footer  [claude-code]
- ⏳ `E07-Th03-S01-T02` — UI: SC-018 404 / 500 pages  [claude-code] deps: T01
- ⏳ `E07-Th03-S01-T03` — Tests: TC-FUNC-001, TC-NEG-001  [claude-code] deps: T01

---

## How to use

1. Pick the next eligible item (lowest unmet deps).
2. Read its brief file.
3. Implement → tests → PR → `/task-complete <id> --pr "#NN"`.
4. Loop. INDEX.md auto-regenerates on each `/task-complete`.

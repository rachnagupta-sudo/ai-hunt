---
schema_version: "0.4"
---

# 04b — Task Breakdown (Build Thread)

> **Phase 4b.** Convert architecture + test cases into sprintable units. Hierarchy: **Epic → Theme → Story → Task**. Every task links to test-case IDs that must pass for it to be done. Claude Code consumes this file directly during development.
>
> **Project:** Which AI Tool Is Actually Worth Using For My Work? · **Reads:** `02b_architecture.md`, `03b_test_cases.md`, `02a_screens.md`

---

## 1. ID convention

```
E##-Th##-S##-T##   (zero-padded; never renumber; ~~strike-through~~ if removed)
```

## 2. Owner enum

| Owner | Meaning |
|---|---|
| `claude-code` | Claude Code drafts the PR; human reviews |
| `human` | Genuinely needs a human (vendor account, secret, design judgment) |
| `either` | Pick whichever is faster |

## 3. Status enum

`not_started` · `in_progress` · `in_review` · `blocked` · `done`

## 4. Epic list

| ID | Epic | Description | Size | Sprint hint |
|----|------|-------------|------|-------------|
| E01 | Foundation | Repo scaffold, CI, env, deploy pipelines, base Next.js + FastAPI hello-world, Postgres connection, Sentry wired | M | Sprint 1 |
| E02 | Auth & Profile | Clerk integration, login/logout, session handling, onboarding wizard, profiles table, account screen, GDPR delete | L | Sprint 1–2 |
| E03 | Catalog & Recommender | tools.json + taxonomy.json seed, DB schema, recommender scoring, "Why this" rationale, dashboard render | L | Sprint 2–3 |
| E04 | Tool detail · Compare · Bookmarks | SC-008, SC-009, bookmarks CRUD | M | Sprint 3 |
| E05 | Search · Collections · News | Typesense wiring, /search, /collections, /news | M | Sprint 3–4 |
| E06 | Reviews · AI Assistant | Reviews CRUD with BR-9 filtering, assistant SSE with LLM fallback chain + circuit breaker | L | Sprint 4 |
| E07 | Polish · A11y · SEO · Hardening | Dark mode, responsive QA, axe scan fixes, OG/JSON-LD, rate-limit hardening, perf budget hits | M | Sprint 4–5 |

## 5. Theme / Story / Task breakdown

### E01 — Foundation

#### Th01 — Repo & CI scaffold

##### S01 — As the developer, I want a working monorepo so that I can run frontend + backend locally with one command.

**Acceptance criteria:**
- [ ] `code/frontend/` runs Next.js 14 (App Router) on `localhost:3000`
- [ ] `code/backend/` runs FastAPI on `localhost:8000`
- [ ] Single `docker-compose up` (or `make dev`) starts both + Postgres + Redis + Typesense
- [ ] README documents the dev loop

**Linked FRs:** FR-17 · **Linked TCs:** TC-FUNC-017 · **Linked screens:** — · **Arch refs:** §2, §7

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E01-Th01-S01-T01 | Init Next.js 14 frontend skeleton | App Router, Tailwind, shadcn init, ESLint+Prettier, TS strict | claude-code | claude-code | 0.5d | — | not_started |
| E01-Th01-S01-T02 | Init FastAPI backend skeleton | Pydantic, SQLAlchemy 2, Alembic, structured logging | claude-code | claude-code | 0.5d | — | not_started |
| E01-Th01-S01-T03 | docker-compose for Postgres + Redis + Typesense | Local dev infra | claude-code | claude-code | 0.5d | T01, T02 | not_started |
| E01-Th01-S01-T04 | Root README + make targets | `make dev`, `make test`, `make lint` | claude-code | claude-code | 0.25d | T03 | not_started |

##### S02 — As the developer, I want CI on every PR.

**Acceptance criteria:**
- [ ] GitHub Actions: lint + typecheck + unit tests on FE and BE
- [ ] Status checks required to merge

**Linked TCs:** — (infra)

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E01-Th01-S02-T01 | GH Actions FE workflow | lint, typecheck, vitest | claude-code | claude-code | 0.5d | E01-Th01-S01-T01 | not_started |
| E01-Th01-S02-T02 | GH Actions BE workflow | ruff, mypy, pytest | claude-code | claude-code | 0.5d | E01-Th01-S01-T02 | not_started |
| E01-Th01-S02-T03 | Branch protection on `main` | Require checks + 1 review | human | human | 0.1d | T01, T02 | not_started |

#### Th02 — Hosting & deploy

##### S01 — As the operator, I want deploys triggered on merge to main.

**Acceptance criteria:**
- [ ] Vercel project for `code/frontend/`, auto-deploy on `main`
- [ ] Render service for `code/backend/`, auto-deploy on `main`
- [ ] Render private service for Typesense
- [ ] Supabase Postgres provisioned
- [ ] Upstash Redis provisioned
- [ ] Clerk dev + prod tenants

**Linked TCs:** — (infra) · **Arch refs:** §7

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E01-Th02-S01-T01 | Provision Vercel project + env vars | Hobby tier; link GitHub | human | human | 0.25d | — | not_started |
| E01-Th02-S01-T02 | Provision Render web + private services | Backend + Typesense | human | human | 0.5d | — | not_started |
| E01-Th02-S01-T03 | Provision Supabase Postgres | Free tier; copy connection string | human | human | 0.25d | — | not_started |
| E01-Th02-S01-T04 | Provision Upstash Redis | REST URL + token | human | human | 0.1d | — | not_started |
| E01-Th02-S01-T05 | Provision Clerk dev + prod tenants | API keys | human | human | 0.25d | — | not_started |
| E01-Th02-S01-T06 | Wire Sentry on FE + BE | DSN env var, source maps | claude-code | claude-code | 0.5d | T01, T02 | not_started |

### E02 — Auth & Profile

#### Th01 — Clerk integration & session middleware

##### S01 — As a visitor, I can log in via Google / GitHub / email magic-link.

**Acceptance criteria:**
- [ ] `/login` renders Clerk `<SignIn>` widget with branded chrome
- [ ] Successful login → `/onboarding` (no profile) or `/dashboard` (existing profile)
- [ ] Logout returns to `/`
- [ ] Session cookie HttpOnly+Secure+SameSite=Lax (verified)

**Linked FRs:** FR-21, FR-22, NFR-15 · **Linked TCs:** TC-FUNC-021, TC-NEG-015, TC-NEG-016, TC-VIS-011, TC-FUNC-022, TC-SEC-001, TC-SEC-006, TC-SEC-007 · **Linked screens:** SC-002 · **Arch refs:** §5a, §8

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E02-Th01-S01-T01 | Install @clerk/nextjs + ClerkProvider | Wrap root layout | claude-code | claude-code | 0.25d | E01-Th02-S01-T05 | not_started |
| E02-Th01-S01-T02 | Render `/login` route with branded SignIn widget | Override Clerk theme to indigo neutrals | claude-code | claude-code | 0.5d | T01 | not_started |
| E02-Th01-S01-T03 | Configure Clerk to enable Google + GitHub OAuth | Dashboard config | human | human | 0.25d | E01-Th02-S01-T05 | not_started |
| E02-Th01-S01-T04 | Configure magic-link email template + 15-min TTL | Clerk dashboard | human | human | 0.25d | T03 | not_started |
| E02-Th01-S01-T05 | Implement BR-11 auth gate via Next.js middleware | Public allowlist; redirect anon → /login?next=<path> | claude-code | claude-code | 0.5d | T01 | not_started |
| E02-Th01-S01-T06 | Implement FastAPI Clerk JWT verifier dependency | Verifies against JWKS, extracts user_id | claude-code | claude-code | 0.5d | E01-Th01-S01-T02 | not_started |
| E02-Th01-S01-T07 | Logout button + flow | Clerk signOut → / | claude-code | claude-code | 0.25d | T01 | not_started |

##### S02 — As the system, I receive Clerk's `user.created` webhook and mirror the user into Postgres.

**Acceptance criteria:**
- [ ] Endpoint `/api/webhooks/clerk` verifies Svix signature
- [ ] On `user.created`, upsert into `users` (idempotent)
- [ ] On `user.deleted`, set `deleted_at` and start GDPR cascade

**Linked FRs:** FR-22, FR-23 · **Linked TCs:** TC-E2E-001, TC-SEC-002 · **Arch refs:** §3b, §6a

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E02-Th01-S02-T01 | `users` table migration | Alembic: id, email, created_at, deleted_at | claude-code | claude-code | 0.25d | E01-Th01-S01-T02 | not_started |
| E02-Th01-S02-T02 | `/api/webhooks/clerk` route | Svix signature verify, upsert | claude-code | claude-code | 0.5d | T01 | not_started |
| E02-Th01-S02-T03 | Idempotent `ensure_user(user_id, email)` helper | Used in webhook AND in JWT-verified endpoints | claude-code | claude-code | 0.25d | T02 | not_started |

#### Th02 — Onboarding wizard (4-step)

##### S01 — As an authenticated user without a profile, I complete onboarding and land on a dashboard.

**Acceptance criteria:**
- [ ] `/onboarding` redirects to `/dashboard` if profile already exists
- [ ] Step 1 shows 14 departments; selection auto-advances
- [ ] Step 2 shows roles scoped to chosen department + Other input
- [ ] Step 3 shows ≥10 task chips relevant to the role; multi-select
- [ ] Step 4 shows 8 priority chips; submitting creates the profile and routes to /dashboard

**Linked FRs:** FR-2, FR-3, FR-4, FR-5 · **Linked TCs:** TC-FUNC-002…005, TC-NEG-002…005, TC-VIS-002…005 · **Linked screens:** SC-003, SC-004, SC-005, SC-006 · **Arch refs:** §5a

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E02-Th02-S01-T01 | `profiles` table migration | Alembic: user_id PK/FK, department, role, tasks[], priorities[], updated_at | claude-code | claude-code | 0.25d | E02-Th01-S02-T01 | not_started |
| E02-Th02-S01-T02 | Seed `taxonomy.json` (14 dept × roles × tasks × priorities) | data/ file + loader | claude-code | claude-code | 0.5d | T01 | not_started |
| E02-Th02-S01-T03 | API: `GET /api/profiles/me` | Returns 404 if no profile, else profile JSON | claude-code | claude-code | 0.25d | T01 | not_started |
| E02-Th02-S01-T04 | API: `PUT /api/profiles/me` | Upsert profile | claude-code | claude-code | 0.25d | T01 | not_started |
| E02-Th02-S01-T05 | API: `GET /api/taxonomy` | Returns departments + roles + tasks + priorities | claude-code | claude-code | 0.25d | T02 | not_started |
| E02-Th02-S01-T06 | UI: `/onboarding` layout w/ progress bar shell | Per SC-003..006 design | claude-code | claude-code | 0.5d | E02-Th01-S01-T05 | not_started |
| E02-Th02-S01-T07 | UI: Step 1 — Department cards | 14 cards, auto-advance | claude-code | claude-code | 0.5d | T06, T05 | not_started |
| E02-Th02-S01-T08 | UI: Step 2 — Role chips + Other | Scoped by department | claude-code | claude-code | 0.5d | T07 | not_started |
| E02-Th02-S01-T09 | UI: Step 3 — Task chips multi-select | ≥1 enforced | claude-code | claude-code | 0.5d | T08 | not_started |
| E02-Th02-S01-T10 | UI: Step 4 — Priority chips + submit | Submit calls PUT /api/profiles/me | claude-code | claude-code | 0.5d | T09, T04 | not_started |
| E02-Th02-S01-T11 | Tests: TC-FUNC-002…005 + TC-NEG-002…005 | Backend integration + FE component | claude-code | claude-code | 1d | T03..T10 | not_started |

#### Th03 — Account & GDPR delete

##### S01 — As an authenticated user, I can edit my profile, log out, or delete my account.

**Acceptance criteria:**
- [ ] `/account` shows email, sign-in method, profile fields editable inline
- [ ] Saving profile fields triggers a re-rank (cache invalidation), no re-onboarding (BR-10)
- [ ] "Delete my account" requires email confirmation
- [ ] Deletion sets `users.deleted_at`; cron hard-deletes after 30 days; cascades to profiles, bookmarks, reviews, assistant_*

**Linked FRs:** FR-23, BR-10 · **Linked TCs:** TC-FUNC-023, TC-NEG-017, TC-SEC-002, TC-FUNC-036 · **Linked screens:** SC-015 · **Arch refs:** §6a, §6c, §8

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E02-Th03-S01-T01 | API: `PATCH /api/profiles/me` partial updates | Auth-scoped (no IDOR) | claude-code | claude-code | 0.5d | E02-Th02-S01-T01 | not_started |
| E02-Th03-S01-T02 | API: `POST /api/account/delete` | Sets deleted_at, audit_log | claude-code | claude-code | 0.5d | T01 | not_started |
| E02-Th03-S01-T03 | Cron: daily hard-delete of users where `deleted_at < now-30d` | Cascade across tables; calls Clerk `deleteUser` | claude-code | claude-code | 0.5d | T02 | not_started |
| E02-Th03-S01-T04 | UI: `/account` per SC-015 | Profile edit, danger zone modal | claude-code | claude-code | 1d | T01 | not_started |
| E02-Th03-S01-T05 | Cache invalidation hook on profile edit | Bust Redis recommendation cache for user_id | claude-code | claude-code | 0.25d | T01, E03-Th02-S01-T04 | not_started |
| E02-Th03-S01-T06 | Tests: TC-FUNC-023, TC-NEG-017, TC-SEC-002, TC-FUNC-036 | — | claude-code | claude-code | 0.75d | T01..T05 | not_started |

### E03 — Catalog & Recommender

#### Th01 — Tool catalog

##### S01 — As the system, I have a queryable catalog seeded from JSON.

**Acceptance criteria:**
- [ ] `data/tools.json` curated with ≥40 real AI tools, full metadata
- [ ] `python -m app.seed` upserts tools + taxonomy on each deploy
- [ ] `tools` table indexed for the recommender (GIN on roles, tasks, priorities)

**Linked FRs:** FR-17 · **Linked TCs:** TC-FUNC-017 · **Arch refs:** §6a, §6b, C-11

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E03-Th01-S01-T01 | `tools` + `taxonomy` table migrations | per arch §6a | claude-code | claude-code | 0.25d | E01-Th01-S01-T02 | not_started |
| E03-Th01-S01-T02 | Curate `data/tools.json` with ≥40 tools | Editorial — names, scores, tags, pricing | human | human | 1d | — | not_started |
| E03-Th01-S01-T03 | Seed loader script `app.seed` | Idempotent upsert | claude-code | claude-code | 0.5d | T01 | not_started |
| E03-Th01-S01-T04 | Hook seed to deploy step on Render | Render build command | human | claude-code | 0.25d | T03 | not_started |
| E03-Th01-S01-T05 | API: `GET /api/tools/{slug}` | Returns full tool DTO | claude-code | claude-code | 0.25d | T01 | not_started |
| E03-Th01-S01-T06 | Tests: TC-FUNC-017 | — | claude-code | claude-code | 0.25d | T03, T05 | not_started |

#### Th02 — Recommender pipeline

##### S01 — As an authenticated user with a profile, I see ≥6 ranked tools on my dashboard.

**Acceptance criteria:**
- [ ] BR-1 score formula implemented exactly
- [ ] BR-2 spam gate (<0.15) drops tools
- [ ] BR-7 variety rule (≤1 per category in top 6)
- [ ] Per-user Redis cache, TTL 5min (D-8)
- [ ] p95 < 600ms (NFR-2)

**Linked FRs:** FR-6, FR-8, BR-1, BR-2, BR-7 · **Linked TCs:** TC-FUNC-006, TC-NEG-006, TC-INT-001, TC-FUNC-029, TC-FUNC-030, TC-FUNC-033, TC-PERF-002, TC-E2E-002 · **Linked screens:** SC-007 · **Arch refs:** §5a, §5b, D-7, D-8

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E03-Th02-S01-T01 | Recommender module: scoring formula | Pure function tested in isolation | claude-code | claude-code | 0.5d | E03-Th01-S01-T01 | not_started |
| E03-Th02-S01-T02 | Recommender module: candidate pre-filter | SQL using GIN indexes on roles[] | claude-code | claude-code | 0.5d | T01 | not_started |
| E03-Th02-S01-T03 | Recommender module: BR-7 variety dedupe | Top-6 with at most 1 per category | claude-code | claude-code | 0.25d | T02 | not_started |
| E03-Th02-S01-T04 | Redis cache wrapper (Upstash REST) | get/set with per-user keys | claude-code | claude-code | 0.5d | E01-Th02-S01-T04 | not_started |
| E03-Th02-S01-T05 | API: `GET /api/recommendations?limit=N` | Auth required; cache-then-compute | claude-code | claude-code | 0.5d | T01..T04 | not_started |
| E03-Th02-S01-T06 | Rationale generator ("Why this — for YOU") | Deterministic phrase from match breakdown | claude-code | claude-code | 0.5d | T01 | not_started |
| E03-Th02-S01-T07 | UI: Dashboard SC-007 layout shell | Top bar, page header, profile chip, sort tabs, filters rail | claude-code | claude-code | 1d | E02-Th01-S01-T05 | not_started |
| E03-Th02-S01-T08 | UI: Tool card component | name, category, scores, "Why this", bookmark, link | claude-code | claude-code | 0.75d | T07 | not_started |
| E03-Th02-S01-T09 | UI: "Why this?" expand panel | Match breakdown + score contributions | claude-code | claude-code | 0.5d | T08, T06 | not_started |
| E03-Th02-S01-T10 | Empty state per EMPTY-DASH-01 | Editorial fallback w/ /collections CTA | claude-code | claude-code | 0.25d | T07 | not_started |
| E03-Th02-S01-T11 | Tests: TC-FUNC-006, TC-NEG-006, TC-INT-001, TC-FUNC-029, TC-FUNC-030, TC-FUNC-033, TC-FUNC-008 | unit + integration | claude-code | claude-code | 1d | T01..T10 | not_started |
| E03-Th02-S01-T12 | k6 perf harness for TC-PERF-002 | Baseline against staging | claude-code | claude-code | 0.5d | T05 | not_started |

##### S02 — As an authenticated user, I see "Overhyped" badges where applicable.

**Linked FRs:** FR-20, BR-4 · **Linked TCs:** TC-FUNC-020 · **Arch refs:** —

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E03-Th02-S02-T01 | Visibility-tier ingest (manual editorial flag at v1) | `tools.visibility_tier` field | claude-code | claude-code | 0.25d | E03-Th01-S01-T01 | not_started |
| E03-Th02-S02-T02 | Overhyped badge in card + tool detail | indigo→amber semantic | claude-code | claude-code | 0.5d | E03-Th02-S01-T08, E04-Th01-S01-T01 | not_started |
| E03-Th02-S02-T03 | Tests: TC-FUNC-020 | — | claude-code | claude-code | 0.25d | T01, T02 | not_started |

### E04 — Tool detail · Compare · Bookmarks

#### Th01 — Tool detail page

##### S01 — As an authenticated user, I see full context on one tool at /tools/{slug}.

**Linked FRs:** FR-7, FR-13 (read), FR-14 (button) · **Linked TCs:** TC-FUNC-007, TC-NEG-007, TC-VIS-007 · **Linked screens:** SC-008 · **Arch refs:** §6a

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E04-Th01-S01-T01 | UI: SC-008 layout w/ sticky right rail | Tabs, sticky scores card | claude-code | claude-code | 1d | E03-Th01-S01-T05 | not_started |
| E04-Th01-S01-T02 | API: `GET /api/tools/{slug}` returns full DTO | Includes alternatives, reviews preview | claude-code | claude-code | 0.25d | E03-Th01-S01-T05 | not_started |
| E04-Th01-S01-T03 | Tabs: Description / Pricing / Reviews / Alternatives | Each its own subcomponent | claude-code | claude-code | 0.75d | T01 | not_started |
| E04-Th01-S01-T04 | 404 not-found friendly | Reuse SC-018 inline | claude-code | claude-code | 0.25d | T01 | not_started |
| E04-Th01-S01-T05 | Tests: TC-FUNC-007, TC-NEG-007 | — | claude-code | claude-code | 0.5d | T01..T04 | not_started |

#### Th02 — Side-by-side compare

##### S01 — As an authenticated user, I compare 2–4 tools at /compare.

**Linked FRs:** FR-9 · **Linked TCs:** TC-FUNC-009, TC-NEG-009, TC-VIS-008 · **Linked screens:** SC-009

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E04-Th02-S01-T01 | API: `GET /api/compare?slugs=a,b,c,d` | Validates 2..4 | claude-code | claude-code | 0.25d | E04-Th01-S01-T02 | not_started |
| E04-Th02-S01-T02 | UI: SC-009 table w/ sticky labels | Mobile swipe-card variant | claude-code | claude-code | 1d | E04-Th01-S01-T01 | not_started |
| E04-Th02-S01-T03 | Add-tool picker + remove-column | Typeahead from /api/search | claude-code | claude-code | 0.5d | T02, E05-Th01-S01-T05 | not_started |
| E04-Th02-S01-T04 | Tests: TC-FUNC-009, TC-NEG-009 | — | claude-code | claude-code | 0.5d | T01..T03 | not_started |

#### Th03 — Bookmarks

##### S01 — As an authenticated user, I bookmark tools and revisit them at /bookmarks.

**Linked FRs:** FR-14 · **Linked TCs:** TC-FUNC-014, TC-NEG-013 · **Linked screens:** SC-014

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E04-Th03-S01-T01 | `bookmarks` table migration | composite PK (user_id, tool_slug) | claude-code | claude-code | 0.1d | E03-Th01-S01-T01 | not_started |
| E04-Th03-S01-T02 | API: POST/DELETE/GET /api/bookmarks | Auth-scoped | claude-code | claude-code | 0.5d | T01 | not_started |
| E04-Th03-S01-T03 | UI: Bookmark icon in card + tool detail | Optimistic toggle + toast | claude-code | claude-code | 0.5d | T02, E03-Th02-S01-T08 | not_started |
| E04-Th03-S01-T04 | UI: /bookmarks page per SC-014 | Empty-state CTA | claude-code | claude-code | 0.5d | T03 | not_started |
| E04-Th03-S01-T05 | Tests: TC-FUNC-014, TC-NEG-013 | — | claude-code | claude-code | 0.25d | T01..T04 | not_started |

### E05 — Search · Collections · News

#### Th01 — Search & filters

##### S01 — As an authenticated user, I get sub-200ms typeahead and filter results.

**Linked FRs:** FR-16 · **Linked TCs:** TC-FUNC-016, TC-NEG-014, TC-PERF-003 · **Linked screens:** SC-010 · **Arch refs:** §5d, D-2

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E05-Th01-S01-T01 | Typesense schema + mapping for tools | name, description, category, tags, scores | claude-code | claude-code | 0.25d | E03-Th01-S01-T03 | not_started |
| E05-Th01-S01-T02 | Indexer job: sync Postgres → Typesense | Run on seed + on-demand | claude-code | claude-code | 0.5d | T01 | not_started |
| E05-Th01-S01-T03 | API: `GET /api/search?q=&filters=…` | Proxies to Typesense | claude-code | claude-code | 0.5d | T02 | not_started |
| E05-Th01-S01-T04 | UI: Top-bar search input w/ debounced typeahead | 150ms debounce | claude-code | claude-code | 0.5d | T03 | not_started |
| E05-Th01-S01-T05 | UI: /search results page per SC-010 | Filters rail | claude-code | claude-code | 0.75d | T03 | not_started |
| E05-Th01-S01-T06 | Tests: TC-FUNC-016, TC-NEG-014, TC-PERF-003 | k6 for perf | claude-code | claude-code | 0.5d | T01..T05 | not_started |

#### Th02 — Collections

##### S01 — As an authenticated user, I browse curated collections.

**Linked FRs:** FR-10, FR-11 · **Linked TCs:** TC-FUNC-010, TC-NEG-010, TC-FUNC-011 · **Linked screens:** SC-011, SC-012

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E05-Th02-S01-T01 | Curate `data/collections.json` (≥8 + per-role stack) | Editorial | human | human | 1d | E03-Th01-S01-T02 | not_started |
| E05-Th02-S01-T02 | `collections` table + seed loader | name, slug, intro, ordered tool slugs | claude-code | claude-code | 0.5d | T01 | not_started |
| E05-Th02-S01-T03 | API: `GET /api/collections` and `/api/collections/{slug}` | — | claude-code | claude-code | 0.25d | T02 | not_started |
| E05-Th02-S01-T04 | UI: /collections per SC-011 | — | claude-code | claude-code | 0.5d | T03 | not_started |
| E05-Th02-S01-T05 | UI: /collections/{slug} per SC-012 | Filters scoped | claude-code | claude-code | 0.5d | T03 | not_started |
| E05-Th02-S01-T06 | Tests: TC-FUNC-010, TC-NEG-010, TC-FUNC-011 | — | claude-code | claude-code | 0.5d | T01..T05 | not_started |

#### Th03 — News feed

##### S01 — As an authenticated user, I follow a curated news feed.

**Linked FRs:** FR-15 · **Linked TCs:** TC-FUNC-015 · **Linked screens:** SC-013

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E05-Th03-S01-T01 | `news_items` migration + seed loader | — | claude-code | claude-code | 0.25d | E01-Th01-S01-T02 | not_started |
| E05-Th03-S01-T02 | API: `GET /api/news?cursor=` | Pagination | claude-code | claude-code | 0.25d | T01 | not_started |
| E05-Th03-S01-T03 | UI: /news per SC-013 | Infinite scroll | claude-code | claude-code | 0.75d | T02 | not_started |
| E05-Th03-S01-T04 | Tests: TC-FUNC-015 | — | claude-code | claude-code | 0.25d | T01..T03 | not_started |

### E06 — Reviews · AI Assistant

#### Th01 — Reviews

##### S01 — As an authenticated user, I post a review on a tool.

**Linked FRs:** FR-13, BR-9 · **Linked TCs:** TC-FUNC-013, TC-NEG-012, TC-FUNC-035, TC-NEG-018 · **Linked screens:** SC-008, SC-016

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E06-Th01-S01-T01 | `reviews` table migration | per arch §6a | claude-code | claude-code | 0.25d | E01-Th01-S01-T02 | not_started |
| E06-Th01-S01-T02 | API: POST /api/reviews + GET list per slug | Validates ≥20 chars + banned-word filter (BR-9) | claude-code | claude-code | 0.5d | T01 | not_started |
| E06-Th01-S01-T03 | Banned-word seed list | data/banned_words.txt | human | human | 0.25d | — | not_started |
| E06-Th01-S01-T04 | UI: Review modal SC-016 | Stars + textarea + productivity-gain numeric | claude-code | claude-code | 0.5d | T02 | not_started |
| E06-Th01-S01-T05 | UI: Reviews tab on tool detail | List + average + distribution bar | claude-code | claude-code | 0.5d | E04-Th01-S01-T03, T02 | not_started |
| E06-Th01-S01-T06 | Tests: TC-FUNC-013, TC-NEG-012, TC-FUNC-035, TC-NEG-018 | — | claude-code | claude-code | 0.5d | T01..T05 | not_started |

#### Th02 — AI assistant

##### S01 — As an authenticated user, I ask the AI assistant which tool fits a task.

**Linked FRs:** FR-12, NFR-4, NFR-7, NFR-14 · **Linked TCs:** TC-FUNC-012, TC-NEG-011, TC-INT-002, TC-PERF-004, TC-FUNC-028, TC-INT-003, TC-E2E-003 · **Linked screens:** SC-017 · **Arch refs:** §5c, D-4

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E06-Th02-S01-T01 | LLM client abstraction | Anthropic primary; OpenAI/Gemini fallback chain | claude-code | claude-code | 0.5d | E01-Th02-S01-T06 | not_started |
| E06-Th02-S01-T02 | System prompt template w/ catalog summary + user profile | Locked to "tool recommendation" scope | claude-code | claude-code | 0.5d | T01 | not_started |
| E06-Th02-S01-T03 | Rate-limit middleware (per-user/hour, per-IP/min) | Backed by Redis | claude-code | claude-code | 0.5d | E03-Th02-S01-T04 | not_started |
| E06-Th02-S01-T04 | $-cap circuit breaker (NFR-14) | Daily counter; fallback when tripped | claude-code | claude-code | 0.5d | T03 | not_started |
| E06-Th02-S01-T05 | API: `POST /api/assistant` with SSE streaming | Wires T01..T04 | claude-code | claude-code | 1d | T01..T04 | not_started |
| E06-Th02-S01-T06 | UI: SC-017 floating launcher + side panel | Streaming render, mention chips | claude-code | claude-code | 1d | T05 | not_started |
| E06-Th02-S01-T07 | Suggested-prompt chips per role | From taxonomy | claude-code | claude-code | 0.25d | T06 | not_started |
| E06-Th02-S01-T08 | Tests: TC-FUNC-012, TC-NEG-011, TC-INT-002, TC-PERF-004, TC-FUNC-028, TC-INT-003 | LLM mocked in unit; one live smoke test | claude-code | claude-code | 1d | T01..T07 | not_started |

### E07 — Polish · A11y · SEO · Hardening

#### Th01 — Dark mode + responsive

##### S01 — As any user, I get full parity in dark mode and on mobile.

**Linked FRs:** FR-18, FR-19 · **Linked TCs:** TC-FUNC-018, TC-VIS-009, TC-FUNC-019, TC-VIS-010 · **Arch refs:** —

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E07-Th01-S01-T01 | Theme toggle in avatar menu + system-pref detect | next-themes | claude-code | claude-code | 0.25d | E02-Th03-S01-T04 | not_started |
| E07-Th01-S01-T02 | Audit + fix dark-mode token use across components | Visual diff with Storybook or Chromatic-lite | claude-code | claude-code | 1d | (after E03-E06 land) | not_started |
| E07-Th01-S01-T03 | Mobile QA pass — onboarding through SC-016 at 320–420px | Fix overflow / touch targets | claude-code | claude-code | 0.75d | (after E03-E06) | not_started |
| E07-Th01-S01-T04 | Visual diff harness for TC-VIS-* | Playwright + reference screenshots | claude-code | claude-code | 0.75d | T02 | not_started |

#### Th02 — Accessibility, SEO, observability, security baseline

##### S01 — As any user, the site meets WCAG AA + SEO + security baseline.

**Linked FRs:** NFR-6, NFR-7, NFR-8, NFR-10, NFR-11, NFR-13, NFR-15 · **Linked TCs:** TC-SEC-003..007, TC-FUNC-024, TC-FUNC-025, TC-FUNC-027

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E07-Th02-S01-T01 | axe-core CI gate + fix violations | NFR-10 | claude-code | claude-code | 1d | (after E03-E06) | not_started |
| E07-Th02-S01-T02 | OG + JSON-LD on tool detail and collection pages | NFR-11 | claude-code | claude-code | 0.5d | E04-Th01-S01-T01, E05-Th02-S01-T05 | not_started |
| E07-Th02-S01-T03 | CSP + security headers on Next.js + FastAPI | NFR-6 | claude-code | claude-code | 0.5d | — | not_started |
| E07-Th02-S01-T04 | Sentry release + source maps + user context | NFR-13 | claude-code | claude-code | 0.25d | E01-Th02-S01-T06 | not_started |
| E07-Th02-S01-T05 | Privacy + Terms + About static pages | Legal copy review by human | human | claude-code | 0.5d | — | not_started |
| E07-Th02-S01-T06 | Tests: TC-SEC-003..007, TC-FUNC-024, TC-FUNC-025, TC-FUNC-027 | — | claude-code | claude-code | 0.75d | T01..T05 | not_started |

#### Th03 — Landing + Auth-gate polish

##### S01 — As a visitor, the landing page communicates value clearly.

**Linked FRs:** FR-1 · **Linked TCs:** TC-FUNC-001, TC-NEG-001, TC-VIS-001 · **Linked screens:** SC-001

| Task ID | Title | Description | Owner | Dev tool | Estimate | Depends on | Status |
|---|---|---|---|---|---|---|---|
| E07-Th03-S01-T01 | UI: SC-001 hero + how-it-works + footer | Static, server-rendered | claude-code | claude-code | 1d | — | not_started |
| E07-Th03-S01-T02 | UI: SC-018 404 / 500 pages | Reused fallback | claude-code | claude-code | 0.25d | T01 | not_started |
| E07-Th03-S01-T03 | Tests: TC-FUNC-001, TC-NEG-001 | — | claude-code | claude-code | 0.25d | T01 | not_started |

## 6. Dependency graph

```
E01 Foundation
  └─▶ E02 Auth & Profile
        └─▶ E03 Catalog & Recommender
              ├─▶ E04 Tool detail · Compare · Bookmarks
              ├─▶ E05 Search · Collections · News
              └─▶ E06 Reviews · AI Assistant
                    └─▶ E07 Polish · A11y · SEO · Hardening
```

E04, E05, E06 can run in parallel after E03 lands.

## 7. Sprint plan (proposed)

| Sprint | Epics in flight | Goal |
|--------|------------------|------|
| 1 | E01 (all themes) + E02-Th01 | Repo, CI, hosting, Clerk auth working end-to-end on staging |
| 2 | E02-Th02, E02-Th03, E03-Th01 | Onboarding wizard live; account screen; catalog seeded |
| 3 | E03-Th02, E04-Th01, E04-Th03 | Dashboard recs live; tool detail + bookmarks |
| 4 | E04-Th02, E05 (all), E06-Th01 | Compare, search, collections, news, reviews |
| 5 | E06-Th02, E07 (all) | AI assistant + polish + a11y + SEO + landing → ready for /testing-freeze |

## 8. Definition of Done (universal)

- [ ] All linked test cases (TC-XXX) pass in CI
- [ ] PR reviewed by ≥1 human (Phase 7 enforces this)
- [ ] Story acceptance criteria checked off
- [ ] No new `[OPEN]` items without owner + ETA
- [ ] Inline comments + relevant `.md` updated
- [ ] No new lint / type-check warnings

## 9. Parallelism guidance for Claude Code

| Can run in parallel | Must be sequential |
|---|---|
| E04-Th01 ‖ E04-Th02 ‖ E04-Th03 (different surfaces, share read API) | E03-Th01 → E03-Th02 (recommender depends on catalog) |
| E05-Th01 ‖ E05-Th02 ‖ E05-Th03 | E02-Th01 → E02-Th02 → E02-Th03 (auth → onboarding → account) |
| E06-Th01 ‖ E06-Th02 | E07-Th01-S01-T02 / T03 must wait until E03–E06 complete |

## 10. Open items

- [ ] **EST-01** — All estimates above are days assuming Claude Code as primary implementer. Adjust ±50% for human-only execution. Tracked here so we don't lose context.
- [ ] **DESIGN-DEP-01** — All TC-VIS-* tests block on `04a_design.md` having frames in `designs/SC-XXX/`. Phase 4a has not started yet. `/dev-start` defaults to strict mode; we may opt into `--rolling` to begin E01-E02 implementation while design lands for E03+.
- [ ] **SEED-CATALOG-01** — `data/tools.json` curation (E03-Th01-S01-T02) is the single biggest human task. Schedule deliberately (a full day of editorial work).

---


## Revision history

| # | Date | Triggered by | Scope of change | Re-frozen by |
|---|------|---------------|------------------|---------------|
| v1 | (initial freeze date) | Initial | (initial freeze) | (filled at first /X-freeze) |
| v2 | 2026-06-11 | Direct revision | (initial) | Cowork 3P |

## Sign-off

- **Reviewer:** Cowork 3P
- **Role:** Engineering Manager
- **Timestamp:** 2026-06-11T11:03:53Z
- **Status:** ✅ Frozen
- **Notes:** v1 task breakdown: 7 epics, 18 themes, 21 stories, 118 tasks. Every task linked to TC-XXX from 03b. 5-sprint plan with parallelism guidance. Design Thread fully frozen at 04a v2 (15/18 screens designed). 3 non-blocking open items carried: EST-01, DESIGN-DEP-01, SEED-CATALOG-01.

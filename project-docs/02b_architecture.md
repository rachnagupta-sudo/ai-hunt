---
schema_version: "0.4"
---

# 02b — System Architecture (Build Thread)

> **Phase 2b.** Define the system design that delivers the BRS. After this is frozen, `03b_test_cases.md` can start.
>
> **Project:** Which AI Tool Is Actually Worth Using For My Work? · **Reads:** `01_brs.md`, `00_kb.md` · **Writes:** this file
>
> **Hard rule:** No requirements here (BRS territory). No code-level micro-decisions (manual territory).

---

## 1. Overview & objectives

`ai-hunt` is a small, login-gated personalized recommendation web app. The architecture optimizes for: (1) shipping a v1 fast on free / cheap hosting tiers, (2) a transparent recommendation engine that runs in well under 600ms p95 without ML infrastructure, (3) a clean separation between the catalog (mostly read-only, editorially curated) and user state (writable, auth-gated). It deliberately does **not** optimize for: high write throughput, multi-region availability, or vendor self-service. Auth is mandatory at the front door (CR-001) — login is the first non-public route, every recommendation/profile/bookmark/review/assistant endpoint requires a session.

## 1.5. Architecture story

A first-time visitor lands on a public marketing page. They click "Get started" and hit `/login`, where Clerk (the chosen managed auth provider) handles Google OAuth, GitHub OAuth, or email magic-link. On success Clerk creates a session and our Next.js middleware mirrors the Clerk `user_id` into our Postgres `users` row (creating it on first sight). The user then enters a 4-step onboarding (Department → Role → Tasks → Priorities) which writes one `profiles` row keyed by `user_id`. From that point forward every authenticated route — dashboard, tool detail, compare, collections, news, bookmarks, assistant, account — is served by the FastAPI backend behind a Clerk-issued JWT check.

The recommendation engine is intentionally not ML. It is a deterministic scoring formula (BR-1) over a small, hand-curated catalog of ~40 tools. Each tool carries roles[], tasks[], priorities[] tags plus three editorial scores (trust, productivity, ease). At dashboard load, the backend computes `score = 0.40·role_match + 0.30·task_match + 0.10·priority_match + 0.20·(prod+trust+ease)/300` for every tool, drops anything under 0.15 (BR-2 anti-spam gate), and returns the top 6 with a generated rationale. This runs in a single Postgres query plus an in-process scoring pass — sub-100ms typical, well within NFR-2's 600ms budget.

The AI assistant (FR-12) is the only LLM-bound surface. We hit Anthropic Claude first (better long-context for our catalog), fall back to OpenAI, then Gemini. A daily $5 spend cap (NFR-14, COST-01) is enforced by a Redis-counter circuit breaker; when tripped, the assistant returns a graceful fallback that re-uses the deterministic recommender. Search (FR-16) is a Typesense single-binary instance running alongside the backend on Render — sub-50ms typeahead without paying Algolia rates. The catalog and taxonomy live in two JSON files in the backend repo (`data/tools.json`, `data/taxonomy.json`), seeded into Postgres on each deploy — keeps editorial changes a PR away, no DB migration ceremony.

Hosting is the cheapest credible v1 stack: Vercel for Next.js (free hobby), Render for the FastAPI + Typesense services (~$7–14/mo), Supabase for managed Postgres (free tier covers v1 traffic). Clerk's free tier covers up to 10k MAU.

## 2. Tech stack

| Layer | Choice | Why | Alternatives considered | Why rejected |
|---|---|---|---|---|
| Frontend | Next.js 14 (App Router) + Tailwind + shadcn/ui | Spec-mandated; server-rendered routing fits the auth-gated topology; shadcn keeps the UI premium without a design system project | Remix; SvelteKit; pure React + Vite | Less ecosystem alignment with Clerk + Vercel; team familiarity with Next.js wins |
| Backend | FastAPI (Python 3.11) | Spec-allowed; great for the small relational + LLM-orchestration shape of this system; async support; pydantic schemas mirror frontend types | Node.js (Express / Hono); Go (chi) | Python AI ecosystem is closer to LLM SDKs; Pydantic + SQLAlchemy combo is hard to beat at this scale |
| Database | Postgres 15 (Supabase managed) | Single store covers users, profiles, tools, reviews, bookmarks; Supabase free tier; row-level security available later if needed | MongoDB; SQLite | Relational shape is right; SQLite doesn't scale to a hosted multi-instance backend |
| Cache | Redis (Upstash free tier) | Used for: assistant rate limiting, $-cap circuit breaker counter, recommendation cache (per-user TTL 5min) | In-process LRU only; Memcached | Need cross-instance state for circuit breaker; Upstash REST API is free at v1 traffic |
| Queue / pub-sub | None at v1 | Trust-score signal ingestion is post-launch (FU-7); current flows are all sync request/response | Cloud Tasks; SQS; Celery | Adding a queue without a job to run would be over-engineering |
| Auth | Clerk (managed) | Handles magic-link + Google + GitHub OAuth out of the box; <1 day to integrate with Next.js; free up to 10k MAU; resolves AUTH-01 | Auth0 (more expensive, fewer Next.js niceties); Supabase Auth (tighter DB integration but more setup); Firebase (decoupled from our DB vendor) | Clerk wins on time-to-MVP; we mirror `user_id` into Postgres so we're not vendor-locked |
| Search | Typesense (self-hosted on Render) | Sub-50ms typeahead; free; single binary; OSS; resolves SEARCH-01 | Algolia (paid; faster, but free tier won't last); Postgres FTS only (loses fuzzy & typeahead snappiness) | Algolia overkill at v1 traffic; Postgres FTS shippable but degrades the "smart filters" UX |
| LLM | Anthropic Claude (primary), OpenAI (fallback), Gemini (secondary fallback) | Spec-mandated triple; Claude leads on long-context catalog reasoning, OpenAI is cheapest fallback | Single-provider | Vendor outage resilience is in §11 risk model |
| Hosting | Vercel (frontend) + Render (backend + Typesense) + Supabase (Postgres) + Upstash (Redis) | Cheapest credible split; each vendor's free / hobby tier covers v1; resolves COST-01-adjacent infra spend | Fly.io single-vendor; Vercel-only with serverless functions | Fly is fine but adds ops surface; Vercel-only couples backend lifetime to Next.js lifetime |
| Observability | Vercel Analytics (frontend) + Sentry (errors, both ends) + structured stdout logs on Render | NFR-13 baseline; Sentry free tier covers v1 | Datadog; New Relic | Cost; not justified at v1 traffic |
| CI/CD | GitHub Actions (lint + test + typecheck) → Vercel auto-deploy on `main` (frontend), Render auto-deploy on `main` (backend) | Zero-vendor, free tier, matches the hosting choices | CircleCI; GitLab CI | GitHub Actions is the path of least resistance |

## 3. System architecture (logical topology)

**Diagram type:** `flow`

The system has three runtime tiers (browser, edge/frontend, backend services) and two persistent data stores (Postgres, Redis). External integrations are the auth provider (Clerk), three LLM APIs (Anthropic, OpenAI, Gemini), and the search index (Typesense, which we self-host but treat as a separate service for testing and isolation).

### 3a. Components

| ID | Component | Type | Responsibilities |
|----|-----------|------|------------------|
| C-1 | Browser (Next.js client) | client | Renders SSR + client-rendered pages; calls our API; embeds Clerk's `<SignIn>` widget on `/login` |
| C-2 | Next.js server (Vercel) | service | SSR; auth middleware (Clerk SDK verifies session, gates protected routes per BR-11); BFF for the FastAPI backend |
| C-3 | FastAPI backend (Render) | service | All business logic — onboarding writes, recommendations, comparison, collections, news, reviews, bookmarks, assistant orchestration |
| C-4 | Postgres (Supabase) | store | Source of truth for users, profiles, tools, taxonomy, reviews, bookmarks, news_items, audit_log |
| C-5 | Redis (Upstash) | store | Assistant rate-limit counters; LLM $-cap circuit breaker; recommendation cache (per-user, TTL 5min) |
| C-6 | Typesense (Render) | service | Search index for tools (typeahead, fuzzy, filters); fed by a sync job after seed |
| C-7 | Clerk (external) | external | Auth provider; manages sign-up, sign-in, sessions; webhook fires `user.created` to C-3 |
| C-8 | Anthropic Claude API | external | Primary LLM for FR-12 assistant |
| C-9 | OpenAI API | external | Fallback LLM |
| C-10 | Gemini API | external | Secondary fallback LLM |
| C-11 | Catalog seed (`data/tools.json`, `data/taxonomy.json`) | lib | Editorial source of truth; seeded into Postgres on each deploy via a one-shot job |

### 3b. Connections

| From | To | Protocol | Direction | Purpose |
|------|----|---------|-----------|---------|
| C-1 | C-2 | HTTPS | sync | Page load + client API calls |
| C-1 | C-7 | HTTPS | sync | Clerk widget on `/login` (OAuth + magic-link) |
| C-2 | C-7 | HTTPS | sync | Verify Clerk session JWT in middleware |
| C-2 | C-3 | HTTPS | sync | BFF passthrough — forward `Authorization: Bearer <jwt>` to FastAPI |
| C-3 | C-7 | HTTPS | sync | JWT verification on every authenticated request |
| C-3 | C-4 | TCP/SSL (psycopg) | sync | All persistent reads/writes |
| C-3 | C-5 | HTTPS (Upstash REST) | sync | Rate-limit increments, circuit breaker check, cache get/set |
| C-3 | C-6 | HTTPS | sync | Search queries; periodic catalog re-sync |
| C-3 | C-8/C-9/C-10 | HTTPS (streaming) | sync | LLM completions; SSE streamed back through C-2 to C-1 |
| C-7 | C-3 | HTTPS webhook | async | `user.created` event mirrors the user_id into Postgres |
| C-11 | C-4 | One-shot job | manual / on-deploy | Seeds tools + taxonomy on each deploy |

### 3.5. Per-component rationale

| Component ID | Why this is a distinct component | Failure mode if it didn't exist |
|--------------|----------------------------------|----------------------------------|
| C-2 (Next.js server) | Acts as the auth gate (middleware) and BFF; keeps the FastAPI backend free of UI concerns and lets us deploy frontend changes independently. | Either we'd push auth verification into the browser (insecure) or merge UI + business logic into one service (slow CI, coupled deploys). |
| C-3 (FastAPI backend) | Centralizes business logic and LLM orchestration; lets us swap the frontend without re-implementing the recommender. | Forced to put scoring logic in Next.js Route Handlers — couples our recommender to vendor lock-in (Vercel). |
| C-5 (Redis) | Cross-instance state for rate-limiting and the $-cap circuit breaker. | Per-instance counters drift; circuit breaker can't enforce a true daily budget. |
| C-6 (Typesense) | Separate service for typeahead / fuzzy search; independent scaling and zero query-impact on Postgres. | Search latency would spike Postgres CPU during traffic bursts, hurting recommendation latency (NFR-2). |
| C-7 (Clerk) | Outsources the riskiest, most-regulated surface (auth) to a specialist. | We'd be implementing magic-link, OAuth, session rotation, and account recovery ourselves — months of work, more attack surface. |
| C-11 (Catalog seed JSON) | Editorial changes ship via PR review, not DB migrations; readable in Git. | Every catalog edit needs a migration or admin UI; v1 doesn't justify either. |

## 4. Service boundaries

| Service | Owns these capabilities | Why this is a separate service (not a module) |
|---|---|---|
| Next.js (Vercel) | UI rendering, auth middleware, BFF forwarding | Different deploy cadence from the backend; CDN-fronted; auth verification needs to happen at the edge |
| FastAPI (Render) | Onboarding, profiles, recommender, catalog read API, reviews, bookmarks, news, assistant orchestration | Single backend service is appropriate at v1 — splitting now would be premature; we'll watch for hot modules and split if needed |
| Typesense (Render) | Search index | Independent scaling; isolation of query CPU; separate ops surface (re-index without redeploying API) |
| Postgres (Supabase) | Persistent state | Single database is fine at v1; no shard/replica until traffic warrants |
| Redis (Upstash) | Rate-limit counters; circuit breaker; cache | Cross-instance ephemeral state |

We deliberately do **not** split the FastAPI backend into per-feature microservices (e.g., separate "reviews-service" or "assistant-service"). At v1 traffic the operational tax is not worth it; the modular boundaries inside the codebase (`/recommender`, `/assistant`, `/reviews`, `/profiles`, `/auth`) are sufficient and let us extract a service later if any one becomes the bottleneck.

## 5. Data flows (with example flows)

### 5a. Flow: First-time login → onboarding → dashboard

1. User opens `/`, clicks "Get started" → browser navigates to `/login`.
2. Next.js renders the page with Clerk's `<SignIn>` widget. User picks Google OAuth.
3. Clerk completes OAuth, sets a session cookie on our domain, redirects to `/onboarding`.
4. Next.js middleware reads the Clerk session, verifies it. Calls FastAPI `GET /api/profiles/me` with the Clerk JWT.
5. FastAPI verifies the JWT against Clerk's JWKS, looks up `users.user_id`. If not found, creates the row (the Clerk webhook may have already done this — idempotent).
6. `/api/profiles/me` returns 404 (no profile yet). Next.js renders `/onboarding/step-1`.
7. User picks Department → Role → Tasks → Priorities. Each step PATCHes `/api/profiles/me` with partial state. Final step posts complete profile.
8. FastAPI writes the `profiles` row. Returns the freshly computed top-6 recommendations.
9. Next.js routes the user to `/dashboard`. Dashboard SSR calls `/api/recommendations?limit=6` — FastAPI hits the per-user cache in Redis (cold first time), runs the scoring formula over `tools` rows that have any role overlap, drops sub-0.15 scores, returns 6 with rationale strings.

### 5b. Flow: Returning user → dashboard

1. User opens `/dashboard` directly. Clerk session is still valid.
2. Next.js middleware passes; SSR call to FastAPI `/api/recommendations?limit=6`.
3. FastAPI checks Redis: cache hit (TTL 5min) → return cached scored list. Cache miss → recompute (sub-100ms), set in Redis, return.

### 5c. Flow: AI assistant question

1. User opens the assistant panel anywhere in the app, types "Which AI is best for sprint planning?".
2. Frontend opens an SSE connection to `POST /api/assistant`.
3. FastAPI:
   - Verifies session.
   - Increments per-user rate-limit counter in Redis (NFR-7). If over limit, return 429 immediately.
   - Checks the daily LLM $-cap counter in Redis (NFR-14). If tripped, return a graceful fallback (top-3 deterministic recommender results + "AI assistant resting until tomorrow").
   - Calls Anthropic Claude with a system prompt that includes the user's Profile + the catalog summary. On exception, falls back to OpenAI, then Gemini.
   - Streams tokens back via SSE; in parallel, increments the daily $-counter by an estimated cost-per-token.
4. Frontend renders the streamed response with mentions linked to `/tools/{slug}`.

### 5d. Flow: Search typeahead

1. User types in the global search bar.
2. Frontend debounces (150ms), calls `GET /api/search?q=<query>` (auth-gated).
3. FastAPI proxies to Typesense `/collections/tools/documents/search` with the query + filters (free/paid, category, score thresholds).
4. Typesense returns ranked hits in <50ms; FastAPI maps to the slim DTO and returns. Frontend renders inline suggestions.

## 6. Database design (high-level)

- **Primary store:** Postgres 15 (Supabase managed)
- **Secondary stores / caches:** Redis (Upstash) for rate counters, $-cap, recommendation cache
- **Read replicas / analytics:** None at v1 (Supabase free tier doesn't include read replicas; not needed at our scale)

### 6a. Entities & relationships

| Entity | Owner service | Key fields | Relationships |
|---|---|---|---|
| `users` | FastAPI | `user_id` (PK, mirrors Clerk ID), `email`, `created_at`, `deleted_at` (nullable, GDPR) | 1–0..1 with `profiles`; 1–N with `bookmarks`, `reviews`, `assistant_sessions` |
| `profiles` | FastAPI | `user_id` (PK/FK), `department`, `role`, `tasks` (text[]), `priorities` (text[]), `updated_at` | 1–1 with `users` |
| `tools` | FastAPI (seeded from `data/tools.json`) | `slug` (PK), `name`, `category`, `description`, `pros[]`, `cons[]`, `pricing` (jsonb), `free_tier` (bool), `roles[]`, `tasks[]`, `priorities[]`, `score_trust` (int 0–100), `score_productivity`, `score_ease`, `alternatives[]` (slug refs), `website_url`, `updated_at` | N–N with `roles`, `tasks`; 1–N with `reviews`, `bookmarks` |
| `taxonomy` | FastAPI (seeded) | `kind` (department/role/task/priority), `key`, `label`, `parent_key` (nullable, for role→department) | self-referential |
| `reviews` | FastAPI | `id` (PK), `user_id` (FK), `tool_slug` (FK), `stars` (1–5), `text`, `productivity_gain_hours` (nullable), `created_at`, `hidden` (bool, moderation) | N–1 with `users`, `tools` |
| `bookmarks` | FastAPI | `user_id` (FK), `tool_slug` (FK), `created_at` | composite PK |
| `news_items` | FastAPI (seeded; later via cron) | `id` (PK), `title`, `summary`, `launched_date`, `source_url`, `useful_label` (bool), `created_at` | — |
| `assistant_sessions` | FastAPI | `id` (PK), `user_id` (FK), `created_at`, `last_message_at`, `total_tokens` | 1–N with `assistant_messages` |
| `assistant_messages` | FastAPI | `id` (PK), `session_id` (FK), `role` (user/assistant/system), `content`, `tokens`, `created_at` | N–1 with `assistant_sessions` |
| `audit_log` | FastAPI | `id` (PK), `user_id` (FK, nullable), `event` (login/profile_update/account_delete/...), `meta` (jsonb), `created_at` | — |

### 6b. Indexes / partitioning

- `tools` GIN indexes on `roles`, `tasks`, `priorities` array columns (drives the recommender pre-filter).
- `tools` btree on `(score_trust DESC)` for collection sorts.
- `reviews` btree on `(tool_slug, created_at DESC)`.
- `bookmarks` PK already covers lookups.
- `assistant_messages` btree on `(session_id, created_at)`.
- No partitioning at v1 — table sizes well under the threshold.

### 6c. Retention / archival

- `assistant_messages` retained 90 days, then deleted by a daily job.
- `audit_log` retained 365 days.
- `users.deleted_at` set on account deletion; a daily job hard-deletes rows older than 30 days from `users` and cascades.

## 7. Hosting & infrastructure

- **Cloud provider:** Multi-vendor (Vercel + Render + Supabase + Upstash + Clerk) — see Tech stack.
- **Region(s):** US-East-1 / IAD (Render, Supabase, Upstash all default there). Vercel edge is global. Single region at v1.
- **Compute:** Vercel serverless (frontend); Render web service (FastAPI, single Standard plan instance to start, autoscaling off); Render private service (Typesense, single instance, persistent disk).
- **Storage:** Supabase Postgres (free tier 500MB at v1; upgrade to $25/mo Pro before public launch).
- **Edge / CDN:** Vercel's built-in edge cache for static assets. No CDN in front of the API.
- **Networking:** All public HTTPS. No VPC at v1. Render private services aren't public.
- **Environments:** `dev` (local), `staging` (Vercel preview deploys + Render preview env), `prod` (Vercel prod + Render prod, Supabase prod project, Upstash prod DB, Clerk prod tenant).
- **Per-env config strategy:** Env vars in each vendor's dashboard. Secrets never committed.

### 7a. Hosting topology

| Component | Where it runs | Scaling strategy |
|---|---|---|
| C-2 Next.js | Vercel | Auto-scaling serverless |
| C-3 FastAPI | Render Standard ($7/mo) | Vertical scale at v1; horizontal when CPU > 70% sustained |
| C-4 Postgres | Supabase free → Pro | Vertical only at v1 |
| C-5 Redis | Upstash REST (serverless) | Auto |
| C-6 Typesense | Render with persistent disk | Vertical; rebuilds index from Postgres on disk loss |
| C-7 Clerk | Clerk's infra | N/A |
| C-8/9/10 LLMs | Vendor | N/A |

## 8. Auth & security

- **AuthN:** Clerk-managed. The user authenticates via Clerk's hosted widgets (OAuth + magic-link). Clerk issues a session cookie on our domain and a JWT for API calls. Our Next.js middleware (`@clerk/nextjs`) reads the cookie. The FastAPI backend verifies the JWT against Clerk's published JWKS on every request.
- **AuthZ:** Per BR-11 — only `/`, `/login`, `/about`, `/privacy`, `/terms` are public. All other routes require a valid session. There's a single role at v1 (regular user); future admin routes will gate on a Clerk metadata flag.
- **Secrets management:** Each vendor's dashboard (Vercel env vars, Render env vars, Supabase project secrets, Clerk dashboard, Upstash dashboard). Local development uses `.env.local` files (gitignored) with `.env.example` checked in.
- **PII handling:** Email is the only PII collected directly (via Clerk). Profile data (department/role/tasks/priorities) is low-sensitivity. All persisted in Postgres at rest (Supabase encrypts at rest by default), TLS in transit. Account deletion endpoint cascades through every user-owned table.
- **Threat model summary:** OWASP Top 10 baseline. Specific mitigations: (1) CSRF — Clerk + SameSite=Lax cookies; (2) XSS — Next.js + React escaping by default, CSP header; (3) SQLi — SQLAlchemy parameterized queries; (4) IDOR — every endpoint scopes by `user_id` from the JWT, not from request input; (5) brute force on login — Clerk's built-in throttling + our own 5/min/IP per NFR-15; (6) LLM prompt injection — system prompt locks the assistant to "tool recommendation" scope and refuses other instructions.

## 9. Observability & ops

- **Logs:** Structured JSON to stdout from FastAPI (Render captures + 7-day retention on free tier; ship to a log aggregator post-launch).
- **Metrics:** Vercel Analytics for frontend RUM. Backend exposes `/healthz` and `/metrics` (basic counters: request_count, request_latency_ms, recommender_runs, assistant_calls, $-spent_today).
- **Traces:** None at v1.
- **Alerting:** Sentry for errors (free tier). Render's built-in service-down alerts. Upstash dashboard alarms on Redis quota.
- **On-call:** Cowork 3P (solo founder).

## 10. Migrations & versioning

- **DB migration tooling:** Alembic (SQLAlchemy native). Migrations checked into the backend repo under `code/backend/migrations/`.
- **API versioning strategy:** Path-prefixed (`/api/v1/...`). v2 endpoints can be added side-by-side. We will not break v1 within a major release.
- **Backwards compatibility policy:** Catalog schema (`tools.json`, `taxonomy.json`) is additive within v1 — no key removed without a deprecation note in the BRS Future-updates backlog.

## 11. Backup, retention, DR

- **Backups:** Supabase daily PITR backups (free tier 7 days, Pro 14). Catalog seeds are in Git (auto-restorable). Typesense rebuilds from Postgres on disk loss (no separate backup needed).
- **RTO / RPO targets:** RTO 4h, RPO 24h at v1. Aligns with NFR-5 (99.5% monthly uptime).
- **DR plan:** If Supabase region down — read-only mode (cached recommendations) until restore. If Render down — Vercel renders a static "back shortly" page. If Clerk down — we cannot accept new logins; existing sessions still valid for their TTL.

## 12. Open items

- [ ] **CONTENT-MOD-01** — Manual review queue for community reviews (BR-9 auto-rejects spam patterns; we still need a UI to surface borderline reviews). → 04a Design
- [ ] **OBS-01** — Log aggregator selection post-launch (Better Stack vs. Axiom). → Post-launch
- [ ] **CACHE-INVAL-01** — When tools.json changes, all recommendation caches in Redis must flush. Design: version the cache keys with a deploy-id. → Implementation detail in Phase 5

## 13. Development tool & role assignment

| Layer | Implementer tool | Reviewer tool | Test-writer tool | Output folder | Integration contract |
|---|---|---|---|---|---|
| Backend (FastAPI, recommender, assistant orchestration) | `claude-code` | `(inherit)` | `(inherit)` | `code/backend/` | Owns the project structure; integrates frontend output via INTEGRATION.md |
| Frontend (Next.js + Tailwind + shadcn) | `claude-code` | `(inherit)` | `(inherit)` | `code/frontend/<feature>/` | Produces code + `INTEGRATION.md` per feature |
| Mobile | `tbd` | `(inherit)` | `(inherit)` | n/a | Out of scope at v1 (responsive web only) |

### 13a. Integration contract

**Frontend tool consumes:**
- `project-docs/_briefs/<story-id>-frontend.md`
- `designs/<SC-XXX>/` — Figma exports per screen

**Frontend tool produces:**
- Code in `code/frontend/<feature-slug>/`
- `code/frontend/<feature-slug>/INTEGRATION.md`

**Backend tool consumes:**
- The frontend's `INTEGRATION.md`
- Per-task briefs at `project-docs/_briefs/<task-id>.md`

### 13b. Default brief mode

- **Strict (default):** `/dev-start` refuses unless every linked screen has designs in `designs/`
- **Rolling (opt-in):** `/dev-start --rolling`

## 14. Decision log

| # | Date | Decision | Rationale | Alternatives considered | Decided by |
|---|------|----------|-----------|--------------------------|------------|
| D-1 | 2026-06-09 | Auth provider = Clerk (resolves AUTH-01) | Fastest path to OAuth + magic-link with Next.js; free tier 10k MAU; we mirror user_id into Postgres so we're not locked in | Auth0, Supabase Auth, Firebase Auth | Cowork 3P |
| D-2 | 2026-06-09 | Search = Typesense self-hosted on Render (resolves SEARCH-01) | Sub-50ms typeahead, free, OSS, single binary; Algolia not justified at v1 traffic | Algolia, Postgres FTS only | Cowork 3P |
| D-3 | 2026-06-09 | Hosting = Vercel + Render + Supabase + Upstash | Cheapest credible split; each vendor's free/hobby tier covers v1 | Fly.io single-vendor; Vercel-only with serverless + Vercel Postgres | Cowork 3P |
| D-4 | 2026-06-09 | LLM daily $-cap = $5/day with circuit breaker (resolves COST-01) | ~150 assistant calls/day; tripped state degrades to deterministic recommender with caches | $1/day (too tight for early traffic); $20/day (premature) | Cowork 3P |
| D-5 | 2026-06-09 | Catalog source of truth = JSON files in repo, seeded into Postgres on deploy | Editorial changes ship via PR; no admin UI needed at v1 | DB-only with admin UI; CMS (Sanity, Contentful) | Cowork 3P |
| D-6 | 2026-06-09 | Single FastAPI backend service (no microservices at v1) | Operational tax of microservices isn't justified at v1 traffic; module boundaries inside the codebase suffice | Per-feature microservices | Cowork 3P |
| D-7 | 2026-06-09 | Recommender = deterministic scoring formula, no ML | Sub-100ms latency, fully explainable per FR-8; ML over ~40 tools is overkill | LightGBM ranker; collaborative filtering | Cowork 3P |
| D-8 | 2026-06-09 | Per-user recommendation cache in Redis (TTL 5min) | Smooths repeat dashboard hits, falls within NFR-2 budget | No cache; longer TTL | Cowork 3P |

---


## Revision history

| # | Date | Triggered by | Scope of change | Re-frozen by |
|---|------|---------------|------------------|---------------|
| v1 | (initial freeze date) | Initial | (initial freeze) | (filled at first /X-freeze) |
| v2 | 2026-06-09 | Direct revision | (initial) | Cowork 3P |

## Sign-off

- **Reviewer:** Cowork 3P
- **Role:** Architect / Tech lead
- **Timestamp:** 2026-06-09T17:57:36Z
- **Status:** ✅ Frozen
- **Notes:** v1 architecture: Clerk auth (D-1), Typesense search (D-2), Vercel+Render+Supabase+Upstash hosting (D-3), $5/day LLM cap (D-4), deterministic recommender (D-7), 8 decisions logged. AUTH-01, SEARCH-01, COST-01 all resolved.

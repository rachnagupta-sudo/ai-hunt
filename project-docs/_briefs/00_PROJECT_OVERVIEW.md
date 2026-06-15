# Project overview — Which AI Tool Is Actually Worth Using For My Work?

> **Read this once at the start of your dev session.** Then `INDEX.md` to find the next task, then `<task-id>.md` for the task itself.

| | |
|---|---|
| **Project** | Which AI Tool Is Actually Worth Using For My Work? |
| **ID** | `ai-hunt` |
| **Lead** | Cowork 3P |
| **Type** | greenfield |
| **Generated** | 2026-06-11T11:20:42Z |

---

## What we're building

**AI Editorial** (project ID `ai-hunt`) is a personalized AI-tool discovery platform. Working professionals (developers, PMs, marketers, designers, founders, students) currently waste hours testing AI tools they find in generic directories. AI Editorial flips the model: a 4-step onboarding captures the user's department, role, daily tasks, and priorities, and the platform returns a ranked, scored list of AI tools genuinely worth their time — each with an honest trust score, productivity impact, ease-of-use rating, and a one-line "why this is for you" rationale. v1 ships with a hand-curated catalog (~40 tools), a transparent recommendation engine, side-by-side comparison, themed collections, an AI assistant, community reviews, and bookmarks. The product's USP is honest, role-specific recommendations — not another directory. The brand voice is editorial: data-dense, restrained, journalistic. (Brand name updated under CR-002.)

## Top business objectives

| # | Objective | Success metric | Priority |
|---|---|---|---|
| 1 | Replace generic AI directories as the default starting point for "which AI tool should I use?" | ≥40% of authenticated users return within 7 days; ≥60% complete onboarding | P0 |
| 2 | Recommend only tools genuinely worth using — no listicle padding | ≤5% of recommended tools generate "low value" community downvotes; mean Trust Score of recommended tools ≥70 | P0 |
| 3 | Save users measurable time evaluating tools | Self-reported "saved hours/week" mean ≥3 in post-onboarding survey | P1 |
| 4 | Establish trust through transparent scoring | ≥30% of users open the "Why recommended?" rationale on at least one tool per session | P1 |
| 5 | Build an honest community signal layer | ≥10% of returning users leave a review or upvote within 30 days of v1 launch | P2 |

## Tech stack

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

## System topology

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

## Auth & security (one-paragraph summary)

- **AuthN:** Clerk-managed. The user authenticates via Clerk's hosted widgets (OAuth + magic-link). Clerk issues a session cookie on our domain and a JWT for API calls. Our Next.js middleware (`@clerk/nextjs`) reads the cookie. The FastAPI backend verifies the JWT against Clerk's published JWKS on every request.
- **AuthZ:** Per BR-11 — only `/`, `/login`, `/about`, `/privacy`, `/terms` are public. All other routes require a valid session. There's a single role at v1 (regular user); future admin routes will gate on a Clerk metadata flag.
- **Secrets management:** Each vendor's dashboard (Vercel env vars, Render env vars, Supabase project secrets, Clerk dashboard, Upstash dashboard). Local development uses `.env.local` files (gitignored) with `.env.example` checked in.
- **PII handling:** Email is the only PII collected directly (via Clerk). Profile data (department/role/tasks/priorities) is low-sensitivity. All persisted in Postgres at rest (Supabase encrypts at rest by default), TLS in transit. Account deletion endpoint cascades through every user-owned table.
- **Threat model summary:** OWASP Top 10 baseline. Specific mitigations: (1) CSRF — Clerk + SameSite=Lax cookies; (2) XSS — Next.js + React escaping by default, CSP header; (3) SQLi — SQLAlchemy parameterized queries; (4) IDOR — every endpoint scopes by `user_id` from the JWT, not from request input; (5) brute force on login — Clerk's built-in throttling + our own 5/min/IP per NFR-15; (6) LLM prompt injection — system prompt locks the assistant to "tool recommendation" scope and refuses other instructions.

## Data model overview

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

## Hosting / infrastructure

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

## Folder map

```
code/
├── backend/      ← claude-code territory
├── frontend/     ← claude-code territory
└── runbooks/     ← ops + admin

project-docs/
├── _briefs/      ← what you're reading
├── _readable/    ← human PDFs / HTML / Excel
├── _status/      ← machine-readable status (don't edit by hand)
├── 00_kb.md … 08_release.md
└── fix-packets/  ← grouped failures during testing
```

## Conventions you must follow

- **PR title:** `[E##-Th##-S##-T##] <verb> <object>` (e.g., `[E01-Th01-S01-T02] Wire signup form to API`)
- **Branch name:** `task/E##-Th##-S##-T##-<slug>`
- **Test marker:** `@pytest.mark.tc("TC-XXX")` (pytest) or `test('TC-XXX <title>', …)` (jest)
- **After merge:** run `/task-complete <id> --pr "#NN"` (or `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_complete.py …`)

## Definition of Done (universal)

A task is done iff:
- All linked test cases pass
- PR reviewed by at least one human
- Acceptance criteria from the parent Story checked off
- No new `[OPEN]` items introduced without owner + ETA
- Documentation updated (inline comments + relevant `.md`)
- No new lint / type-check warnings

## Workflow

1. Read this file once.
2. Read `INDEX.md` to find the next eligible task (lowest unmet-deps).
3. Read `_briefs/<task-id>.md` for that task's full self-contained brief.
4. Implement → write tests → open PR with the conventions above.
5. After merge: run `/task-complete <id> --pr "#NN"`.
6. Loop.

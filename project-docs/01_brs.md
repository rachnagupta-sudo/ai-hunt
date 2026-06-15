---
schema_version: "0.4"
---

# 01 — Business Requirements Specification (BRS)

> **Phase 1.** Translate the business need into a structured, unambiguous requirements document. After this is frozen, the work **forks** into Design Thread (`02a`) and Build Thread (`02b`) — both run in parallel.
>
> **Project:** Which AI Tool Is Actually Worth Using For My Work? · **ID:** `ai-hunt` · **Lead:** Cowork 3P

---

## 1. Executive summary

**AI Editorial** (project ID `ai-hunt`) is a personalized AI-tool discovery platform. Working professionals (developers, PMs, marketers, designers, founders, students) currently waste hours testing AI tools they find in generic directories. AI Editorial flips the model: a 4-step onboarding captures the user's department, role, daily tasks, and priorities, and the platform returns a ranked, scored list of AI tools genuinely worth their time — each with an honest trust score, productivity impact, ease-of-use rating, and a one-line "why this is for you" rationale. v1 ships with a hand-curated catalog (~40 tools), a transparent recommendation engine, side-by-side comparison, themed collections, an AI assistant, community reviews, and bookmarks. The product's USP is honest, role-specific recommendations — not another directory. The brand voice is editorial: data-dense, restrained, journalistic. (Brand name updated under CR-002.)

## 2. Business objectives

| # | Objective | Success metric | Priority |
|---|---|---|---|
| 1 | Replace generic AI directories as the default starting point for "which AI tool should I use?" | ≥40% of authenticated users return within 7 days; ≥60% complete onboarding | P0 |
| 2 | Recommend only tools genuinely worth using — no listicle padding | ≤5% of recommended tools generate "low value" community downvotes; mean Trust Score of recommended tools ≥70 | P0 |
| 3 | Save users measurable time evaluating tools | Self-reported "saved hours/week" mean ≥3 in post-onboarding survey | P1 |
| 4 | Establish trust through transparent scoring | ≥30% of users open the "Why recommended?" rationale on at least one tool per session | P1 |
| 5 | Build an honest community signal layer | ≥10% of returning users leave a review or upvote within 30 days of v1 launch | P2 |

## 3. Stakeholders & user personas

### 3a. Stakeholders
| Name / role | Org function | Interest in this project |
|---|---|---|
| Cowork 3P | Founder / Lead / PM / Designer | Owns the product end-to-end |
| End users | Working professionals + students | Honest tool recommendations |
| Tool vendors (indirect) | Anthropic, OpenAI, Cursor, Notion, etc. | Discovery surface; no paid placement in v1 |

### 3b. User personas
| Persona | Who they are | What they need from this product | Frequency of use |
|---|---|---|---|
| **Frontend Developer ("Priya")** | Builds React UIs at a series-B startup. Already uses ChatGPT and Cursor occasionally. | Which AI coding tool is actually fastest at her stack; honest verdict on Cursor vs Copilot. | 1–2× / week, then sporadic |
| **Project Manager ("Rohan")** | PM at a mid-size SaaS. Lives in Notion and Jira. | Tools that absorb meeting notes, automate status updates, plan sprints. | Weekly, plus when onboarding new tools |
| **Performance Marketer ("Lakshmi")** | Runs paid social + SEO at a D2C brand. | Tools for ad-copy generation, keyword research, creative variants. | 2–3× / week |
| **Founder ("Sam")** | Solo / 2-person early-stage startup. | The minimum viable AI stack for shipping a product fast. | Heavy in first month, sporadic later |
| **Student ("Riya")** | Final-year CS undergrad. | Free / cheap tools for coding, studying, writing. Avoid paid traps. | 2–3× / week during projects |

## 4. Scope

### 4a. In scope (V1)
- [x] 4-step onboarding flow (Department → Role → Tasks → Priorities)
- [x] Personalized "AI Tools Actually Worth Using For You" dashboard
- [x] 14 departments × multiple roles each, taxonomy locked in 02a
- [x] Curated v1 catalog of ≥40 real AI tools with full metadata
- [x] Transparent recommendation engine (role-match + task-match + priority-match + scores)
- [x] Tool detail pages (pros, cons, pricing, alternatives, scores, reviews)
- [x] Side-by-side comparison (2–4 tools)
- [x] Themed collections (Best for Startups, Best for Coding, Best Free, etc.)
- [x] AI assistant chat ("Which tool should I use for X?") backed by Anthropic/OpenAI/Gemini
- [x] Community reviews + upvotes + comments
- [x] Bookmarks / saved tools (per user)
- [x] AI news feed (curated daily updates of new useful tools)
- [x] Dark mode + responsive (mobile + desktop)
- [x] **Mandatory auth (CR-001)** — login is the first screen; sign up via email magic-link or OAuth (Google, GitHub); after login the user enters onboarding; no anonymous browsing of recommendations

### 4b. Out of scope (V1)
- [ ] Paid placement / affiliate tracking
- [ ] Vendor self-service portal (vendors submitting their own tools)
- [ ] Browser extension
- [ ] Multi-language UI (English only at v1)
- [ ] Native mobile apps (responsive web only)
- [ ] Enterprise SSO / team accounts
- [ ] Pro / paid tier
- [ ] Automated trust-score pipeline (v1 uses hand-calibrated; pipeline post-launch — see TRUST-01)

### 4c. Assumptions
- [x] Users are willing to spend ~60–90 seconds on onboarding to get personalized results
- [x] Hand-calibrated trust scores are credible enough at v1 if methodology is transparent
- [x] LLM costs at v1 traffic are bounded (we cap and rate-limit the AI assistant)
- [x] A 40-tool catalog is sufficient to demonstrate personalization across all 14 departments

## 5. Functional requirements

> Stable IDs. **Never renumber** — strike through with `~~FR-x~~` if removed.

| ID    | Title | User story | Acceptance criteria | Priority |
|-------|-------|------------|---------------------|----------|
| FR-1  | Landing page | As a first-time visitor, I want to understand the product and start, so that I'm not lost. | Given a fresh session, when I load `/`, then I see headline, value prop, social proof, and a primary "Get started" CTA leading to `/login`. (Updated under CR-001: CTA goes to login, not onboarding.) | P0 |
| FR-2  | Onboarding step 1 — Department | As a logged-in user, I want to pick what I do, so that recommendations are tied to my domain. | Given an authenticated session at `/onboarding`, when I see step 1, then I see 14 department cards (Software Development, Project Management, Marketing, Design, HR, Finance, Sales, Operations, Content Creation, Customer Support, Legal, Data Analytics, Students, Founders/Startup Teams). Selecting one advances to step 2. Unauthenticated requests to `/onboarding` redirect to `/login`. (Updated under CR-001.) | P0 |
| FR-3  | Onboarding step 2 — Role | As a user, I want to pick my specific role, so that recommendations match my actual title. | Given a department selected, when step 2 loads, then I see role options scoped to that department (e.g., Software Development → Frontend / Backend / Full Stack / DevOps / QA / AI Engineer). | P0 |
| FR-4  | Onboarding step 3 — Tasks | As a user, I want to select tasks that consume my time, so that recommended tools target real work. | Given a role selected, when step 3 loads, then I see ≥10 task chips relevant to my role and can multi-select (1–N). | P0 |
| FR-5  | Onboarding step 4 — Priorities | As a user, I want to declare what matters (save time, quality, automation, etc.), so that scoring weights match my values. | Given step 4, when shown, then I can multi-select from {Save time, Improve quality, Reduce manual work, Automation, Team collaboration, Better creativity, Faster coding, Better productivity}. Submitting writes the Profile. | P0 |
| FR-6  | Personalized dashboard | As an authenticated user finishing onboarding, I want a ranked list of tools worth my time, so that I can act immediately. | Given an authenticated session and a complete Profile, when I land on `/dashboard`, then I see ≥6 ranked tool cards, each with name, category, "Best for", "Why recommended", scores, pricing, free/paid, link. Unauthenticated → `/login`. Authenticated but no Profile → `/onboarding`. (Updated under CR-001.) | P0 |
| FR-7  | Tool detail page | As a user evaluating a tool, I want full context on one screen, so that I don't need to leave the site. | Given a tool slug, when I open `/tools/{slug}`, then I see name, category, full description, pros, cons, pricing tiers, all three scores, alternatives, screenshots, community reviews, bookmark button, external website CTA. | P0 |
| FR-8  | Why recommended | As a user, I want to know **why** a tool was recommended to me, so that I trust the system. | Given a recommendation card, when I click "Why this?", then I see a panel listing role match, task overlap, priority overlap, score contributions in plain language. | P0 |
| FR-9  | Side-by-side comparison | As a user choosing between tools, I want a comparison view, so that I can decide. | Given 2–4 tool slugs, when I open `/compare?tools=a,b,c`, then I see a table with rows for category, best-for, pricing, all three scores, pros, cons, alternatives — visually aligned. | P1 |
| FR-10 | Collections | As a logged-in user, I want curated lists, so that I can browse beyond my role-specific dashboard. | Given an authenticated session at `/collections`, when I land, then I see ≥8 collections (Best for Startups, Best for Students, Best for Coding, Best for Content Creators, Best Free Tools, Best Premium Tools, Most Trusted, Recently Added). Each opens a list page. (Updated under CR-001 — collections are now behind auth.) | P1 |
| FR-11 | Workflow stack recommendations | As a role-tagged user, I want a suggested AI stack for my role, so that I can adopt a complete workflow. | Given a role, when I view its stack page, then I see 4–6 tools curated to work together with role-specific rationale. | P1 |
| FR-12 | AI assistant chat | As a user with a specific question, I want to ask an AI assistant, so that I get a tailored answer. | Given the assistant panel, when I ask "Which AI helps with X?", then it responds within ≤6s with relevant tool slugs from our catalog and rationale. Streaming response. Rate-limited per user/IP. | P1 |
| FR-13 | Community reviews | As a returning user, I want to leave a review, upvote, and comment, so that the community signal stays honest. | Given an authenticated user on a tool page, when I write a review (1–5 stars + text + productivity-gain field), then it's saved, displayed, and counted toward Community Trust Score. | P1 |
| FR-14 | Bookmarks | As a user evaluating tools over multiple sessions, I want to save tools, so that I can return to them. | Given an authenticated user, when I click bookmark on any tool, then it's added to `/bookmarks` and persists across sessions. | P1 |
| FR-15 | AI news feed | As a power user, I want a daily feed of newly launched useful tools, so that I stay current without doomscrolling Twitter. | Given `/news`, when I load it, then I see a reverse-chronological list of items with title, summary, launched-date, source link, and a "useful?" gate label. | P2 |
| FR-16 | Search & smart filters | As a logged-in user, I want typeahead search and filters (category, free/paid, score thresholds), so that I can navigate beyond my role recommendations. | Given an authenticated session and the global search bar, when I type, then I get sub-200ms typeahead results. Filters compose on dashboard and collections pages. (Updated under CR-001 — search behind auth.) | P1 |
| FR-17 | Tool taxonomy admin | As the lead, I want to maintain the catalog/taxonomy in a structured file, so that updates ship without DB migrations. | Given `data/tools.json` and `data/taxonomy.json`, when I update them and run a seed script, then the catalog reflects the changes. | P0 |
| FR-18 | Dark mode | As a user, I want light/dark theming with system preference, so that the UI matches my environment. | Given any page, when I toggle the theme switcher (or change OS preference), then the UI rerenders without flash of incorrect theme. | P1 |
| FR-19 | Responsive design | As a mobile user, I want full functionality on my phone, so that I can browse anywhere. | Given a viewport ≥320px, when I use the site, then onboarding, dashboard, tool detail, comparison, and reviews all work without horizontal scroll. | P0 |
| FR-20 | Honest "Overhyped" labeling | As a user, I want to know when public hype outpaces real-world value, so that I'm not misled. | Given a tool whose Trust Score < 60 but visibility (mentions/PH score) is in top decile, when I view it, then it shows an "Overhyped" badge with editorial note. | P2 |
| FR-21 | Sign up / log in (CR-001) | As a first-time visitor, I want to create an account or log in, so that I can use the product. | Given `/login`, when I see the screen, then I can: (a) sign in with Google OAuth, (b) sign in with GitHub OAuth, (c) request an email magic-link. On success I land at `/onboarding` (no Profile yet) or `/dashboard` (Profile exists). | P0 |
| FR-22 | Session management (CR-001) | As a logged-in user, I want my session to persist across visits, so that I don't have to log in every time. | Given a successful login, when the session is created, then it lasts 30 days (rolling) via secure HttpOnly cookie. "Log out" clears the session and returns to `/`. | P0 |
| FR-23 | Account & profile management (CR-001) | As a user, I want to view, edit, and delete my account, so that I'm in control of my data. | Given an authenticated user at `/account`, when I view it, then I can: edit my Profile (department/role/tasks/priorities — re-rank, no re-onboarding per BR-10), see my email, log out, and request account deletion. Deletion completes within 30 days and clears all PII. | P0 |

## 6. Non-functional requirements

| ID     | Category | Requirement | Target | Priority |
|--------|----------|-------------|--------|----------|
| NFR-1  | Performance | Page load (consumer broadband) | p95 < 2s | P0 |
| NFR-2  | Performance | Recommendation API latency | p95 < 600ms | P0 |
| NFR-3  | Performance | Search typeahead | p95 < 200ms | P1 |
| NFR-4  | Performance | AI assistant response (streaming) | First token < 1.5s, total p95 < 6s | P1 |
| NFR-5  | Availability | Uptime | 99.5% monthly | P0 |
| NFR-6  | Security | All traffic over HTTPS, CSP enforced, OWASP Top 10 baseline | No P0/P1 OWASP issues at launch | P0 |
| NFR-7  | Security | Rate-limit AI assistant + reviews + auth | ≤30 assistant msgs/user/hour; ≤5 reviews/user/hour | P0 |
| NFR-8  | Privacy | GDPR baseline — minimal data, deletion endpoint, cookie consent | Account deletion clears all PII within 7d | P0 |
| NFR-9  | Compliance | No payment data handled in v1 | Verify in security review | P0 |
| NFR-10 | Accessibility | WCAG 2.1 AA on all primary flows | Onboarding, dashboard, tool detail pass automated + manual audit | P1 |
| NFR-11 | SEO | Tool detail and collection pages indexable with rich metadata | All have OpenGraph + JSON-LD; sitemap published | P1 |
| NFR-12 | Internationalization | UI strings extracted; English-only at v1 but no hardcoded copy | All strings in i18n catalog at launch | P2 |
| NFR-13 | Observability | Structured logging + error tracking + basic metrics | Error rate dashboard live before launch | P1 |
| NFR-14 | Cost | LLM spend cap | $X/day hard cap with circuit breaker (X TBD in 02b) | P1 |
| NFR-15 | Security (CR-001) | Auth provider hardening — magic-link expiry, OAuth state/PKCE, session rotation on auth events, login-attempt rate limit | Magic-link ≤15min TTL; failed login ≤5/min/IP; session cookie HttpOnly+SameSite=Lax+Secure | P0 |

## 7. Business rules

| ID    | Rule | Source |
|-------|------|--------|
| BR-1  | Recommendation score = 0.40·role_match + 0.30·task_match + 0.10·priority_match + 0.20·(productivity + trust + ease)/300 | Master spec USP — must reflect real work fit, not hype |
| BR-2  | Tools with composite score below 0.15 are dropped from recommendations — never padded | "No spammy or low-value tools" mandate |
| BR-3  | Trust Score is computed from: update frequency (25%), community sentiment (Reddit/PH/X) (35%), pricing fairness (15%), real-user reviews (25%) | Trust system spec |
| BR-4  | "Overhyped" badge applied when public visibility is top decile but Trust Score < 60 | FR-20 |
| BR-5  | At v1, Trust/Productivity/Ease scores are hand-calibrated by the editorial lead per tool. Methodology + last-reviewed date are public on the tool page. | TRUST-01 deferred to post-launch automation |
| BR-6  | No paid placement in v1. No tool is ranked by anything other than the formula in BR-1. | Honesty USP |
| BR-7  | A tool may appear in at most one role's "top 6 dashboard slots" by category; further matches are surfaced under "More worth considering" | Variety / avoid 6 coding tools for a developer |
| BR-8  | A tool whose price increased >50% within 90 days has its pricing-fairness factor floored at 0.5 until reviewed | Trust scoring fairness |
| BR-9  | Reviews under 20 chars or with banned-word patterns are auto-rejected | Anti-spam |
| BR-10 | A user's Profile is editable at any time; changing it triggers a re-rank, never a re-onboarding flow | UX continuity |
| BR-11 | All recommendation, profile, bookmark, review, and assistant routes require an authenticated session. Unauthenticated → 302 to `/login?next=<path>`. The only public routes are `/`, `/login`, `/about`, `/privacy`, `/terms`. | CR-001 (auth-first model) |

## 8. Data flow (high-level)

```
┌─────────┐    onboarding    ┌──────────────┐
│ Browser │ ───────────────► │  API server  │
└────┬────┘                  └──────┬───────┘
     │                              │ writes Profile
     │  GET /recommendations        ▼
     │ ────────────────────►   ┌────────────┐
     │                         │ Postgres   │
     │  ranked tools           │ (users,    │
     │ ◄────────────────────── │  tools,    │
     │                         │  reviews,  │
     │  POST /assistant        │  bookmarks)│
     │ ────────────────────►   └─────┬──────┘
     │                               │
     │                          ┌────▼─────┐
     │                          │ LLM API  │
     │                          │ (Claude/ │
     │                          │  OpenAI/ │
     │                          │  Gemini) │
     │                          └──────────┘
     │  GET /search ──────────► Search index (Algolia / Typesense)
```

Detailed boxes-and-arrows architecture in `02b_architecture.md`.

## 9. UI requirements overview

- Aesthetic: Editorial / Linear / Stripe — minimal, premium, **data-dense**, restrained color, **serious editorial typography** (Geist Sans display, Inter body, JetBrains Mono for data). Updated under CR-002.
- **Mobile-first** — primary navigation uses a bottom tab bar (Feed · Search · Library · Profile) rather than a top-bar nav. Top app bar carries logo + avatar only. Library tab consolidates Collections + Bookmarks; News surfaces inside Feed (CR-002). Detailed IA in 02a_screens.md §2.
- Card-based information density (12px radius, 1px outline, tonal surface ladder rather than heavy shadows)
- Smart filters (category, free/paid, score thresholds, role tags) compose on the dashboard and collections
- Dark mode parity with light mode (token sheet in `designs/DESIGN_SYSTEM.md`)
- AI recommendation assistant accessible from a floating launcher on every authenticated screen
- Responsive — mobile is canonical; desktop uses Tailwind responsive utilities to extend layouts upward (CR-002 note: desktop frames are dev-time work, not separately designed at v1)
- Detailed screen list lives in `02a_screens.md`

## 10. Dependencies

- Anthropic API (Claude) — primary LLM
- OpenAI API — fallback LLM
- Google Gemini API — optional secondary fallback
- Postgres host (Supabase or Neon, decided in 02b)
- Search index (Algolia or Typesense, decided in 02b)
- Auth provider (Clerk / Auth0 / Firebase / Supabase, decided in 02b)
- Reddit / Product Hunt / X public APIs — async trust-score signal ingestion (post-launch)
- Vercel / Render / Fly for hosting (decided in 02b)

## 11. Success criteria

- [x] All P0 FRs (FR-1, 2, 3, 4, 5, 6, 7, 8, 17, 19) deployed and pass acceptance criteria
- [x] All P0 NFRs (NFR-1, 2, 5, 6, 7, 8, 9) verified in code review + measured in production
- [x] ≥40 tools curated with full metadata across all 14 departments
- [x] Onboarding completion rate ≥60% on real user traffic
- [x] At least 4 personas (Dev, PM, Marketer, Founder) return distinct, sensible top-6 dashboards in QA
- [x] AI assistant correctly references real catalog tools in ≥90% of test prompts
- [x] Mean recommended-tool Trust Score ≥70

## 12. Risks & mitigations

| # | Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|---|
| 1 | LLM costs spike under traffic | M | H | NFR-14 spend cap + assistant rate limit (NFR-7) + cache common prompts | Cowork 3P |
| 2 | Trust scores feel arbitrary; users distrust the rankings | M | H | BR-5 — publish methodology and last-reviewed date per tool | Cowork 3P |
| 3 | Catalog goes stale (tools change pricing, vendors disappear) | H | M | Quarterly editorial refresh; pricing-change detector hits BR-8 | Cowork 3P |
| 4 | Anthropic / OpenAI / Gemini API outages | M | M | Fallback chain implemented in AI layer; degraded-mode static rationales for recommendations | Cowork 3P |
| 5 | Onboarding drop-off (4 steps too long) | M | M | A/B test 3-step variant; allow "skip" with sensible defaults | Cowork 3P |
| 6 | Review spam / sockpuppets | M | M | BR-9 + auth-required reviews + rate limits + manual moderation queue | Cowork 3P |
| 7 | SEO competition from established AI directories | H | M | Lean into honest editorial as differentiator; long-tail role+task pages | Cowork 3P |
| 8 | Scope creep into vendor self-service / paid placement | M | H | Documented in §4b; revisit only post-product-market-fit | Cowork 3P |

## 13. Open items

- [x] **CATALOG-01** — Resolved: ≥40 curated tools at v1 (was [open] from KB)
- [x] **TRUST-01** — Resolved: hand-calibrated at v1, pipeline post-launch (BR-5)
- [ ] **AUTH-01** — Auth provider selection → 02b Architecture
- [ ] **SEARCH-01** — Algolia vs Typesense → 02b Architecture
- [ ] **BRAND-01** — Single brand accent color → 03a Designer Prompts
- [ ] **COST-01** — LLM daily spend cap dollar value → 02b Architecture (referenced as NFR-14 placeholder)

## 14. Future updates backlog

> Items raised during BRS authoring that are out of scope for this version but worth capturing.
>
> **Status values:** `deferred` (default) · `promoted` · `dropped` · `evergreen`
> **Type values:** `FR` · `NFR` · `BR`

| ID    | Title | Type | Rationale (wh

## Sign-off

- **Reviewer:** Cowork 3P
- **Role:** Business owner + Product Manager
- **Timestamp:** 2026-06-11T08:42:51Z
- **Status:** ✅ Frozen
- **Notes:** CR-002: §1 brand 'AI Editorial', §9 IA flipped to mobile-first bottom-tab nav (Feed/Search/Library/Profile).

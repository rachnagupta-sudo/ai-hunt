---
schema_version: "0.4"
---

# 02a — Screen Definition (Design Thread)

> **Phase 2a.** Every screen / view / surface implied by the BRS, before any design work starts. After this is frozen, `03a_designer_prompts.md` is generated.
>
> **Project:** Which AI Tool Is Actually Worth Using For My Work? · **Reads:** `01_brs.md` · **Writes:** this file

---

## 1. Platform decision (REQUIRED)

- **Web app:** Yes
- **Mobile app:** No (responsive web covers v1; native apps in §6 backlog as FU-5)
- **Native or responsive web:** Responsive web — all screens must work from 320px to 1920px
- **Tablet variant:** N/A — responsive layout absorbs tablet widths

## 2. Global navigation / IA  *(updated under CR-002 — mobile-first bottom-tab nav)*

- **Top app bar (authenticated):** AI Editorial logo (left) + Avatar menu (right). Optional small search icon expands to a sheet on tap. Sticky on scroll.
- **Bottom tab bar (authenticated, primary navigation):**
  - **Feed** → SC-007 Personalized dashboard. News (SC-013) reachable as a sub-tab inside Feed.
  - **Search** → SC-010 Search results.
  - **Library** → consolidates Collections (SC-011/012) AND Bookmarks (SC-014).
  - **Profile** → SC-015 Account & profile management.
- **Floating AI Assistant launcher:** Bottom-right, just above the tab bar. SC-017.
- **Public navigation (anonymous, on `/`):** Top bar with logo + "Sign in" link only. Hero CTA "Get started" routes to `/login`.
- **Deep-link entry points:** `/tools/{slug}`, `/compare?tools=a,b,c`, `/collections/{slug}` — all auth-gated; unauthenticated visits redirect to `/login?next=<path>` per BR-11.
- **Desktop note:** Desktop layouts extend the mobile design via Tailwind responsive utilities at dev time. The bottom tab bar may collapse into a left-side rail above 1024px (decision deferred to dev). Frames are NOT designed separately at v1 (CR-002).

## 3. Screen inventory

> Stable IDs `SC-001`–`SC-016`. Never renumber. Strike through with `~~SC-X~~` if removed.

### Screens

#### SC-001 — Landing
- **Platform:** Responsive web (public)
- **Purpose:** Communicate the value prop to first-time visitors and route them to login.
- **User role(s):** Anonymous visitor
- **Data shown:** Headline, subheadline, value-prop bullets, social proof (testimonials / counts), 3 sample-recommendation cards (static, no real auth required), footer (privacy, terms, about)
- **Primary actions:** "Get started" → `/login`; "How it works" anchor; "Sign in" link in top bar
- **States:** default
- **Navigation in:** External traffic, root URL
- **Navigation out:** `/login` (CTA), `/about`, `/privacy`, `/terms`
- **Linked FRs:** FR-1
- **Notes:** Only public screen besides legal/about. Lighthouse perf budget tighter here than authenticated pages.

#### SC-002 — Login / Sign up
- **Platform:** Responsive web (public)
- **Purpose:** Authenticate the user via Clerk hosted widget; first non-public step in the funnel.
- **User role(s):** Anonymous visitor
- **Data shown:** Clerk `<SignIn>` widget (email magic-link, Google OAuth, GitHub OAuth), brand mark, micro-copy ("we never sell your data"), link to `/privacy`
- **Primary actions:** Sign in with Google, Sign in with GitHub, Send magic link
- **States:** default / submitting / error (invalid email, OAuth cancelled) / magic-link-sent (success state with "check your inbox" message)
- **Navigation in:** SC-001 CTA, deep-link with `?next=<path>`
- **Navigation out:** SC-003 (first time, no profile yet) or SC-007 (returning user with profile)
- **Linked FRs:** FR-21, FR-22, NFR-15
- **Notes:** Clerk hosted UI; we wrap it in our brand chrome. Magic-link mail uses Clerk's templates with our branding.

#### SC-003 — Onboarding step 1 (Department)
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Capture the user's department; first step of the 4-step Profile capture.
- **User role(s):** Authenticated user without a Profile
- **Data shown:** Progress indicator (1/4), step title "What do you do?", 14 department cards (Software Development, Project Management, Marketing, Design, HR, Finance, Sales, Operations, Content Creation, Customer Support, Legal, Data Analytics, Students, Founders/Startup Teams) each with icon + label + 1-line description
- **Primary actions:** Tap a department card → advance; "Skip for now" link (kept hidden in v1)
- **States:** default / hover / selected / submitting
- **Navigation in:** SC-002 (post-login, no profile)
- **Navigation out:** SC-004 (forward), SC-002 (logout)
- **Linked FRs:** FR-2
- **Notes:** Single-select. Selection auto-advances after 200ms (lets the user feel the choice register).

#### SC-004 — Onboarding step 2 (Role)
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Capture the user's specific role inside the chosen department.
- **User role(s):** Authenticated user mid-onboarding
- **Data shown:** Progress indicator (2/4), step title "What's your role?", role chips scoped to the chosen department (e.g., for Software Development → Frontend / Backend / Full Stack / DevOps / QA / AI Engineer), "Other" with free-text input
- **Primary actions:** Pick a role → advance; "Back" → SC-003
- **States:** default / selected / submitting / "other" expanded with text input
- **Navigation in:** SC-003 forward
- **Navigation out:** SC-005 forward, SC-003 back
- **Linked FRs:** FR-3
- **Notes:** Single-select. "Other" lets us capture taxonomy gaps for editorial review.

#### SC-005 — Onboarding step 3 (Tasks)
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Capture which daily tasks consume the user's time.
- **User role(s):** Authenticated user mid-onboarding
- **Data shown:** Progress indicator (3/4), step title "What tasks consume most of your time?", multi-select chips (≥10 task chips relevant to the role: writing emails, creating presentations, coding, debugging, project planning, meeting notes, video editing, social media posts, research, data analysis, UI design, reporting, documentation), live counter "N selected"
- **Primary actions:** Toggle task chips (1–N); "Back" → SC-004; "Continue" enabled when ≥1 selected
- **States:** default / has-selection / submitting / error (zero selected)
- **Navigation in:** SC-004 forward
- **Navigation out:** SC-006 forward, SC-004 back
- **Linked FRs:** FR-4
- **Notes:** Multi-select. Show 10–15 chips per role at most; offer "Show more" if the role has more.

#### SC-006 — Onboarding step 4 (Priorities)
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Capture what the user values, used as scoring weights.
- **User role(s):** Authenticated user mid-onboarding
- **Data shown:** Progress indicator (4/4), step title "What matters most to you?", multi-select chips: Save time, Improve quality, Reduce manual work, Automation, Team collaboration, Better creativity, Faster coding, Better productivity
- **Primary actions:** Toggle priority chips (1–N); "Back" → SC-005; "See my recommendations" submit button (enabled when ≥1 selected)
- **States:** default / has-selection / submitting / error (zero selected)
- **Navigation in:** SC-005 forward
- **Navigation out:** SC-007 forward, SC-005 back
- **Linked FRs:** FR-5
- **Notes:** Submit POSTs the full Profile and triggers the first recommendation computation.

#### SC-007 — Personalized dashboard
- **Platform:** Responsive web (auth-gated)
- **Purpose:** The product's main surface — ranked tools genuinely worth the user's time.
- **User role(s):** Authenticated user with Profile
- **Data shown:** Header "AI Tools Actually Worth Using For You" + Profile summary chip ("Frontend Developer · 4 tasks · 3 priorities · Edit"), grid of ≥6 tool cards. Each card: name, category, "Best for" line, 1-line "Why this", three score bars (trust / productivity / ease), pricing/free tag, bookmark button, "Why this?" expand link, external link. Below the top 6: "More worth considering" section. Right rail (desktop): Smart filters (category, free/paid, score thresholds).
- **Primary actions:** Click a tool → SC-008; click bookmark → toggle saved; click "Why this?" → expand inline rationale; click "Edit" on profile chip → SC-015; click "Compare" on multiple cards → SC-009; type in search → SC-010 inline
- **States:** default / loading skeleton / empty (no recs above 0.15 threshold — should never happen in practice; show editorial fallback) / error
- **Navigation in:** SC-006 (first time), SC-002 (returning user), Top-bar logo, post-login redirect
- **Navigation out:** SC-008 (tool), SC-009 (compare), SC-010 (search results), SC-011 (collections), SC-013 (news), SC-014 (bookmarks), SC-015 (account)
- **Linked FRs:** FR-6, FR-7, FR-8, FR-14, FR-16, FR-18, FR-19, FR-20
- **Notes:** This is the highest-traffic auth-gated screen. Cache the recommendation payload in Redis (TTL 5min, per-user) per the architecture decision D-8.

#### SC-008 — Tool detail
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Full context on a single tool so the user can decide without leaving the site.
- **User role(s):** Authenticated user
- **Data shown:** Tool name, category, hero image / logo, full description, 3 score bars + numeric values, pricing tiers table, free/paid tag, pros (≥3 bullets), cons (≥2 bullets), "Best for" tags (roles, tasks, priorities), "Overhyped" badge if applicable, alternatives section (3–5 tools as cards), screenshots (1–3), community reviews list, "Add review" CTA, bookmark button, primary external CTA "Visit website"
- **Primary actions:** Bookmark; Add review (SC-016 modal); View alternative (→ SC-008 for that slug); Visit website (external); Compare with another tool (CTA opens picker → SC-009)
- **States:** default / loading / not-found (slug doesn't exist) / unbookmarked / bookmarked / review-submitting
- **Navigation in:** SC-007 card click, SC-009 row link, SC-010 search result, SC-011 collection card, SC-013 news item link, SC-014 saved tool
- **Navigation out:** External tool website (new tab); SC-008 of an alternative; SC-009 (compare); SC-016 (review modal)
- **Linked FRs:** FR-7, FR-8, FR-13, FR-14, FR-20
- **Notes:** SEO-friendly URL `/tools/{slug}`. JSON-LD schema for SoftwareApplication.

#### SC-009 — Side-by-side comparison
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Decide between 2–4 tools at a glance.
- **User role(s):** Authenticated user
- **Data shown:** Header with the comparison set; a table with rows: category, best-for, pricing (tier list), trust / productivity / ease scores (visualized as bars), pros, cons, alternatives, "Add to bookmarks" per column. Sticky first column on mobile.
- **Primary actions:** Add tool to comparison (max 4); Remove tool; Bookmark a column; Click tool name → SC-008
- **States:** default (2–4 tools) / minimum-not-met (only 1 tool — show a picker) / max-reached (4 tools — picker disabled) / loading / error
- **Navigation in:** SC-007 (multi-select compare), SC-008 (Compare CTA), `/compare?tools=a,b,c` deep link
- **Navigation out:** SC-008 (column header click)
- **Linked FRs:** FR-9
- **Notes:** Mobile collapses table to a swipeable card stack; desktop shows full table.

#### SC-010 — Search results
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Find tools by name, category, or keyword across the entire catalog (not just the user's recommendations).
- **User role(s):** Authenticated user
- **Data shown:** Query echo, total result count, applied filters (category, free/paid, score thresholds), result cards (similar to SC-007 but without "Why this" since this isn't profile-personalized)
- **Primary actions:** Refine query (typeahead from top bar); apply/remove filters; click result → SC-008; bookmark from result; "Compare these" CTA
- **States:** typing (debounced) / results / no-results / error
- **Navigation in:** Global search bar (any auth-gated screen); SC-007 right-rail filters
- **Navigation out:** SC-008
- **Linked FRs:** FR-16
- **Notes:** Backed by Typesense (architecture D-2). Sub-200ms typeahead per NFR-3.

#### SC-011 — Collections index
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Browse curated, themed lists beyond the user's role-specific dashboard.
- **User role(s):** Authenticated user
- **Data shown:** Grid of ≥8 collection cards: Best for Startups, Best for Students, Best for Coding, Best for Content Creators, Best Free Tools, Best Premium Tools, Most Trusted, Recently Added. Each card: collection name, hero image, 3 sample tool logos, count.
- **Primary actions:** Click a collection → SC-012
- **States:** default / loading
- **Navigation in:** Top-bar Collections link
- **Navigation out:** SC-012 for a specific collection
- **Linked FRs:** FR-10
- **Notes:** Collection list is editorially maintained in `data/collections.json`.

#### SC-012 — Collection detail
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Show a curated set of tools belonging to one collection.
- **User role(s):** Authenticated user
- **Data shown:** Collection title + editorial intro paragraph, tool cards (same shape as SC-007), filter chips scoped to this collection
- **Primary actions:** Click a tool → SC-008; bookmark; compare; filter
- **States:** default / loading / empty (collection has no published tools yet)
- **Navigation in:** SC-011 card click; deep link `/collections/{slug}`
- **Navigation out:** SC-008
- **Linked FRs:** FR-10, FR-11
- **Notes:** Workflow Stack (FR-11) is implemented as a special collection per role (e.g., `/collections/pm-stack`).

#### SC-013 — News feed
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Daily curated feed of newly launched useful AI tools.
- **User role(s):** Authenticated user
- **Data shown:** Reverse-chronological list of news items: title, summary (1–2 lines), launched-date, source link, "useful?" gate label (Yes / Skeptical / Overhyped), tool slug link if catalogued
- **Primary actions:** Click source link (external); click tool slug → SC-008; share; mark "I tried it"
- **States:** default / loading more (infinite scroll) / empty
- **Navigation in:** Top-bar News link
- **Navigation out:** External source; SC-008
- **Linked FRs:** FR-15
- **Notes:** Items are seeded in `data/news.json` at v1; cron post-launch.

#### SC-014 — Bookmarks
- **Platform:** Responsive web (auth-gated)
- **Purpose:** A user's saved tools, accessible across sessions.
- **User role(s):** Authenticated user
- **Data shown:** Grid of bookmarked tools (same card shape as SC-007), sort by recency / score, empty-state with "Browse the dashboard"
- **Primary actions:** Click tool → SC-008; remove bookmark; compare bookmarked tools
- **States:** default / loading / empty
- **Navigation in:** Top-bar Bookmarks link; avatar menu
- **Navigation out:** SC-008; SC-009
- **Linked FRs:** FR-14
- **Notes:** Persists in `bookmarks` table; survives logout.

#### SC-015 — Account & profile management
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Let the user edit their Profile, manage their account, log out, or delete their account.
- **User role(s):** Authenticated user
- **Data shown:** Account section (email, sign-in method, last login), Profile section (department, role, tasks, priorities — each editable; saving triggers a re-rank per BR-10), Bookmarks count, Reviews count, Logout button, "Delete my account" button (red, danger zone)
- **Primary actions:** Edit profile field; save changes; log out; request account deletion (confirms in modal)
- **States:** default / editing-field / saving / save-success / save-error / delete-confirming / delete-pending
- **Navigation in:** Avatar menu
- **Navigation out:** SC-007 (after profile save → re-rank); SC-001 (after logout); SC-001 (after deletion confirmed)
- **Linked FRs:** FR-23, BR-10
- **Notes:** Deletion sets `users.deleted_at`; cron hard-deletes after 30 days.

#### SC-016 — Add a review (modal)
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Let an authenticated user post a review on a tool detail page.
- **User role(s):** Authenticated user
- **Data shown:** Star rating (1–5), text input (≥20 chars per BR-9), "Productivity gain (hours / week)" optional numeric, post button
- **Primary actions:** Pick stars, write text, optionally enter productivity-gain, submit
- **States:** default / submitting / success (review appears, modal closes) / error (banned-word, too short)
- **Navigation in:** SC-008 "Add review" CTA
- **Navigation out:** SC-008 (return)
- **Linked FRs:** FR-13, BR-9, NFR-7
- **Notes:** Reviews under 20 chars or banned-word matches are auto-rejected with inline error.

#### SC-017 — AI assistant panel
- **Platform:** Responsive web (auth-gated)
- **Purpose:** Persistent floating chat assistant that answers "Which AI helps with X?" with catalog-grounded responses.
- **User role(s):** Authenticated user
- **Data shown:** Floating launcher button (bottom-right on every authenticated screen); panel: scrollable conversation, input box, suggested prompts based on the user's role, rate-limit / circuit-breaker indicator
- **Primary actions:** Send a question (streaming response); click a tool mention in response → SC-008; clear conversation
- **States:** closed / open / typing (assistant streaming) / rate-limited (over user limit per NFR-7) / cap-reached (daily $-cap tripped per NFR-14, falls back to deterministic recommender)
- **Navigation in:** Floating button (any auth-gated screen)
- **Navigation out:** SC-008 (mention click)
- **Linked FRs:** FR-12, NFR-4, NFR-7, NFR-14
- **Notes:** Streams via SSE. System prompt locks scope to "tool recommendation". Backed by Anthropic primary, OpenAI/Gemini fallback per architecture §5c.

#### SC-018 — Error / 404 / 500
- **Platform:** Responsive web (any)
- **Purpose:** Friendly fallback for missing routes or server errors.
- **User role(s):** Any
- **Data shown:** Brand mark, headline ("Page not found" / "Something broke"), descriptive paragraph, primary CTA back to a safe place (`/dashboard` if authenticated, `/` otherwise)
- **Primary actions:** Go to dashboard / Go to landing
- **States:** 404 / 500
- **Navigation in:** Any broken route, any 500 from backend
- **Navigation out:** SC-001 or SC-007
- **Linked FRs:** Implicit (NFR-13 observability)
- **Notes:** 500 page surfaces a Sentry feedback ID (NFR-13).

## 4. Screens summary table

| ID | Name | Platform | Linked FRs | Priority |
|----|------|----------|------------|----------|
| SC-001 | Landing | Web (public) | FR-1 | P0 |
| SC-002 | Login / Sign up | Web (public) | FR-21, FR-22, NFR-15 | P0 |
| SC-003 | Onboarding 1 — Department | Web (auth) | FR-2 | P0 |
| SC-004 | Onboarding 2 — Role | Web (auth) | FR-3 | P0 |
| SC-005 | Onboarding 3 — Tasks | Web (auth) | FR-4 | P0 |
| SC-006 | Onboarding 4 — Priorities | Web (auth) | FR-5 | P0 |
| SC-007 | Personalized dashboard | Web (auth) | FR-6, FR-7, FR-8, FR-14, FR-16, FR-18, FR-19, FR-20 | P0 |
| SC-008 | Tool detail | Web (auth) | FR-7, FR-8, FR-13, FR-14, FR-20 | P0 |
| SC-009 | Side-by-side comparison | Web (auth) | FR-9 | P1 |
| SC-010 | Search results | Web (auth) | FR-16 | P1 |
| SC-011 | Collections index | Web (auth) | FR-10 | P1 |
| SC-012 | Collection detail | Web (auth) | FR-10, FR-11 | P1 |
| SC-013 | News feed | Web (auth) | FR-15 | P2 |
| SC-014 | Bookmarks | Web (auth) | FR-14 | P1 |
| SC-015 | Account & profile management | Web (auth) | FR-23, BR-10 | P0 |
| SC-016 | Add review (modal) | Web (auth) | FR-13, BR-9 | P1 |
| SC-017 | AI assistant panel | Web (auth) | FR-12, NFR-4, NFR-7, NFR-14 | P1 |
| SC-018 | Error / 404 / 500 | Web (any) | NFR-13 | P0 |

## 5. Cross-screen interactions

- **Onboarding wizard (SC-003 → SC-004 → SC-005 → SC-006):** linear forward + back. State held client-side; final POST writes the Profile atomically.
- **Auth gate (BR-11):** any auth-gated route hit while unauthenticated redirects to SC-002 with `?next=<path>`. After login, restore the original target.
- **AI Assistant launcher:** floating button (SC-017) appears on SC-007 through SC-016. Modal-style overlay; closes on Esc.
- **Toasts:** save-success on SC-015, bookmark-added on any card with a bookmark control, review-posted on SC-008 after SC-016 closes.
- **Profile edit re-rank (BR-10):** changing department/role/tasks/priorities on SC-015 invalidates the Redis cache for that user_id and triggers a fresh recommendation computation; user is routed back to SC-007 with a "Updated for your new profile" toast.

## 6. Out-of-scope screens (parked for V2+)

- Vendor portal (FU-2): vendors submit their own tool entries — not in v1.
- Pro tier upgrade modal (FU-1): no payments in v1.
- Team / workspace screens (FU-6): no team accounts in v1.
- Admin moderation queue (CONTENT-MOD-01 from architecture): manual via DB at v1; UI deferred.

## 7. Open items

- [ ] **TAXONOMY-DEPTH-01** — Final task chip list per role (currently sketched; will be locked in seed data during 04b/05). Not blocking 02a freeze.
- [ ] **EMPTY-DASH-01** — What does SC-007 show if every recommendation falls below 0.15 threshold? Editorial fallback content TBD. → 03a Designer Prompts.

---


## Revision 

## Sign-off

- **Reviewer:** Cowork 3P
- **Role:** Product Manager + Designer
- **Timestamp:** 2026-06-11T08:42:55Z
- **Status:** ✅ Frozen
- **Notes:** CR-002: §2 IA rewritten — bottom tab bar Feed/Search/Library/Profile; top app bar carries only logo + avatar; desktop extends at dev time. SC inventory unchanged.

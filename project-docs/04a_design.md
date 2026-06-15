---
schema_version: "0.4"
---

# 04a — Design (Design Thread)

> **Phase 4a.** Final UI designs land here. This file indexes the frames in `../designs/` and gives the FE engineer everything needed to implement faithfully.
>
> **Project:** AI Editorial (`ai-hunt`) · **Reads:** `03a_designer_prompts.md` · **Writes:** this file + `../designs/`

---

## 1. Design source of truth

- **Design tool:** Stitch (prompt-to-design engine) producing PNG frames + reference HTML/Tailwind code per screen.
- **Canonical token sheet:** `designs/DESIGN_SYSTEM.md` (exported from Stitch under the "Editorial Precision" theme).
- **Last updated:** 2026-06-11 (CR-003)
- **Sync owner:** Cowork 3P
- **Coverage at re-freeze:** 15 of 18 screens fully designed. 3 onboarding screens (SC-003, SC-005, SC-006) remain `design-pending`; FE implements them against the SC-004 pattern + 03a primer until designs land.

## 2. Per-screen index

> Sections marked `🟢 designed` carry real frames in `designs/SC-XXX/`. Sections marked `🟡 design-pending` are specced in 03a but lack final frames; FE may implement against the named fallback pattern.

### SC-001 — Landing  🟢 designed

- **Frames:** `designs/SC-001/web/mobile/{screen.png, code.html}`
- **Components used:** Top app bar (logo + avatar). Display headline (Geist Sans 32px, tight tracking — reads serif-ish but isn't). Subhead Inter body-lg. Primary "Get started" + secondary "Sign in" Buttons. Persona section showing 2 sample-tool cards. Bottom tab bar (rendered as preview only — anonymous users don't see it on real `/`).
- **Tokens used:** `surface bg #FAF8FF`, `primary #3525CD`, `primary-container #4F46E5`, `outline-variant #C7C4D8`, `surface-container-low #F2F3FF`.
- **Interaction notes:** "Get started" → `/login` (FR-1). "Sign in" → `/login`. "LIVE_FEEDS" badge in section header is editorial; static text.
- **Accessibility:** Display headline contrast verified ≥AA at 32px on `#FAF8FF`. Both CTAs are real `<a href="/login">` styled as Button. Bottom tab bar should be excluded from anonymous DOM at FE time.
- **Hand-off notes for FE:** The serif-feel display in the export is just Geist Sans + heavy weight + tight tracking. Don't introduce a separate serif typeface. Render the bottom tab bar only inside the authenticated layout.
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | button | `data-testid="cta-get-started"` | → `/login` | TC-E2E-LANDING-CTA |
  | IE-2 | link | `data-testid="nav-sign-in"` | → `/login` | (covered by IE-1) |

### SC-002 — Login / Sign up  🟢 designed (NEW in CR-003)

- **Frames:** `designs/SC-002/web/mobile/{screen.png, code.html}`
- **Components used:** Top app bar (AI Editorial logo + dark-mode toggle). Editorial sub-line `Find the AI tools that earn their place in your day.` Card containing: heading "Welcome to AI Editorial" + sub-head "Sign in to start hunting tools that work." + Continue with Google (outlined Button, full width) + Continue with GitHub (outlined Button) + Separator with "OR" + email input (placeholder `you@editorial.io`) + filled Send magic link Button (full width, indigo container) + privacy micro-copy with linked policy. Footer: Privacy · Terms · About links.
- **Tokens used:** `surface bg #FAF8FF`, card bg `#FFFFFF`, `primary-container #4F46E5` (Send magic link fill), `outline-variant` (button + input borders), `body-sm` Inter 14px.
- **Interaction notes:** Equal weight on the two OAuth buttons. Magic-link form below. Pressing Enter in email submits. Auto-focus email on screen load. 200ms easeOut between states.
- **Accessibility:** Real `<form>`, `autocomplete="email"`. Live region announces "Magic link sent". Error text linked via aria-describedby.
- **Hand-off notes for FE:** This is the AI Editorial-branded shell around Clerk's hosted widget. Override Clerk theme: `colorPrimary: #3525CD`, `colorBackground: #FAF8FF`, `borderRadius: 0.5rem`, `fontFamily: 'Geist Sans', 'Inter'`. The "Check your inbox" success state is in the reference HTML; render with our own toast pattern, not Clerk's default. Dark-mode toggle in the header is a small value-add — wire it to next-themes.
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | button | `data-testid="login-google"` | Clerk OAuth Google flow | TC-FUNC-021 |
  | IE-2 | button | `data-testid="login-github"` | Clerk OAuth GitHub flow | TC-FUNC-021 |
  | IE-3 | input + button | `data-testid="login-magic-link"` | Submit → magic link sent state | TC-FUNC-021, TC-NEG-015 |
  | IE-4 | toggle | `data-testid="theme-toggle"` | Toggle light/dark | TC-FUNC-018 |

### SC-003 — Onboarding step 1 (Department)  🟡 design-pending

- **Frames:** None at re-freeze. FE implements against the SC-004 pattern (you have the canonical role/chip layout) with 14 department cards in a 2-column grid at 375px instead of role chips.
- **Reference:** 03a §3 SC-003. Same progress bar + sticky header + Back/Continue footer pattern as SC-004.
- **Hand-off notes for FE:** Reuse SC-004 progress bar (top sticky, 1/4 filled). 14 cards, 2-column on mobile, each: indigo icon top-left, label (heading-sm), 1-line micro-description in caption. Selection auto-advances after 200ms. Fixture for 14 departments lives in `data/taxonomy.json` (per 02b §6a).

### SC-004 — Onboarding step 2 (Role)  🟢 designed

- **Frames:** `designs/SC-004/web/mobile/{screen.png, code.html}`
- **Components used:** Sticky progress bar (`STEP 2 OF 4` mono caps, indigo fill at 50%, `Onboarding` right). Display headline `What's your role?`. Subhead body-sm. 2-column chip grid (icon + label, 8px radius outlined). `Something else?` mono caption + text input with edit icon. Footer: outlined Back + filled Continue.
- **Tokens used:** `primary #3525CD` (progress + active chip), `primary-container #4F46E5` (Continue), `outline-variant #C7C4D8` (chip border), `body-sm`, `data-mono-sm` (STEP/ONBOARDING labels).
- **Interaction notes:** Single-select; tapping a chip enables Continue. "Something else?" required if no chip is selected. Back → SC-003. Continue → SC-005.
- **Accessibility:** role="radiogroup" wraps chips. Progress bar role="progressbar" aria-valuenow=2 aria-valuemax=4. Continue aria-disabled until selection.
- **Hand-off notes for FE:** Stitch frame's example chip labels (Designer, Security, etc.) don't all match our taxonomy — use 02a department→role mapping as truth. Visual reference only.
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | radio chip | `data-testid="role-chip-{slug}"` | Single-select; enables Continue | TC-FUNC-003 |
  | IE-2 | input | `data-testid="role-other-input"` | Captures free text | TC-E2E-ONBOARD-OTHER |
  | IE-3 | button | `data-testid="onboard-back"` | → SC-003 | — |
  | IE-4 | button | `data-testid="onboard-continue"` | → SC-005 | TC-FUNC-003 |

### SC-005 — Onboarding step 3 (Tasks)  🟡 design-pending

- **Frames:** None at re-freeze. FE implements against SC-004 with multi-select.
- **Reference:** 03a §3 SC-005. Multi-select chip cloud, 10–15 chips, live counter "N selected", Continue enabled when ≥1 selected.
- **Hand-off notes for FE:** Same SC-004 chip styling but `aria-pressed` (toggle) instead of radio. Counter has `aria-live="polite"`. Sticky Continue at bottom on mobile.

### SC-006 — Onboarding step 4 (Priorities)  🟡 design-pending

- **Frames:** None at re-freeze. FE implements against SC-005 (multi-select pattern).
- **Reference:** 03a §3 SC-006. 8 priority chips (Save time, Improve quality, Reduce manual work, Automation, Team collaboration, Better creativity, Faster coding, Better productivity). Submit reads "See my recommendations" — bigger and indigo, restrained pulse on enabled.
- **Hand-off notes for FE:** This is the celebratory final step but no confetti. Submit POSTs the full Profile and routes to SC-007.

### SC-007 — Personalized dashboard (Feed tab)  🟢 designed (refreshed in CR-003)

- **Frames:** `designs/SC-007/web/mobile/{screen.png, code.html}` (HTML reference added in CR-003)
- **Components used:** Top app bar (hamburger + logo + search icon + avatar). Profile chip below header (`[icon] Frontend Developer · 4 tasks · Edit`). Sort tabs (`Best match` active indigo container · `Highest trust` · `Efficiency`). Vertically stacked tool cards: tool logo, slug in mono caps, editorial subtitle, pricing tag right, italic "Why this for YOU" indigo border-left pull quote, three score bars (TRUST INDEX / PRODUCTIVITY / EASE OF USE) with right-aligned mono percentages. Bottom tab bar (Feed active). Floating AI assistant launcher (square indigo, sparkle icon).
- **Tokens used:** `primary` (active tab + score-bar fill), `primary-container` (assistant launcher), `surface-container-low` (cards), `outline-variant`, `data-mono-sm` for slug + scores + pricing.
- **Interaction notes:** Card click → SC-008. Inline rationale (no expand panel — supersedes 03a "Why this?" expand). Edit on profile chip → SC-015. Sort tabs filter client-side. Assistant launcher → SC-017.
- **Accessibility:** Each tool card is `<a href="/tools/{slug}">` with aria-label. Score bars role="meter" aria-valuemax=100. Bottom tab bar role="tablist".
- **Hand-off notes for FE:** Example slugs (SYNTH_STRUCT, GLINT_UI, LOG_LOGIC) are placeholders; real catalog lives in `data/tools.json`. Inline rationale supersedes 03a expand-panel; FR-8 acceptance is relaxed to allow either inline OR expandable; canonical impl = inline.
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | link card | `data-testid="rec-card-{slug}"` | → `/tools/{slug}` | TC-FUNC-006 |
  | IE-2 | tabs | `data-testid="sort-tabs"` | Resort client-side | TC-E2E-DASH-SORT |
  | IE-3 | link | `data-testid="profile-edit"` | → `/account` | TC-FUNC-023 |
  | IE-4 | button | `data-testid="assistant-launcher"` | Opens SC-017 sheet | TC-FUNC-012 |

### SC-008 — Tool detail  🟢 designed

- **Frames:** `designs/SC-008/web/mobile/{screen.png, code.html}`
- **Components used:** Top app bar (back + Tool Detail + share). Hero: tool logo (rounded square dark gradient), Overhyped warning badge + Freemium pricing badge. Tool name display-md mono (`v0.dev`). Three score bars. Tabs (Description active underlined indigo / Pricing / Reviews / Alternatives). Body: Editorial Verdict heading + paragraph + 2 fact-card boxes (KEY FEATURE / TECH STACK). Sticky bottom bar: outlined Bookmark + filled Visit Website (with external-link icon).
- **Tokens used:** Standard. `warning #F59E0B` for Overhyped badge.
- **Interaction notes:** Tabs animate underline 200ms. Bookmark toggles filled/outline + toast. Visit Website is `target="_blank" rel="noopener noreferrer"`. Overhyped tooltip on hover.
- **Hand-off notes for FE:** Editorial Verdict + fact cards is a content-model addition. Add to `tools.json` schema: `editorial_verdict` (markdown) + `fact_cards` ({label, value}[]). Rolls into E03-Th01-S01-T02 catalog curation.
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | tabs | `data-testid="tool-detail-tabs"` | Switch tab | TC-VIS-007 |
  | IE-2 | button | `data-testid="tool-bookmark"` | Toggle bookmark | TC-FUNC-014 |
  | IE-3 | link | `data-testid="tool-visit-website"` | New-tab vendor | (manual) |
  | IE-4 | badge | `data-testid="tool-overhyped-badge"` | Hover → tooltip | TC-FUNC-020 |

### SC-009 — Side-by-side comparison  🟢 designed

- **Frames:** `designs/SC-009/web/mobile/{screen.png, code.html}`
- **Components used:** Top app bar with avatar. Display headline `Compare Tools` centered. Subhead body-sm. Carousel pagination dots. Comparison card per tool: logo + name display-md mono, ecosystem caption, pricing block on `surface-container`, 3-cell score grid (Trust / Ease / Prod), Pros block (success-icon + bullets), Cons block (error-icon + bullets). Footer: methodology info banner. Bottom tab bar Search active.
- **Tokens used:** `success #16A34A`, `error #DC2626`, primary indigo for active tab + pricing dollar value.
- **Interaction notes:** Mobile = swipeable card stack one tool at a time; carousel dots reflect index. Tap tool name → SC-008. Add-tool picker is a header action top-right (not in static frame; FE adds).
- **Accessibility:** Carousel role="region" aria-roledescription="carousel" + arrow-key navigation; respect prefers-reduced-motion. Pros/Cons icons + text (no color-only).
- **Hand-off notes for FE:** Methodology copy is editorial; pull from a single shared component shared with SC-008.
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | carousel | `data-testid="compare-carousel"` | Swipe → next tool | TC-VIS-008 |
  | IE-2 | button | `data-testid="compare-add-tool"` | Opens picker | TC-FUNC-009 |

### SC-010 — Search results  🟢 designed (NEW in CR-003)

- **Frames:** `designs/SC-010/web/mobile/{screen.png, code.html}`
- **Components used:** Top app bar (hamburger + AI Editorial + avatar). Search input (`Copywriting` query echoed) with × clear icon. Filter row: filled Filters button with count badge `2`, plus quick-pivot chips (`Price: Low to High`, `Rating:`). Results meta: `SHOWING 24 EDITORIAL MATCHES` mono caps + sort/density icon right. Result cards (similar to SC-007 cards but trimmed): logo, tool name + tags, description, 2 chip tags (e.g., `Drafting`, `Free Trial`), pricing right (mono indigo), three small score bars (ACCURACY / SPEED / UX) labelled in mono caps. Inline editorial promo card (indigo container) mid-list: "Master the AI Editorial Workflow / Free 10-day guide…" with Download Guide CTA. Bottom tab bar (Search active).
- **Tokens used:** `surface-container` for filter chips, `primary-container` for the inline editorial promo, `primary` for Filters button + active tab.
- **Interaction notes:** Live typeahead (per FR-16 + NFR-3 < 200ms). Filters button opens a Sheet; chips compose. Editorial promo card is a slot for a single editorial CTA; render at most 1 per result page; static at v1.
- **Accessibility:** role="search" on the form. Live region announces "Showing 24 editorial matches" on query change.
- **Hand-off notes for FE:** Add `data/editorial_promos.json` with 1–2 promo cards keyed by section ("search", "library", "feed"). Inline promo at v1 = simple banner, no real CTA action other than a fake download — placeholder content until FU-11 weekly digest lands.
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | input | `data-testid="search-input"` | Debounce typeahead | TC-FUNC-016, TC-PERF-003 |
  | IE-2 | button | `data-testid="search-clear"` | Clear query | — |
  | IE-3 | button | `data-testid="search-filters"` | Open filters Sheet | TC-FUNC-016 |
  | IE-4 | link card | `data-testid="search-result-{slug}"` | → SC-008 | TC-FUNC-016 |

### SC-011 — Collections index (Library tab)  🟢 designed (refreshed in CR-003)

- **Frames:** `designs/SC-011/web/mobile/{screen.png, code.html}` (refreshed — now shows 6 collections vs v1's 4)
- **Components used:** Top app bar (logo + avatar). Section heading `Collections` (display-md-mobile). Subhead body-sm `Curated intelligence for builders and visionaries.` Stack of collection rows on `surface-container-low`, 12px radius, 16px padding. Each row: collection name (heading-sm), 1-line editorial blurb body-sm, 3 small icon glyphs (`primary-fixed-dim` color), count chip right-aligned (`12 tools`), trailing chevron. Bottom tab bar (Library active).
- **Collections shown in v2:** Best for Startups, Most Trusted, Best for Coding, Editorial Choice, Creative Power, Data Science. (Plus the 2 not-shown-but-specced: Best for Students, Best Free Tools, Recently Added — at least 8 total per FR-10.)
- **Tokens used:** `surface-container-low` (row bg), `primary-fixed-dim #C3C0FF` (icon containers), `primary` for count chip text + chevron.
- **Interaction notes:** Row click → SC-012. Icons are decorative (aria-hidden).
- **Hand-off notes for FE:** Use `data/collections.json` as truth — design list is pattern-only. The Library tab consolidates Collections + Bookmarks (CR-002 IA decision). Add a sub-tab toggle inside Library (`Collections | Bookmarks`).
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | link card | `data-testid="collection-card-{slug}"` | → `/collections/{slug}` | TC-FUNC-010 |
  | IE-2 | tabs | `data-testid="library-subtabs"` | Switch Collections ↔ Bookmarks | TC-E2E-LIBRARY-SUBTAB |

### SC-012 — Collection detail  🟢 designed

- **Frames:** `designs/SC-012/web/mobile/{screen.png, code.html}`
- **Components used:** Top app bar (back + avatar). Pre-title chip `CURATED · 12 Tools Included`. Display headline `Best for Startups`. Editorial intro paragraph. Filter chips (`Relevance` active indigo + `Infrastructure`, `Marketing`). Tool cards trimmed: logo + name + description + 2 metric labels (`GROWTH +124%` / `COST $$$`) + bookmark icon top-right.
- **Hand-off notes for FE:** Optional `accent_metrics` field per-tool entry in `data/collections.json`: `[{label, value}]`. Falls back to TRUST + PROD scores when absent.
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | filter chip | `data-testid="collection-filter-{slug}"` | Filter | TC-E2E-COLL-FILTER |
  | IE-2 | link card | `data-testid="collection-tool-{slug}"` | → SC-008 | TC-FUNC-010 |
  | IE-3 | button | `data-testid="collection-tool-bookmark"` | Toggle bookmark | TC-FUNC-014 |

### SC-013 — News feed (Feed sub-tab)  🟢 designed

- **Frames:** `designs/SC-013/web/mobile/{screen.png, code.html}`
- **Components used:** Top app bar. Pre-title `DAILY BRIEFING`. Date display-md-mobile. News items as compact cards w/ thumbnail + title + summary + date + useful-label chip (success/warning/error semantic). `Load More Updates` outlined Button. Bottom tab bar Feed active.
- **Hand-off notes for FE:** News lives inside Feed bottom tab as a sub-toggle (per CR-002): `For You` (= SC-007) / `Briefing` (= SC-013). Item click → external new-tab. Tool slug chips in items → SC-008.
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | link | `data-testid="news-item-source"` | New-tab vendor | (manual) |
  | IE-2 | link | `data-testid="news-tool-mention-{slug}"` | → SC-008 | TC-FUNC-015 |
  | IE-3 | button | `data-testid="news-load-more"` | Append page | TC-E2E-NEWS-PAGE |
  | IE-4 | tabs | `data-testid="feed-subtabs"` | For-You ↔ Briefing | — |

### SC-014 — Bookmarks (inside Library tab)  🟢 designed (NEW in CR-003)

- **Frames:** `designs/SC-014/web/mobile/{screen.png, code.html}`
- **Components used:** Top app bar (hamburger + logo + avatar). Header: `Your bookmarks` (display-md-mobile) + count `12` in mono caption. Sort tabs (`Recently saved` active indigo underline · `Highest score` · `A–Z`). Tool cards: logo, name (heading-sm), star + score (mono e.g., `★ 4.9`) + dot + tag (`Editor's Choice`), description body-sm, two chip tags, bookmark icon top-right (filled). Bottom tab bar (Library active).
- **Tokens used:** Standard. Star uses `warning #F59E0B`.
- **Interaction notes:** Card click → SC-008. Bookmark icon toggles to remove (with optimistic-undo toast). Sort tabs re-sort client-side.
- **Hand-off notes for FE:** Stitch design treats Bookmarks as a standalone screen via Library bottom tab — implementation can simplify the CR-002 sub-tab decision: Library bottom tab routes to a screen with two sub-tabs (Collections / Bookmarks); Bookmarks tab renders this layout. Pattern matches `LibrarySubtabs` component.
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | tabs | `data-testid="bookmark-sort"` | Resort client-side | TC-FUNC-014 |
  | IE-2 | link card | `data-testid="bookmark-card-{slug}"` | → SC-008 | TC-FUNC-014 |
  | IE-3 | button | `data-testid="bookmark-remove"` | Remove + undo toast | TC-FUNC-014 |

### SC-015 — Account & profile (Profile tab)  🟢 designed (NEW in CR-003)

- **Frames:** `designs/SC-015/web/mobile/{screen.png, code.html}`
- **Components used:** Top app bar (hamburger + logo + avatar). Centered avatar with edit pencil overlay. Display name (heading-lg) + subtitle (`Lead Editor · Editor Tier`). Sectioned cards with Separators. Account section: `EMAIL ADDRESS` + read-only input, `DISPLAY NAME` + editable input. Editorial Role section: `PRIMARY SPECIALIZATION` Select, two switches (`Available for Review`, `Public Profile`). Recent Activity section: 2 timeline rows (Article edited, Certification renewed) with icons + timestamps, then "View Full Audit Log" link. Danger Zone: red-bordered card with body text + "Delete Account" outlined-red Button. Bottom tab bar (Profile active).
- **⚠️ Spec mismatch:** The Stitch frame uses an "Editor / Editor Tier / Primary Specialization / Available for Review / Public Profile" model. Our BRS says SC-015 edits the user's `{department, role, tasks, priorities}` Profile from onboarding, plus account fields. **FE mapping at dev time:**
  - Display name + email + avatar in Account section: usable as-is.
  - "Editorial Role" section → re-skin as **Profile** section. Replace fields: `PRIMARY SPECIALIZATION` Select → maps to **Department** (read-only summary, with Edit link to a sheet that re-runs onboarding-1/2/3/4). `Available for Review` switch → drop. `Public Profile` switch → drop (no public profiles in v1).
  - Recent Activity → keep but feed from real `audit_log` (per 02b §6a).
  - Danger Zone → keep as-is.
- **Hand-off notes for FE:** Honor the visual layout (sectioned cards, danger zone framing) but bind to OUR data model. The "Lead Editor / Editor Tier" label under the avatar is editorial flair — at v1, render it as `<Department> · <Role>` from the user's Profile (e.g., "Frontend Developer · Software Development").
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | input | `data-testid="account-display-name"` | Save on blur | TC-FUNC-023 |
  | IE-2 | button | `data-testid="profile-edit"` | Open onboarding-edit sheet | TC-FUNC-023, TC-FUNC-036 |
  | IE-3 | button | `data-testid="account-logout"` | Clerk signOut → / | TC-SEC-001 |
  | IE-4 | button | `data-testid="account-delete"` | AlertDialog → SC-018-style confirm | TC-SEC-002 |

### SC-016 — Add review (modal/sheet)  🟢 designed (NEW in CR-003)

- **Frames:** `designs/SC-016/web/mobile/{screen.png, code.html}`
- **Components used:** Sheet (mobile bottom sheet). Header row: × close + `Add review` heading + avatar right. Section: `How would you rate your experience?` heading + 5 outlined-star input + helper text `Tap stars to select rating.` Section: `Your feedback` heading + char counter `0 / 500` right-aligned (mono caption) + Textarea (placeholder `Describe your workflow with this AI tool. What worked well? (Min. 20 characters)`). Section: `Productivity gain` heading + helper text `Estimated hours saved per week using this tool.` + small `0 HRS` numeric input. Tool context card on `surface-container` (logo + name + version label `Drafting review for v2.4.1` + version mono right). Footer: outlined Cancel + filled Post review (full-width disabled until valid).
- **Tokens used:** Standard. Star input uses `warning #F59E0B` when filled (no fill in this frame — empty state).
- **Interaction notes:** Stars keyboard-navigable (arrow keys). Textarea grows to 4 lines then scrolls. Esc closes; tab order trapped. Min 20 chars (BR-9). Banned-word filter on submit (BR-9).
- **Accessibility:** role="dialog" aria-modal. Stars are radiogroup with aria-label "Rating: 1 to 5 stars". Live region announces character count.
- **Hand-off notes for FE:** Char counter `0 / 500` implies a max — codify in TC-FUNC-035 plus a new TC: `TC-FUNC-035b: review > 500 chars rejected`. Add to 03b under post-CR audit.
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | radiogroup | `data-testid="review-stars"` | Pick 1–5 | TC-FUNC-013 |
  | IE-2 | textarea | `data-testid="review-body"` | Body input + counter | TC-FUNC-013, TC-FUNC-035 |
  | IE-3 | input | `data-testid="review-prod-hours"` | Optional numeric | TC-FUNC-013 |
  | IE-4 | button | `data-testid="review-post"` | Submit | TC-FUNC-013, TC-NEG-018 |
  | IE-5 | button | `data-testid="review-cancel"` | Close sheet | — |

### SC-017 — AI assistant panel  🟢 designed (NEW in CR-003)

- **Frames:** `designs/SC-017/web/mobile/{screen.png, code.html}`
- **Components used:** Background context (top half of screen): `AI Editorial Dashboard` heading + dashboard preview cards (`Daily Intelligence`, `Featured Collection`). Floating launcher button (square indigo with bot icon, bottom-right above tab bar). Bottom sheet expanded (90vh): Header bar with assistant avatar + name `Editorial Assistant` + status `● v2.1.0 Online` + × close. Conversation log: alternating bubbles. Assistant intro: `Hello. I can help you navigate the AI tool ecosystem or provide editorial analysis on specific frameworks. What are you looking for today?` User bubble. Assistant follow-up streaming with a tool-mention chip (`🔗 Vercel AI SDK`). Suggested-actions row (mono caption `SUGGESTED ACTIONS`): three small outlined buttons (`Best AI for code review?` · `Compare LLMs for writing` · `Submit a new tool`). Composer at bottom: textarea (`Type your request…`) + indigo send button + small attachment + voice icons left + `Markdown supported` mono caption right.
- **Tokens used:** `primary-container` (launcher fill + send button), `primary-fixed` (mention chip border), `surface-container-low` (assistant bubble bg).
- **Interaction notes:** SSE streaming response. Mention chips link to `/tools/{slug}`. Suggested actions fill the input. Esc closes the sheet. Rate-limit + cap-reached states render in-sheet (per 03a SC-017 spec; not in this frame).
- **Hand-off notes for FE:** "Editorial Assistant v2.1.0 Online" is editorial flavor — at v1 just show "Online" if backend healthy, "Resting" if cap tripped (NFR-14). The "Markdown supported" caption in the composer footer is an editorial promise — implement basic markdown in the streaming render (bold, code, links, lists; no images at v1).
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | button | `data-testid="assistant-launcher"` | Open sheet | TC-FUNC-012 |
  | IE-2 | textarea | `data-testid="assistant-input"` | Send on Enter | TC-FUNC-012, TC-PERF-004 |
  | IE-3 | link | `data-testid="assistant-mention-{slug}"` | → SC-008 | TC-E2E-003 |
  | IE-4 | button | `data-testid="assistant-suggested-{slug}"` | Fill input | TC-FUNC-012 |
  | IE-5 | button | `data-testid="assistant-close"` | Close sheet | — |

### SC-018 — Error / 404 / 500  🟢 designed (NEW in CR-003 — 404 only; 500 reuses)

- **Frames:** `designs/SC-018/web/mobile/{screen.png, code.html}`
- **Components used:** Top app bar (hamburger + logo + avatar). Centered `ERROR 404` chip in mono caps on `surface-container-low`. Display headline `Page not found` (display-md-mobile, serif-feel). Two-line subhead body-sm. Filled `Back to dashboard` Button (full width, indigo container, with grid icon prefix). Outlined `Contact editorial support` Button below. Separator. Footer mono caption: `REF_ID: 0xSC-018_NOT_FOUND` + `SYSTEM_STABLE: 200ms`. Calm, no illustration.
- **Hand-off notes for FE:** The 500 variant reuses this frame at FE time — swap headline to `Something broke`, subhead to `We caught the error. Try again, or head back.`, swap REF_ID to the live Sentry event ID, and SYSTEM_STABLE → `ERROR_CAPTURED: <ms>`. Track REF_ID copy logic in code.
- **Interactive elements:**

  | IE | Type | Selector | Behavior | TC |
  |---|---|---|---|---|
  | IE-1 | button | `data-testid="error-back-dashboard"` | Auth → /dashboard, anon → / | — |
  | IE-2 | link | `data-testid="error-support"` | → mailto support | — |
  | IE-3 | text | `data-testid="error-ref-id"` | Click-to-copy on 500 | TC-FUNC-027 |

## 3. Component library deltas

| Component | Change | Reason |
|---|---|---|
| ToolCard | Inline editorial rationale region (was a separate "Why this?" expand) | SC-007 design |
| Bottom tab bar | New nav primitive (Feed / Search / Library / Profile) | CR-002 IA |
| LibrarySubtabs | Toggle inside Library (Collections / Bookmarks) | CR-002 + SC-014 |
| FeedSubtabs | Toggle inside Feed (For You / Briefing) | CR-002 |
| EditorialVerdict | New region on tool detail | SC-008 |
| AccentMetrics | Optional collection-scoped per-tool metrics | SC-012 |
| OverhypedBadge | New badge with tooltip | SC-008 + FR-20 |
| EditorialPromo | Inline promo banner inside result lists | SC-010 (NEW) |
| AssistantSheet | Bottom sheet with header / log / suggested-actions / composer | SC-017 (NEW) |
| ReviewSheet | Bottom sheet with star input / textarea / numeric / context card | SC-016 (NEW) |
| DangerZoneCard | Red-bordered card with destructive Button | SC-015 (NEW) |
| RecentActivityList | Audit-log timeline component | SC-015 (NEW) |
| ErrorPage | Calm centered layout (404 + 500 variants) | SC-018 (NEW) |

## 4. Token deltas (no change in CR-003)

The token sheet at `designs/DESIGN_SYSTEM.md` remains canonical. CR-002 deltas still apply:

| Token name | Value | Purpose |
|---|---|---|
| primary | `#3525CD` | Darkened from `#4F46E5` for editorial weight |
| primary-container | `#4F46E5` | Filled CTAs / launcher |
| surface-tint | `#4D44E3` | Tonal layer accent |
| surface-container-low | `#F2F3FF` | New tonal layer |
| surface-container | `#EAEDFF` | Cards |
| surface-container-high | `#E2E7FF` | Higher prominence cards |
| outline-variant | `#C7C4D8` | Borders on light surfaces |

## 5. Designs folder map

```
designs/
  DESIGN_SYSTEM.md                   ← canonical token sheet
  DESIGN.md                          ← duplicate of above (filed by Stitch alongside SC-002 — harmless)
  _pending_prompts.md                ← Stitch prompts for the 3 still-pending screens
  SC-001/web/mobile/{screen.png, code.html}
  SC-002/web/mobile/{screen.png, code.html}   ← NEW in CR-003
  SC-004/web/mobile/{screen.png, code.html}
  SC-007/web/mobile/{screen.png, code.html}   ← refreshed (HTML added)
  SC-008/web/mobile/{screen.png, code.html}
  SC-009/web/mobile/{screen.png, code.html}
  SC-010/web/mobile/{screen.png, code.html}   ← NEW
  SC-011/web/mobile/{screen.png, code.html}   ← refreshed (6 collections)
  SC-012/web/mobile/{screen.png, code.html}
  SC-013/web/mobile/{screen.png, code.html}
  SC-014/web/mobile/{screen.png, code.html}   ← NEW
  SC-015/web/mobile/{screen.png, code.html}   ← NEW
  SC-016/web/mobile/{screen.png, code.html}   ← NEW
  SC-017/web/mobile/{screen.png, code.html}   ← NEW
  SC-018/web/mobile/{screen.png, code.html}   ← NEW
  (SC-003, SC-005, SC-006 — design-pending)
```

## 6. Open items / known gaps

- [ ] **DESIGN-COVERAGE-02** — 3 onboarding SC-IDs still design-pending (SC-003 Department, SC-005 Tasks, SC-006 Priorities). FE implements against 03a primer + SC-004 pattern; track for a future minor design CR.
- [ ] **DESIGN-500-VARIANT-01** — SC-018 ships only the 404 frame. FE produces the 500 variant by reusing the layout with swapped copy (per hand-off note). Add a TC-VIS row for 500 variant in next 03b revision.
- [ ] **DESKTOP-EXTEND-01** — Desktop layouts are dev-time work via Tailwind responsive. Open question: does the bottom tab bar collapse to a left rail above 1024px, or stay at the bottom?
- [ ] **WHY-THIS-INLINE-01** — SC-007 inline rationale supersedes 03a expand-panel. FR-8 acceptance should be relaxed to allow either; canonical impl = inline. (CR-003 records the decision; consider amending FR-8.)
- [ ] **EDITORIAL-VERDICT-01** — `tools.json` schema gains `editorial_verdict` (markdown) + `fact_cards` ({label, value}[]). Rolls into E03-Th01-S01-T02 catalog work.
- [ ] **EDITORIAL-PROMOS-01** — Add `data/editorial_promos.json` with 1–2 promo cards keyed by section ("search", "library", "feed"). Static at v1.
- [ ] **SC-015-MAPPING-01** — SC-015 Stitch frame uses an "editorial role" mental model that doesn't match our `{department, role, tasks, priorities}` Profile. Hand-off notes specify the exact mapping; verify at PR review.
- [ ] **REVIEW-MAX-CHARS-01** — SC-016 design implies max 500 chars on review body. Add `TC-FUNC-035b: review > 500 chars rejected` to 03b at next test-cases revision.
- [ ] **EMPTY-DASH-01** (carry from 02a/03a) — copy + which collection to feature for SC-007 empty state.
- [ ] **OB-CONFIRM-01** (carry from 03a) — interstitial after SC-006 submit before SC-007 lands.

---


## Revision history

| # | Date | Triggered by | Scope of change | Re-frozen by |
|---|------|---------------|------------------|---------------|
| v1 | 2026-06-11 | CR-002 | Initial freeze: 8 of 18 screens designed; 10 design-pending. | Cowork 3P |
| v2 | 2026-06-11 | CR-003 | 7 new designs (SC-002, SC-010, SC-014, SC-015, SC-016, SC-017, SC-018), 2 refreshes (SC-007 +HTML, SC-011 +2 collections). Coverage 15/18. | Cowork 3P |
| v3 | 2026-06-11 | CR-003 | CR-003: 7 new designs (SC-002, SC-010, SC-014, SC-015, SC-016, SC-017, SC-018) + 2 refreshes (SC-007 +HTML, SC-011 +6 collections). Coverage 15/18 designed; 3 onboarding screens (SC-003, SC-005, SC-006) remain design-pending with FE fallback to SC-004 pattern. SC-018 ships 404 only; 500 reuses. 10 known gaps documented in §6. | Cowork 3P |

## Sign-off

- **Reviewer:** Cowork 3P
- **Role:** Designer
- **Timestamp:** 2026-06-11T11:01:31Z
- **Status:** ✅ Frozen
- **Notes:** CR-003: 7 new designs (SC-002, SC-010, SC-014, SC-015, SC-016, SC-017, SC-018) + 2 refreshes (SC-007 +HTML, SC-011 +6 collections). Coverage 15/18 designed; 3 onboarding screens (SC-003, SC-005, SC-006) remain design-pending with FE fallback to SC-004 pattern. SC-018 ships 404 only; 500 reuses. 10 known gaps documented in §6.

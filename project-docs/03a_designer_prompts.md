---
schema_version: "0.4"
---

# 03a — Designer Prompts (Design Thread)

> **Phase 3a.** One structured prompt per screen, ready to paste into Figma AI / Figma Make / Midjourney / a human designer. The output of this phase **is** the input to designers — quality of prompts directly drives quality of designs.
>
> **Project:** Which AI Tool Is Actually Worth Using For My Work? · **Reads:** `02a_screens.md`, `00_kb.md` · **Writes:** this file

---

## 1. Global Design System Primer (PREPENDED TO EVERY PROMPT — NO EXCEPTION)

> Paste this verbatim at the top of every screen prompt before sending to a design tool. It carries brand, tokens, and component context so output is consistent across screens.

```
[GLOBAL DESIGN SYSTEM PRIMER]

Brand:           "AI Editorial" — Which AI Tool Is Actually Worth Using For My Work?
                 (Updated under CR-002. Project ID stays `ai-hunt`; user-facing brand is "AI Editorial".)
Positioning:     Premium, editorial, data-dense AI-tool discovery platform.
                 Honest > hype. Journalism > directory. Print magazine x Linear-IDE.

Brand accent:    Primary indigo #3525CD (CR-002 — darkened from #4F46E5).
                 Primary container #4F46E5 · Surface tint #4D44E3 · Tint #818CF8 hover.
                 Used for primary CTAs, active tabs, progress, focus rings, key tags.
                 Full token sheet in `designs/DESIGN_SYSTEM.md`.

Neutral palette (light mode):
  bg            #FFFFFF
  bg-muted      #FAFAFA
  border        #E5E7EB
  text          #0F172A
  text-muted    #475569
  text-subtle   #94A3B8

Neutral palette (dark mode):
  bg            #0A0A0B
  bg-muted      #111114
  border        #1F2128
  text          #F4F4F5
  text-muted    #A1A1AA
  text-subtle   #71717A

Semantic:
  success       #16A34A     (badges only, sparingly)
  warning       #F59E0B     ("Overhyped" badge, rate-limit notice)
  error         #DC2626     (error states only)

Typography (CR-002 — locked from designs/DESIGN_SYSTEM.md):
  Display       Geist Sans, weight 600, -0.02em tracking (display-lg 48 / display-md 32 / heading-lg 24)
  Body          Inter, weight 400, 1.55 line-height (body-lg 16 / body-sm 14 / caption 12)
  Mono          JetBrains Mono — used for slugs, scores, dates, shortcuts
                (data-mono 14 / data-mono-sm 12)
  Type scale    12 / 14 / 16 / 18 / 20 / 24 / 32 / 48 px

Spacing scale:  4 / 8 / 12 / 16 / 24 / 32 / 48 / 64 px (use only these values)
Radius:         4 (chips) / 8 (buttons) / 12 (cards) / 16 (panels) / 999 (pills)
Shadow:         shadow-sm (cards), shadow-md (modals/dropdowns), no heavy drop shadows
Border:         1px solid neutral-border. No double borders. No 2px borders.

Component library: shadcn/ui on Tailwind CSS, Radix primitives.
                   Use shadcn defaults wherever possible. Do not reinvent buttons,
                   inputs, dialogs, dropdown-menus, tooltips, or tabs.

Style direction:  Linear-style data-dense.
                  - Tight spacing (12–16px gaps inside cards, 24–32px between sections).
                  - Small body type (14–16px). 12px for meta/captions.
                  - Strong information density — assume the user is a professional.
                  - Restrained color: neutrals dominate, indigo accent appears
                    sparingly for emphasis only. Never decorate.
                  - No illustrations or stock imagery. No gradients, glows, or glass.
                  - Sharp, gridlike, slightly editorial. Comparables: Linear (density),
                    Notion (typography), Perplexity (recommendation cards), Stripe (info hierarchy).

Dark mode:        First-class. Every screen designed in both light and dark variants.
                  Default to system preference; user can override.

Motion:           Restrained. 150ms easeOut on hover/press. 200ms easeOut on enter.
                  No bounce, no spring, no parallax. Reduced-motion respect mandatory.

Accessibility floor: WCAG 2.1 AA. 4.5:1 body contrast (3:1 large text).
                     Visible focus ring (2px indigo). Keyboard reachable everywhere.
                     ARIA labels on all icon-only controls.

Layout:           Mobile-first. Mobile (375px) is the canonical design surface at v1.
                  Desktop (≥1024px) extends via Tailwind responsive utilities at dev time;
                  no separate desktop frames at v1 (CR-002).
                  Primary navigation at v1 is a BOTTOM TAB BAR on mobile:
                    Feed · Search · Library · Profile
                  Top app bar carries logo + avatar only.

Brand voice:      Direct. No marketing fluff. Short sentences. Avoid "leverage",
                  "synergy", "revolutionary". Say "fast", "honest", "useful".
```

---

## 2. Prompt template (per-screen)

> Each prompt below follows this exact shape. Paste the Primer above first, then the per-screen block.

```
[SCREEN PROMPT]
Screen ID:        SC-XXX
Screen name:      <name>
Platform:         Responsive web — produce desktop (1440px) AND mobile (375px) frames

Purpose:          <one line — why this screen exists>
User:             <persona — what they're trying to do here>

Layout intent:    <spatial structure: header / body / rails / footer / modals>

shadcn components: <named components and where they appear>

Data shown:       <exact fields, in display order, with realistic example values>

Primary actions:  <each action with its result>

States to design (one frame each, light + dark):
                  Default · Empty · Loading (skeleton) · Error · Success

Interaction patterns: <hover, focus, transitions, modal-vs-drawer>

Accessibility:    <form labels, ARIA, keyboard order, error announcements>

Reference patterns: <Linear/Notion/Perplexity/Stripe — what to mirror>

Deliverables:     High-fi Figma frames for every state, light + dark, desktop + mobile.
                  Spec sheet listing tokens used and shadcn component IDs.
```

---

## 3. Screen prompts (one per `SC-XXX`)

### SC-001 — Landing

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-001
Screen name:      Landing
Platform:         Responsive web (1440px desktop + 375px mobile)

Purpose:          Convert anonymous visitors into authenticated users. Communicate the
                  USP (honest, role-specific AI-tool recommendations) in one screenful
                  and route to /login.
User:             Anonymous first-time visitor. May have arrived from search, social,
                  or word-of-mouth. Skeptical of "another AI directory".

Layout intent:    Single column, vertical scroll. Above-the-fold hero (~85vh).
                  Sections: hero · sample recommendations preview · how-it-works (3 steps)
                  · testimonial / social proof · footer.

shadcn components: Button (primary "Get started", secondary "Sign in"), Card (sample
                   recommendations), Badge (free/paid tag), Separator (between sections).

Data shown:
  - Hero headline:    "Which AI tool is actually worth using for your work?"
  - Hero subhead:     "Skip the directories. Tell us your role; we'll show you the
                      handful of AI tools that earn their place in your day."
  - Hero meta:        "Honest scores · 40+ tools curated · No paid placement"
  - Primary CTA:      "Get started" (→ /login)
  - Secondary CTA:    "Sign in" (top-right of nav)
  - Sample cards (3): For Frontend Developer / Project Manager / Performance Marketer
                      Each card: tool name, category tag, three score bars, 1-line "Why
                      this", "Free" or "$X/mo" tag. Static content — illustrative only.
  - How it works (3 steps): "1. Tell us your role" · "2. Pick the tasks that eat your
                            day" · "3. See only the AI tools worth using"
  - Footer:           Logo, About, Privacy, Terms, X handle.

Primary actions:
  - Click "Get started" → /login
  - Click "Sign in" (nav) → /login
  - Anchor click "How it works" → smooth scroll to section

States to design: Default only (this is a public marketing page, no async loads).
                  Mobile variant collapses 3-column "how it works" into stacked rows.

Interaction patterns:
  - Hero CTA hover: subtle lift (translateY -1px), shadow-md.
  - Sample cards: static, NOT clickable on landing — they're previews, not real product.
  - Smooth scroll on anchor.
  - Sticky top bar on scroll past 64px.

Accessibility:    Semantic <h1> on headline, <h2> on section heads. CTA is a real
                  <a href="/login"> styled as Button. Skip link to main content.
                  Color contrast verified on both light and dark.

Reference patterns: Linear's homepage (density, hero typographic restraint),
                    Stripe's "How it works" three-column band, Perplexity's card
                    aesthetic on the sample previews.

Deliverables: Light + dark variants, desktop (1440) + mobile (375).
              Spec sheet of tokens + shadcn IDs used.
```

### SC-002 — Login / Sign up

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-002
Screen name:      Login / Sign up
Platform:         Responsive web (1440 + 375)

Purpose:          Authenticate via Clerk hosted widget. First non-public screen.
User:             Anonymous visitor who clicked "Get started" or hit any auth-gated
                  route while logged out.

Layout intent:    Two-column on desktop (~50/50): left = brand panel (logo, headline,
                  subhead, optional rotating "what you'll get"), right = Clerk widget
                  centered in a card. Mobile collapses to a single column with brand
                  panel stacked on top.

shadcn components: Card (the auth widget container), Separator ("or"), Button (Google,
                   GitHub, Magic link).

Data shown:
  - Brand panel: Logo, headline "Welcome to ai-hunt", subhead "Find the AI tools that
                 earn their place in your day."
  - Auth options (Clerk):
      [Google logo] Continue with Google
      [GitHub logo] Continue with GitHub
      ────────── or ──────────
      Email input + "Send magic link" button
  - Micro-copy below: "We never sell your data. See our privacy policy."
  - Privacy + Terms links

Primary actions:
  - Click "Continue with Google" → Clerk OAuth flow
  - Click "Continue with GitHub" → Clerk OAuth flow
  - Submit email → Clerk magic-link, transitions to "Magic link sent" success state

States to design (each in light + dark):
  - Default
  - Submitting (button shows spinner; inputs disabled)
  - Error (invalid email, OAuth cancelled — inline error in red, focus returns to input)
  - Magic-link-sent (success: "Check your inbox at <email>" with envelope icon and
                    "Resend" link after 30s)

Interaction patterns:
  - All buttons full-width on mobile. Equal weight on the two OAuth options.
  - Magic-link form auto-focuses the email input.
  - Pressing Enter submits.

Accessibility:    Real <form>, autocomplete="email", aria-live region for the success
                  banner. Error text linked to input via aria-describedby.

Reference patterns: Vercel's login screen aesthetic (dark, minimal, balanced columns).
                    Clerk's default styling but in OUR brand chrome — override
                    Clerk theme variables to match indigo + neutrals.

Deliverables: Light + dark, desktop + mobile, all 4 states.
              Note in spec sheet: which Clerk theme variables to override and to what.
```

### SC-003 — Onboarding step 1 (Department)

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-003
Screen name:      Onboarding step 1 — Department
Platform:         Responsive web (1440 + 375)

Purpose:          Capture which department the user works in. First step of the 4-step
                  Profile wizard.
User:             Authenticated, no Profile yet. Just landed from /login.

Layout intent:    Centered single column, max-width ~960px. Sticky top:
                  thin progress bar (1/4 filled, indigo) + "Step 1 of 4". Headline
                  ~32px. Below: 14 department cards in a 4-column grid (desktop) /
                  2-column (tablet) / 1-column (mobile). No primary nav — distraction-free.

shadcn components: Card (each department), Progress (top bar). NO Button at the bottom —
                   selecting a card auto-advances after 200ms.

Data shown:
  - Headline: "What do you do?"
  - Subhead:  "Pick the area that best fits your work. Don't overthink it — you can
              change this anytime."
  - 14 cards, each: icon + label + 1-line micro-description:
      Software Development, Project Management, Marketing, Design, HR, Finance,
      Sales, Operations, Content Creation, Customer Support, Legal, Data Analytics,
      Students, Founders / Startup Teams

Primary actions:
  - Tap card → 200ms checkmark animation → auto-advance to SC-004

States to design:
  - Default (light + dark)
  - Hover (card border becomes indigo, micro-lift)
  - Selected (indigo fill on icon, checkmark, 200ms)
  - Submitting (spinner over selected card)

Interaction patterns:
  - Cards are real <button>s, keyboard reachable.
  - Arrow keys navigate the grid.
  - Enter / Space selects.

Accessibility:    Each card has aria-label combining icon + label + description.
                  Progress bar has role="progressbar", aria-valuenow, aria-valuemax.

Reference patterns: Linear's onboarding "what's your role" step. Stripe Atlas's
                    multi-step form. Notion's first-launch persona pickers.

Deliverables: Light + dark, desktop + mobile, all states.
```

### SC-004 — Onboarding step 2 (Role)

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-004
Screen name:      Onboarding step 2 — Role
Platform:         Responsive web (1440 + 375)

Purpose:          Capture the user's specific role inside the chosen department.
User:             Authenticated, mid-onboarding, just picked a department.

Layout intent:    Same scaffold as SC-003 — sticky progress (2/4), centered column.
                  Body: title, subhead, then a grid of role chips (medium pills), then
                  an "Other" expandable input. Footer: "Back" (text button) + "Continue"
                  (primary, disabled until selection).

shadcn components: Badge / pill (role chips), Input (Other), Button (Back, Continue),
                   Progress.

Data shown:       (Examples per department; designer should produce one frame for
                  Software Development as canonical; others rendered with same pattern)
  - Headline:    "What's your role?"
  - Subhead:     "Helps us tune which tools land in your dashboard."
  - Role chips (Software Dev example):
      Frontend · Backend · Full Stack · DevOps · QA · AI Engineer · Mobile · Data Eng
  - "Other" chip last, expands to a labelled text input

Primary actions:
  - Tap a chip to select (single-select; tapping a different chip swaps)
  - Tap "Other" to reveal text input
  - "Continue" (disabled until selection) → SC-005
  - "Back" → SC-003

States to design: Default · Has-selection · "Other" expanded with text input ·
                  Submitting · Error (empty Other text submitted)

Interaction patterns:
  - Chips have a clear pressed/selected state (indigo fill, white text).
  - "Other" input slides in 150ms, focuses automatically.
  - Continue button anchored bottom on mobile (sticky), inline on desktop.

Accessibility:    role="radiogroup" on the chip set, aria-checked on each chip.
                  "Other" input gets aria-label="Specify your role".

Reference patterns: Notion's persona picker, Linear's team-size step.

Deliverables: Light + dark, desktop + mobile, all states. Render at least the SDE
              variant; document that the same pattern applies for other 13 departments.
```

### SC-005 — Onboarding step 3 (Tasks)

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-005
Screen name:      Onboarding step 3 — Tasks
Platform:         Responsive web (1440 + 375)

Purpose:          Capture which daily tasks consume the user's time. Multi-select.
User:             Authenticated, mid-onboarding.

Layout intent:    Same scaffold (progress 3/4). Multi-select chip cloud, ~10–15 chips,
                  arranged in soft rows. Live counter "N selected" near "Continue".

shadcn components: Badge / Toggle pill, Button, Progress.

Data shown:
  - Headline:    "What tasks consume most of your time?"
  - Subhead:     "Pick everything that applies. The more accurate, the better the recs."
  - Chip examples (role-dependent; SDE example):
      Writing code · Debugging · Code review · Architecture/design · Refactoring ·
      Writing tests · Reading docs · Pair programming · Investigating bugs · Build/CI ·
      Sprint planning · Writing docs · Reviewing PRs · Onboarding new repos
  - Live counter: "3 selected"

Primary actions:
  - Toggle chips (multi-select)
  - "Continue" enabled when ≥1 chip selected → SC-006
  - "Back" → SC-004

States to design: Default (zero selected, Continue disabled) · Has-selection
                  · Submitting · Error (zero selected & user clicked Continue)

Interaction patterns:
  - Chip toggle: 100ms fill animation. Selected chips have indigo fill + checkmark.
  - Long-press or shift-click selects multiple in a region (desktop only, optional).

Accessibility:    role="group" on the chip cloud, aria-label="Select tasks". Each chip
                  is a checkbox <button> with aria-pressed.

Reference patterns: Linear's filter chips, Notion AI's "what do you want to write"
                    multi-select.

Deliverables: Light + dark, desktop + mobile, all states.
```

### SC-006 — Onboarding step 4 (Priorities)

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-006
Screen name:      Onboarding step 4 — Priorities
Platform:         Responsive web (1440 + 375)

Purpose:          Capture what the user values. Used as scoring weights.
                  Final step — submitting writes the Profile and triggers
                  the first recommendation computation.
User:             Authenticated, mid-onboarding.

Layout intent:    Same scaffold (progress 4/4). 8 priority chips in a 2-column grid
                  (desktop) or single column (mobile). Each chip has an icon + label.
                  Submit button reads "See my recommendations" — bigger and indigo.

shadcn components: Toggle (the chips), Button (large primary submit), Progress.

Data shown:
  - Headline: "What matters most to you?"
  - Subhead:  "We use this to weight which tools rise to the top."
  - 8 chips with icons:
      Save time · Improve quality · Reduce manual work · Automation ·
      Team collaboration · Better creativity · Faster coding · Better productivity

Primary actions:
  - Toggle chips (multi-select; ≥1 required)
  - "See my recommendations" (large indigo) → SC-007 with computed recs
  - "Back" → SC-005

States to design: Default · Has-selection · Submitting (button shows spinner +
                  "Crunching your matches…") · Success-transition (200ms fade-in
                  of dashboard)

Interaction patterns:
  - The submit button feels celebratory but restrained — slight pulse on enabled state.
  - Avoid confetti or marketing-y animations.

Accessibility:    Same as SC-005. Live region announces "N priorities selected".

Reference patterns: Linear's "what matters to your team" priorities step.

Deliverables: Light + dark, desktop + mobile, all states.
```

### SC-007 — Personalized dashboard

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-007
Screen name:      Personalized dashboard
Platform:         Responsive web (1440 + 375)

Purpose:          The product's main surface. Show ranked AI tools genuinely worth
                  the user's time, with transparent rationale.
User:             Authenticated user with a Profile. Visits this screen daily/weekly.

Layout intent:    Top bar (logo, search bar, primary nav: Collections / News /
                  Bookmarks, avatar menu). Below: page header "AI Tools Actually
                  Worth Using For You" + Profile summary chip ("Frontend Developer ·
                  4 tasks · 3 priorities · Edit"). Body: 3-column grid of tool cards
                  on desktop (2-col tablet, 1-col mobile), six top cards above
                  "More worth considering" section. Right rail (desktop only,
                  collapsible): smart filters (category, free/paid, score thresholds).
                  Floating AI assistant launcher bottom-right.

shadcn components: Card, Badge, Button, Tooltip (hover scores), Tabs (sort options),
                   ScrollArea (right rail), Sheet (mobile filters drawer), Avatar
                   (top bar), DropdownMenu (avatar menu), Input (search bar).

Data shown:
  - Top bar: ai-hunt logo · Cmd-K-style search input "Search 40+ tools…" ·
             Collections · News · Bookmarks · Avatar (initial)
  - Page title: "AI Tools Actually Worth Using For You"
  - Profile chip: "Frontend Developer · 4 tasks · 3 priorities · Edit"
  - Sort tabs: "Best match" (default) · "Highest trust" · "Highest productivity" ·
               "Free first"
  - 6 tool cards (top) — each:
      • Logo + tool name (mono)            • Category tag        • Pricing tag
      • One-line "Best for"                • One-line "Why this — for YOU" rationale
      • Three score bars (Trust / Productivity / Ease) with numbers
      • Bookmark icon (top-right)          • External link arrow
      • "Why this?" expand chevron         • Optional "Overhyped" badge (warning)
  - Below: "More worth considering" — same card shape, slightly muted
  - Right rail: Filter sections (Category checkboxes, Free/Paid radio, Score
                threshold sliders, "Reset filters" link)

Primary actions:
  - Click card → SC-008
  - Click bookmark → toggle bookmarked state (toast: "Saved")
  - Click "Why this?" → expands inline panel showing role/task/priority match
    breakdown, score contributions, and the 1-2 sentence editorial line
  - Click "Edit" on profile chip → SC-015
  - Click "Compare" (multi-select) → SC-009
  - Type in search bar → inline autocomplete dropdown (Typesense)
  - Open assistant → SC-017 panel slides in from right

States to design (light + dark):
  - Default with 6+ cards
  - Loading skeleton (shimmer cards)
  - Empty (zero recs above 0.15 — should be rare; show editorial fallback "We're
           tuning the catalog for your role — try the collections meanwhile" with
           CTA to /collections)
  - Why-this expanded (one card expanded showing the rationale panel)
  - Filter applied (right rail with applied filters showing)

Interaction patterns:
  - Cards are 12px radius, 1px border, shadow-sm. On hover: border becomes indigo,
    shadow-md, micro-lift -1px.
  - Score bars are 4px tall, neutral track + indigo fill, mono digits aligned right.
  - Bookmark icon morphs filled/outlined; uses indigo when filled.
  - Multi-select compare: hold Shift while clicking cards adds to a tray that pops
    up at bottom with "Compare 3 tools".

Accessibility:    Each card is a real <a href="/tools/{slug}"> with aria-label
                  combining name + category + scores. Bookmark button has aria-pressed.
                  Score bars have role="meter".

Reference patterns: Linear's issue list density, Perplexity's source cards (compact
                    info + meta), Stripe's "Best for" tagging style.

Deliverables: Light + dark, desktop + mobile, all states (5 designs × 4 = 20 frames).
              Hover and "Why this?" expanded states should be designed too.
```

### SC-008 — Tool detail

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-008
Screen name:      Tool detail
Platform:         Responsive web (1440 + 375)

Purpose:          Full context on one AI tool so the user can decide without leaving
                  the site.
User:             Authenticated user evaluating a specific tool.

Layout intent:    Top bar (same as SC-007). Below: a 2-column desktop layout —
                  left (~70%) main content, right (~30%) sticky sidebar with scores +
                  quick actions. Mobile collapses to single column with sticky CTA bar
                  bottom.

shadcn components: Card, Tabs (Description / Pricing / Reviews / Alternatives),
                   Badge, Button, Avatar (review authors), Separator, Tooltip.

Data shown:
  - Hero band: Logo + Name (display 32px, mono) · Category tag · Free/Paid tag ·
               (optional) "Overhyped" warning badge
  - Below hero: 1-line tagline + 3 sentence summary
  - Tabs:
      Description: full description, screenshots (1–3 thumbnails), pros (3+ bullets),
                   cons (2+ bullets)
      Pricing:     pricing tiers table — Tier name, monthly cost, annual cost,
                   what's included
      Reviews:     average rating + bar chart of 1–5 stars distribution; review list
                   with avatar, stars, productivity-gain hours, text, date; "Add review"
                   CTA opens SC-016
      Alternatives: 3–5 cards (same shape as SC-007 cards, slightly compact)
  - Sticky right rail (desktop):
      • Three score bars (Trust / Productivity / Ease) with numbers
      • "Best for: <tags>" line
      • Bookmark button (large, full width)
      • Compare with… (opens picker)
      • "Visit website" primary CTA (indigo, full width, external)
      • Last reviewed by editorial: <date>
      • Methodology link → /about/scoring
  - Mobile sticky bottom bar: Bookmark + Visit website

Primary actions:
  - Bookmark / unbookmark
  - Visit website (external, target="_blank", rel="noopener")
  - Add review → SC-016 modal
  - Open alternative → SC-008 with new slug
  - Compare → SC-009

States to design (light + dark):
  - Default (with all data)
  - Loading skeleton
  - Not-found (slug doesn't exist) — friendly 404 inline
  - Bookmarked (icon filled, button text "Saved")
  - Reviews tab — empty state ("No reviews yet — be the first")
  - "Overhyped" badge state (yellow/amber tag with tooltip explaining why)

Interaction patterns:
  - Tabs animate underline 200ms.
  - Sticky right rail stays in view as main content scrolls.
  - Score bar tooltips show methodology blurb on hover.
  - "Visit website" includes a tiny external-link icon.

Accessibility:    Tabs use role="tablist". Score meters role="meter". Mobile bottom
                  bar uses position: sticky, bottom: 0, with safe-area-inset.

Reference patterns: Stripe Docs left-rail style, Perplexity sources page, Linear
                    settings detail page.

Deliverables: Light + dark, desktop + mobile, all states. Each tab as its own
              variant frame.
```

### SC-009 — Side-by-side comparison

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-009
Screen name:      Side-by-side comparison
Platform:         Responsive web (1440 + 375)

Purpose:          Help the user decide between 2–4 tools at a glance.
User:             Authenticated user comparing tools.

Layout intent:    Top bar. Below: a horizontally scrollable comparison table.
                  Left column is sticky labels ("Category", "Best for", "Pricing",
                  "Trust", "Productivity", "Ease", "Pros", "Cons", "Alternatives",
                  "Bookmark"). 2–4 tool columns to the right. Mobile turns the table
                  into a swipeable card stack with the sticky-label vertical layout.

shadcn components: Table, Card, Badge, Button, ToggleGroup (add another tool picker).

Data shown:       (per tool column)
  - Logo + name + slug (mono small)
  - Category tag
  - Best-for line
  - Pricing summary (e.g., "Free / $20-pro / $50-team")
  - Three score bars
  - Pros (top 3, bullets)
  - Cons (top 2, bullets)
  - Alternatives: 2 small linked names
  - "Add to bookmarks" button (small)
  - "Remove from comparison" × in column header

Primary actions:
  - Click "+ Add tool" → opens picker (typeahead + recent recs)
  - Remove a column
  - Click any tool name → SC-008
  - Bookmark per column

States to design (light + dark):
  - Default with 2 tools
  - Default with 4 tools (max)
  - 1 tool (minimum-not-met) — show big "Add another tool to compare" picker
  - Max-reached (4 tools, "+" disabled with tooltip)
  - Loading skeleton

Interaction patterns:
  - Sticky first column on horizontal scroll (desktop). Sticky tab pills on top of
    each column on mobile swipe.
  - Score bars aligned across columns for visual diff.
  - When a row differs significantly (e.g., one is free, others paid), subtle
    indigo highlight on the differing cells.

Accessibility:    Use real <table> with proper <thead>/<tbody>/<th scope>. On mobile
                  switch to role="region" with swipe instructions for screen readers.

Reference patterns: Stripe pricing comparison, Linear plan comparison.

Deliverables: Light + dark, desktop + mobile, all states.
```

### SC-010 — Search results

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-010
Screen name:      Search results
Platform:         Responsive web (1440 + 375)

Purpose:          Find tools across the catalog by name, category, or keyword.
                  Used when user wants to look beyond their personalized dashboard.
User:             Authenticated user searching.

Layout intent:    Top bar with the search input expanded and active. Below: result
                  count + applied-filter chips. Body: result cards (same shape as
                  SC-007 but without "Why this — for YOU"). Right rail (desktop):
                  filters (Category, Free/Paid, Score thresholds, Sort).

shadcn components: Input (large with icon), Badge (filter chips), Card, Slider
                   (score thresholds), Checkbox (categories), RadioGroup (free/paid).

Data shown:
  - Query echo: "Showing 14 results for 'video editing'"
  - Applied filters as removable chips
  - Result cards
  - Empty state: "No tools match. Try removing a filter or using broader terms."

Primary actions:
  - Refine query (typeahead in top bar)
  - Apply / remove filters
  - Click result → SC-008
  - "Compare these" CTA when ≥2 selected

States to design (light + dark):
  - Typing (debounced, dropdown showing top 5 matches inline)
  - Results list
  - No results
  - Filter sheet open (mobile)

Interaction patterns:
  - Typeahead dropdown shows in <200ms (NFR-3). Each suggestion is keyboard reachable.
  - Filter chips animate in/out 150ms.

Accessibility:    role="search" on the form. Live region announces "14 results for…"
                  on query change.

Reference patterns: Linear's command palette typeahead, Stripe's docs search.

Deliverables: Light + dark, desktop + mobile, all states.
```

### SC-011 — Collections index

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-011
Screen name:      Collections index
Platform:         Responsive web (1440 + 375)

Purpose:          Browse curated themed lists.
User:             Authenticated user wanting to explore beyond their personalized recs.

Layout intent:    Top bar. Page header. Body: 3-column grid (desktop) of larger
                  collection cards.

shadcn components: Card (large), Badge.

Data shown:       (≥8 collections)
  Per card: collection name (display 24px), 1-line editorial intro, 3 sample tool
            logos in a row, count ("12 tools"), arrow icon.
  Collections:
    - Best for Startups
    - Best for Students
    - Best for Coding
    - Best for Content Creators
    - Best Free Tools
    - Best Premium Tools
    - Most Trusted
    - Recently Added

Primary actions:
  - Click a card → SC-012

States to design: Default · Loading skeleton

Interaction patterns:
  - Cards have a subtle gradient edge in the upper-left in indigo (the only place
    we use gradient — on these large hero cards). Restraint: 6° tilt of the gradient,
    very subtle, ≤8% indigo.
  - Hover: card lifts -2px, shadow-md.

Accessibility:    Each card is <a href="/collections/{slug}"> with aria-label of
                  the collection name + count.

Reference patterns: Notion templates gallery, Linear's roadmap categories.

Deliverables: Light + dark, desktop + mobile, all states.
```

### SC-012 — Collection detail

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-012
Screen name:      Collection detail
Platform:         Responsive web (1440 + 375)

Purpose:          Show all tools in one curated collection.
User:             Authenticated user exploring a theme.

Layout intent:    Top bar. Hero band (collection title 32px, editorial intro 1
                  paragraph). Below: tool card grid (same shape as SC-007).
                  Right rail (desktop): filter chips scoped to this collection.

shadcn components: Card, Badge, Button, Tabs (sort).

Data shown:
  - Collection title + 1-paragraph editorial intro (e.g., "Six tools we'd actually
    pay for if we were starting a company today.")
  - Tool cards (same as SC-007)
  - Filter chips (categories, free/paid)
  - Sort tabs

Primary actions:
  - Click tool → SC-008
  - Bookmark
  - Compare (multi-select)
  - Filter

States to design: Default · Loading · Empty (collection has zero published tools yet)

Interaction patterns: Same as SC-007 cards.

Accessibility: Same as SC-007.

Reference patterns: Notion templates detail, Linear roadmap drill-down.

Deliverables: Light + dark, desktop + mobile, all states.
```

### SC-013 — News feed

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-013
Screen name:      News feed
Platform:         Responsive web (1440 + 375)

Purpose:          Daily curated feed of newly launched useful AI tools.
User:             Power user staying current.

Layout intent:    Top bar. Two-column on desktop: left (~70%) list of news items,
                  right (~30%) "On our radar" sidebar (3 upcoming items, smaller).
                  Mobile single column.

shadcn components: Card (news row), Badge (useful-label), Avatar (source).

Data shown:       (per news item)
  - Title (display 18px)
  - Summary (1–2 lines, body)
  - Launched-date (small mono)
  - Source link (with favicon)
  - "Useful?" gate badge:  Yes (green) / Skeptical (amber) / Overhyped (red)
  - Tool slug link if catalogued (chip with → to /tools/{slug})
  - Footer of item: "Mark I tried it" + "Share"

Primary actions:
  - Click source → external (new tab)
  - Click tool slug → SC-008
  - Mark "I tried it"

States to design: Default · Loading more (infinite scroll skeleton at bottom) · Empty

Interaction patterns:
  - Infinite scroll loads next batch at 80% bottom.
  - Useful-label badges have small icons; not just color.

Accessibility: Each item is <article>. Useful-label has text + icon, not color alone.

Reference patterns: Hacker News density with Linear typography. Perplexity Discover.

Deliverables: Light + dark, desktop + mobile, all states.
```

### SC-014 — Bookmarks

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-014
Screen name:      Bookmarks
Platform:         Responsive web (1440 + 375)

Purpose:          User's saved tools across sessions.
User:             Returning user reviewing tools they've saved.

Layout intent:    Top bar. Header "Your bookmarks" + count + sort tabs.
                  Body: same card grid as SC-007.

shadcn components: Card, Badge, Tabs (sort: Recently saved / Highest score / A–Z).

Data shown:
  - Tool cards (same as SC-007)
  - Empty state: "No bookmarks yet — saved tools land here. Browse the dashboard."
    with CTA to /dashboard

Primary actions:
  - Click tool → SC-008
  - Remove bookmark (×)
  - Compare bookmarked tools

States to design: Default (with cards) · Empty · Loading

Interaction patterns: Same as SC-007 cards.

Accessibility: Same as SC-007.

Reference patterns: Linear "your tasks" view.

Deliverables: Light + dark, desktop + mobile, all states.
```

### SC-015 — Account & profile management

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-015
Screen name:      Account & profile management
Platform:         Responsive web (1440 + 375)

Purpose:          Let the user edit Profile, manage their account, log out, or
                  delete the account.
User:             Authenticated user.

Layout intent:    Top bar. Centered single column (max ~720px). Sectioned with
                  Separators: Account · Profile · Activity · Danger zone. Each
                  section title 18px, body cards 12px radius.

shadcn components: Card, Input, Select, Button (primary/secondary/destructive),
                   Separator, AlertDialog (delete confirm), Badge.

Data shown:
  - Account: email (read-only), sign-in method (Google / GitHub / Email),
             last login, "Log out" button
  - Profile (editable, save inline):
      Department (Select) · Role (Select scoped) · Tasks (multi-Toggle) ·
      Priorities (multi-Toggle)
      Footer note: "Saving will re-rank your dashboard. You won't have to redo onboarding."
  - Activity: Bookmarks count (link → /bookmarks), Reviews count (link → /reviews)
  - Danger zone (red border):
      "Delete my account" — opens AlertDialog with
      "This permanently deletes your profile, bookmarks, and reviews within 30 days.
       Type your email to confirm." → input → "Delete account" destructive button

Primary actions:
  - Edit + save profile field (inline; auto-saves on blur for chips, on Save for selects)
  - Log out → SC-001
  - Delete account → confirmation flow → SC-001

States to design (light + dark):
  - Default (read mode)
  - Editing a field
  - Saving
  - Save success (subtle toast)
  - Save error
  - Delete confirmation dialog
  - Delete pending (banner: "Account scheduled for deletion in 30 days. Cancel anytime.")

Interaction patterns:
  - Profile edits feel non-modal — inline saves, no full-page form.
  - Danger zone visually segregated: red-tinged border, padding, an "are you sure"
    dialog with typed-confirmation gate.

Accessibility:    AlertDialog uses aria-modal, focus traps, Esc to close.
                  Toast uses aria-live="polite".

Reference patterns: Stripe Settings, Linear Settings, Vercel account.

Deliverables: Light + dark, desktop + mobile, all states.
```

### SC-016 — Add review (modal)

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-016
Screen name:      Add review (modal)
Platform:         Responsive web (1440 + 375)

Purpose:          Let an authenticated user post a review on a tool detail page.
User:             Authenticated user on SC-008 who clicked "Add review".

Layout intent:    Modal dialog (Dialog component), max-width 480px on desktop,
                  full-screen sheet on mobile. Title: "Review <tool name>". Body:
                  star picker, text area, optional productivity-gain numeric.
                  Footer: Cancel + Post review.

shadcn components: Dialog / Sheet, Star input (custom), Textarea, Input (number),
                   Button.

Data shown:
  - Star picker (1–5)
  - Textarea (placeholder: "What worked? What didn't? Be specific.")
  - Character counter (min 20, per BR-9)
  - Optional: "Productivity gain" — numeric "hours/week saved"
  - Inline rule note: "Reviews under 20 chars or with banned words are auto-rejected."

Primary actions:
  - Set stars → required
  - Type review (≥20 chars enforced)
  - Optional productivity gain
  - Submit → modal closes, review appears on SC-008

States to design:
  - Default (empty)
  - Has-content (Post enabled)
  - Submitting (Post shows spinner; inputs disabled)
  - Success (modal closes, toast on SC-008)
  - Error: "Too short" inline · "Banned word" inline · network error banner

Interaction patterns:
  - Stars are keyboard navigable (left/right arrows).
  - Textarea grows up to 4 lines then scrolls.
  - Esc closes the dialog; tab order trapped inside.

Accessibility:    role="dialog", aria-modal. Stars are a radiogroup with aria-label
                  "Rating: 1 to 5 stars".

Reference patterns: Linear's feedback dialog, GitHub's review dialog.

Deliverables: Light + dark, desktop modal + mobile sheet, all states.
```

### SC-017 — AI assistant panel

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-017
Screen name:      AI assistant panel
Platform:         Responsive web (1440 + 375)

Purpose:          Persistent floating chat assistant that answers
                  "Which AI helps with X?" with catalog-grounded responses.
User:             Authenticated user on any auth-gated screen.

Layout intent:    Floating launcher button, bottom-right (offset 24px from edges).
                  Click → side panel slides in from right (desktop, 420px wide) or
                  bottom sheet (mobile, 90vh tall). Panel: header (assistant avatar
                  + name + close), conversation scroll area, input at bottom.

shadcn components: Sheet / Drawer, Button, Textarea (auto-grow input), Avatar,
                   Tooltip.

Data shown:
  - Header: small assistant avatar + "Tool assistant" + close × ; below header in
            small text the user's role-aware suggested prompts (3 chips), e.g.,
            for Frontend Dev: "What's the best AI for code review?" /
            "Which AI catches Tailwind class typos?" / "ChatGPT vs Claude for refactoring?"
  - Conversation: alternating user/assistant message bubbles. Assistant bubbles
                  show streaming token cursor. Tool mentions in assistant
                  responses are linkified to /tools/{slug} chips.
  - Bottom input: textarea + send button, with keyboard hint "↵ to send, ⇧↵ for newline"
  - Status indicator (top-right): rate-limit dot or cap-reached banner

Primary actions:
  - Send a question (returns streaming SSE response)
  - Click a tool mention chip → SC-008
  - Click suggested prompt → fills input
  - Clear conversation

States to design (light + dark):
  - Closed (just the floating button — design the button itself)
  - Open empty (welcome message + suggested prompt chips)
  - Open with conversation (showing 4–6 messages)
  - Assistant streaming (token cursor)
  - Rate-limited ("You've hit 20 messages this hour. Resets at 4:30 PM.")
  - Cap-reached ("AI assistant is resting until tomorrow — but here are the
    top 3 deterministic recs for your question:" + 3 small cards)
  - Error ("Something broke. Try again?")

Interaction patterns:
  - Floating button has indigo background, white icon, shadow-md. On hover,
    micro-rotate 6° on the icon, lift -1px.
  - Panel slides in 200ms easeOut.
  - Tool mention chips are inline, indigo border, small.
  - Esc closes the panel.

Accessibility:    Floating button is a real <button> with aria-label="Open AI
                  assistant". Panel is role="complementary", aria-label="Tool
                  assistant". Conversation uses role="log" with aria-live="polite".

Reference patterns: Intercom messenger restraint, Vercel AI SDK chatbot,
                    Linear's AI agent panel (when it ships).

Deliverables: Light + dark, desktop + mobile, all 7 states above.
```

### SC-018 — Error / 404 / 500

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from §1]

[SCREEN PROMPT]
Screen ID:        SC-018
Screen name:      Error / 404 / 500
Platform:         Responsive web (1440 + 375)

Purpose:          Friendly fallback for missing routes or server errors.
User:             Anyone who hit a broken link or a 500 from backend.

Layout intent:    Centered single column, vertical-centered viewport. Brand mark
                  small at top. Headline. 2-line description. CTA button.

shadcn components: Button (primary).

Data shown:
  - 404 variant:
      Headline: "Page not found"
      Subhead:  "The link is wrong, or the page moved. No big deal."
      CTA:      authenticated → "Back to dashboard" (→ /dashboard)
                anonymous → "Back to home" (→ /)
  - 500 variant:
      Headline: "Something broke"
      Subhead:  "We caught the error. Try again, or head back."
      CTA:      same logic as 404
      Below CTA: monospace small text "Error ID: <sentry-id>" with copy button

Primary actions:
  - Click CTA → safe route

States to design: 404 · 500

Interaction patterns: Restrained — no animations, no illustrations. The error page
                      should feel calm.

Accessibility:    Real <h1> on the headline. CTA is a real <a>.

Reference patterns: Vercel 404, Linear 404 (terse, calm).

Deliverables: Light + dark, desktop + mobile, both variants.
```

## 4. Where to save outputs

Once designers / AI design tool produce frames, save into `../designs/` with this
convention:

```
designs/
  SC-001/
    web/desktop/
    web/mobile/
    SPEC.md             ← tokens used, shadcn IDs, notes
  SC-002/
  ...
```

Then reference them in `04a_design.md`.

## 5. Prompt-tuning notes

- Keep style guidance ("Linear-style data-dense") in the Primer, not in each screen prompt — avoids drift.
- Indigo is for emphasis only. If a designer floods the screen with indigo, push back.
- The "data shown" section per prompt should always carry realistic example values (real tool names, real role labels) — abstract placeholders produce abstract designs.
- Always require both light AND dark variants up front. Asking for dark mode after the fact produces inconsistent token use.
- Resist illustrations and stock imagery. The product personality is editorial restraint.
- For state coverage, designer should produce one frame per state listed — do not let "default + 'we'll figure out empty later'" slip through.

## 6. Open items

- [ ] **EMPTY-DASH-01** (carried from

## Sign-off

- **Reviewer:** Cowork 3P
- **Role:** Designer
- **Timestamp:** 2026-06-11T08:44:03Z
- **Status:** ✅ Frozen
- **Notes:** CR-002: Primer updated — brand 'AI Editorial', primary #3525CD, Geist Sans display, mobile-first canonical, bottom-tab IA. §3 heading 'Screen prompts' (validator).

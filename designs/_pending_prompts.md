# Stitch prompts — 4 remaining screens

> Paste each block (Primer + Screen Prompt) into Stitch one at a time.
> When Stitch returns frames, drop them into:
>   `outputs/ai-hunt/stitch_prompt_to_design_engine/<folder>/screen.png` + `code.html`
>
> Then we'll open CR-003 to land all 10 new screens (the 6 in your last zip + these 4) into 04a Design.

---

## SC-002 — Login / Sign up
**Folder for the response:** `login_signup/`

```
[GLOBAL DESIGN SYSTEM PRIMER]

Brand:           "AI Editorial" — Which AI Tool Is Actually Worth Using For My Work?
                 Project ID stays `ai-hunt`; user-facing brand is "AI Editorial".
Positioning:     Premium, editorial, data-dense AI-tool discovery platform.
                 Honest > hype. Journalism > directory. Print magazine x Linear-IDE.

Brand accent:    Primary indigo #3525CD. Primary container #4F46E5.
                 Surface tint #4D44E3. Hover tint #818CF8.
                 Used for primary CTAs, active tabs, progress, focus rings, key tags.

Surfaces (light): bg #FAF8FF · low #F2F3FF · mid #EAEDFF · high #E2E7FF
Outline:          #C7C4D8
On-surface:       #131B2E    On-surface-variant: #464555
Semantic:         success #16A34A · warning #F59E0B · error #DC2626

Typography:
  Display       Geist Sans 600, -0.02em (display-md 32 / heading-lg 24)
  Body          Inter 400, line-height 1.55 (body-lg 16 / body-sm 14 / caption 12)
  Mono          JetBrains Mono — slugs, scores, dates, shortcuts (data-mono-sm 12)

Spacing:        4 / 8 / 12 / 16 / 24 / 32 / 48 / 64 px only
Radius:         4 chips · 8 buttons/inputs · 12 cards · 16 panels · 999 pills
Shadow:         shadow-sm cards · shadow-md modals · no glass · no glow
Border:         1px solid #C7C4D8 always

Component library: shadcn/ui on Tailwind, Radix primitives.

Style direction:  Editorial, Linear-style data-dense, mobile-first.
                  Tight 12–16px gaps, 24–32px between sections.
                  Restrained color: neutrals dominate, indigo accent for emphasis only.
                  No illustrations, no decorative imagery, no glassmorphism.
                  Sharp, gridlike, slightly editorial.

Dark mode:        First-class. Provide both light and dark variants.
Motion:           150ms easeOut hover/press; 200ms easeOut enter. No bounce/spring.
Accessibility:    WCAG 2.1 AA, 4.5:1 body contrast, 2px indigo focus ring.
Layout:           Mobile canonical 375px. Desktop extends via Tailwind at dev time.
                  Bottom tab bar (Feed / Search / Library / Profile) on authenticated
                  screens; top app bar carries logo + avatar only.
Brand voice:      Direct. No fluff. "fast", "honest", "useful". Avoid "leverage",
                  "synergy", "revolutionary".

[SCREEN PROMPT]
Screen ID:        SC-002
Screen name:      Login / Sign up
Platform:         Mobile-first responsive web (375px)

Purpose:          Authenticate the user via the Clerk hosted widget. First non-public
                  screen. Sets the tone for the whole product.
User:             Anonymous visitor who clicked "Get started" on the landing page,
                  or hit any auth-gated route while logged out.

Layout intent:    Single-column mobile layout. Top: AI Editorial logo (centered or
                  left-aligned, Geist Sans 24px display, indigo on bg #FAF8FF).
                  Below logo: editorial sub-line "Find the AI tools that earn their
                  place in your day."
                  Center: a card with auth options.
                  Below card: privacy + terms links.
                  No bottom tab bar (anonymous screen).

shadcn components: Card (the auth card), Button (Google, GitHub), Separator ("or"),
                   Input (email), Button (Send magic link).

Data shown:
  - Brand mark + sub-line
  - Card heading: "Welcome to AI Editorial"
  - Sub-heading: "Sign in to start hunting tools that work."
  - Continue with Google [G logo + "Continue with Google"]
  - Continue with GitHub [GH logo + "Continue with GitHub"]
  - Separator with "or" text in caption mono
  - Email input (placeholder: "you@editorial.io")
  - Primary button "Send magic link" (full width, indigo container fill)
  - Footer micro-copy: "We never sell your data. See our privacy policy."
  - Footer links: Privacy · Terms · About

Primary actions:
  - Click Google → starts Clerk OAuth, returns to /onboarding (no profile) or /dashboard
  - Click GitHub → same
  - Submit email → magic-link sent, switches to "Magic link sent" state

States to design:
  - Default
  - Submitting (button shows spinner; inputs disabled)
  - Error (invalid email or OAuth cancelled — inline error in red, focus on input)
  - Magic-link-sent SUCCESS state — "Check your inbox at <email>" with envelope
    icon, plus a "Resend" link that becomes active after 30s

Interaction patterns:
  - Equal weight on the two OAuth buttons. Magic-link form below.
  - All buttons full-width on mobile. 8px radius. 1px outline border on outline buttons.
  - Pressing Enter in email input submits magic link.
  - Auto-focus email input on screen load.
  - 200ms easeOut transition between states.

Accessibility:    Real <form>, autocomplete="email" on input. Live region announces
                  the success banner. Error text linked via aria-describedby.

Reference patterns: Vercel's login screen (dark, minimal, balanced), Stripe's hosted
                    sign-in. Clerk's widget but with our brand chrome — override
                    Clerk theme variables (colorPrimary #3525CD, colorBackground #FAF8FF,
                    fontFamily Geist Sans).

Deliverables: Light + dark variants, all 4 states. Mobile 375px canonical.
              Spec sheet listing tokens used and Clerk theme overrides needed.
```

---

## SC-003 — Onboarding step 1 (Department)
**Folder for the response:** `onboarding_department/`

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from SC-002 above]

[SCREEN PROMPT]
Screen ID:        SC-003
Screen name:      Onboarding step 1 — Department
Platform:         Mobile-first responsive web (375px)

Purpose:          Capture the user's department. First step of the 4-step Profile
                  wizard. Selection auto-advances after 200ms (lets the user feel
                  the choice register).
User:             Authenticated user who just signed up; no Profile yet.

Layout intent:    Sticky top: progress bar 1/4 filled in indigo, with "STEP 1 OF 4"
                  in mono caps left and "Onboarding" right-aligned.
                  Below: thin separator.
                  Body: display headline "What do you do?" (display-md-mobile 28px
                  Geist Sans 600, -0.02em). Sub-head body-sm.
                  Then a 2-column grid of 14 department cards.
                  No bottom tab bar (mid-onboarding, distraction-free).

shadcn components: Progress (top bar), Card (each department), no continue button —
                   selection auto-advances.

Data shown:
  - Progress: 1/4 filled, "STEP 1 OF 4 · Onboarding"
  - Headline: "What do you do?"
  - Subhead:  "Pick the area that best fits your work. Don't overthink it — you can
              change this anytime."
  - 14 cards, each: small icon (top-left, indigo), label in heading-sm, 1-line
                    micro-description in caption. Cards have 12px radius, 1px
                    outline border, surface-container-low #F2F3FF background:
      Software Development      "Code, ship, debug."
      Project Management        "Plan, ship, ship again."
      Marketing                 "Acquisition + brand."
      Design                    "Pixels and systems."
      HR                        "People + ops."
      Finance                   "Money + models."
      Sales                     "Pipeline + close."
      Operations               "Run the machine."
      Content Creation          "Words, video, audio."
      Customer Support          "Help fast, help right."
      Legal                     "Contracts + risk."
      Data Analytics            "Numbers tell stories."
      Students                  "Learn faster."
      Founders / Startup Teams  "Wear all hats."

Primary actions:
  - Tap a card → 200ms checkmark animation overlays card → auto-advance to SC-004

States to design:
  - Default (light + dark)
  - Hover (web): card border becomes indigo, micro-lift translateY(-1px), shadow-sm
  - Selected: indigo fill on icon, checkmark, 200ms then advance
  - Submitting: spinner overlay on selected card

Interaction patterns:
  - Cards are real <button>s, keyboard reachable.
  - Arrow keys navigate the grid; Enter/Space selects.
  - 200ms easeOut on all transitions.

Accessibility:    Each card aria-label combines icon + label + description.
                  Progress bar role="progressbar" aria-valuenow=1 aria-valuemax=4.
                  role="radiogroup" wrapping the 14 cards.

Reference patterns: Linear "what's your role" onboarding, Stripe Atlas multi-step
                    form, Notion's first-launch persona pickers.

Deliverables: Light + dark mobile 375px. All 4 states.
```

---

## SC-005 — Onboarding step 3 (Tasks)
**Folder for the response:** `onboarding_tasks/`

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from SC-002 above]

[SCREEN PROMPT]
Screen ID:        SC-005
Screen name:      Onboarding step 3 — Tasks (multi-select)
Platform:         Mobile-first responsive web (375px)

Purpose:          Capture which daily tasks consume the user's time. Multi-select.
                  These tasks become inputs to the recommendation scoring weights.
User:             Authenticated user mid-onboarding (steps 1 + 2 done).

Layout intent:    Same scaffold as SC-004 (Role). Sticky progress bar 3/4.
                  Body: headline + subhead, then a chip cloud of 10–15 task chips.
                  Live counter "N selected" near the Continue button.
                  Footer: outlined "Back" + filled "Continue" (disabled until ≥1
                  chip is selected).

shadcn components: Toggle (multi-select pill chips), Button (Back, Continue),
                   Progress.

Data shown:
  - Progress: 3/4 filled, "STEP 3 OF 4 · Onboarding"
  - Headline: "What tasks consume most of your time?"
  - Subhead:  "Pick everything that applies. The more accurate, the better the recs."
  - Multi-select chips (illustrative for Software Development; pattern repeats per
    role — designer should produce ONE canonical mobile frame using the SDE list):
      Writing code · Debugging · Code review · Architecture / design ·
      Refactoring · Writing tests · Reading docs · Pair programming ·
      Investigating bugs · Build / CI · Sprint planning · Writing docs ·
      Reviewing PRs · Onboarding new repos
  - Live counter near Continue: "3 selected" in caption mono

Primary actions:
  - Toggle chips (multi-select; ≥1 required to enable Continue)
  - "Back" → SC-004
  - "Continue" → SC-006 (priorities)

States to design:
  - Default (zero selected, Continue disabled, counter hidden or "0 selected" muted)
  - Has-selection (≥1 chip selected, Continue enabled, counter live)
  - Submitting (Continue spinner)
  - Error (user clicked Continue with zero selected — inline error "Pick at least
    one task" in error red just above Continue)

Interaction patterns:
  - Chip toggle: 100ms fill animation. Selected = indigo fill + white text +
    small checkmark prefix.
  - Chip border 1px outline-variant when unselected; no border when selected.
  - "Continue" button anchored to bottom of screen on mobile (sticky), 16px from edges.

Accessibility:    role="group" wraps the chip cloud, aria-label="Select tasks".
                  Each chip is a checkbox <button> with aria-pressed.
                  Counter has aria-live="polite".

Reference patterns: Linear filter chips, Notion AI "what do you want to write"
                    multi-select.

Deliverables: Light + dark mobile 375px. All 4 states.
```

---

## SC-006 — Onboarding step 4 (Priorities)
**Folder for the response:** `onboarding_priorities/`

```
[GLOBAL DESIGN SYSTEM PRIMER — paste from SC-002 above]

[SCREEN PROMPT]
Screen ID:        SC-006
Screen name:      Onboarding step 4 — Priorities (final step)
Platform:         Mobile-first responsive web (375px)

Purpose:          Capture what the user values. Used as scoring weights in the
                  recommendation formula. Final onboarding step — submitting writes
                  the Profile and triggers the first dashboard render.
User:             Authenticated user mid-onboarding (steps 1 + 2 + 3 done).

Layout intent:    Same scaffold as SC-005. Sticky progress 4/4 (fully filled).
                  Body: headline + subhead, then 8 priority chips in a compact
                  2-column grid. Each chip has a small icon (left).
                  Footer: outlined "Back" + bigger filled CTA "See my recommendations"
                  (full-width on mobile, indigo container fill, slightly more
                  prominent than the other onboarding Continue buttons — this is
                  the celebratory moment).

shadcn components: Toggle (multi-select chip with icon), Button (Back, large primary
                   submit), Progress (4/4 fully filled).

Data shown:
  - Progress: 4/4 fully filled (entirely indigo), "STEP 4 OF 4 · Onboarding"
  - Headline: "What matters most to you?"
  - Subhead:  "We'll weight which tools rise to the top based on what you pick."
  - 8 chips with icons, in 2 columns:
      ⏱  Save time
      ✨  Improve quality
      ⚙️  Reduce manual work
      🔁  Automation
      👥  Team collaboration
      🎨  Better creativity
      ⚡  Faster coding
      📈  Better productivity
  - Submit button text: "See my recommendations"

Primary actions:
  - Toggle chips (multi-select; ≥1 required)
  - "See my recommendations" (primary submit) → SC-007 with computed recs
  - "Back" → SC-005

States to design:
  - Default (zero selected, submit disabled but visually present, not greyed away)
  - Has-selection (≥1 chip, submit enabled, slight pulse on the enabled state to
    invite the click — restrained, max 4% scale, 1.5s loop, respects prefers-
    reduced-motion)
  - Submitting (button shows spinner + text "Crunching your matches…")
  - Success-transition (200ms fade-out as we route to SC-007)

Interaction patterns:
  - Submit is the celebratory moment — restrained but perceptible. NO confetti,
    NO marketing-y bounces.
  - 200ms fade-out as we transition to SC-007.
  - Chip toggle behavior identical to SC-005.

Accessibility:    Same as SC-005. Live region announces "N priorities selected".
                  Submit button text changes to "See my recommendations" when
                  enabled (already there); aria-live not required for the swap
                  since the button is always present.

Reference patterns: Linear "what matters to your team" priorities step.

Deliverables: Light + dark mobile 375px. All 4 states.
```

---

## After designs come back

For each returned folder, drop the contents into `stitch_prompt_to_design_engine/` and tell me. I'll:

1. Open **CR-003** scoping `04a_design`.
2. Copy each into `designs/SC-XXX/web/mobile/screen.png` (+ `code.html`).
3. Update 04a so the SC entry flips from `🟡 design-pending` to `🟢 designed` with full hand-off notes, interactive elements, and TC-VIS triggers.
4. Re-freeze 04a.
5. Then we're clear to fix the 04b heading bug and run `/tasks-freeze` → `/dev-start`.

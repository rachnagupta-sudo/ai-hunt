import type { Metadata } from "next";
import Link from "next/link";

import { PublicFooter } from "@/components/landing/footer";
import { SampleCard } from "@/components/landing/sample-card";
import { PublicTopBar } from "@/components/landing/top-bar";
import { Button } from "@/components/ui/button";

/**
 * SC-001 — public landing page.
 *
 * Static, server-rendered (per brief). Anonymous-only DOM: no
 * authenticated chrome (bottom tab bar, avatar) per the hand-off note.
 *
 * Sections:
 *   1. Hero       — headline, subhead, two CTAs, value-prop bullets
 *   2. How it works  — 3-step explainer, mirrors the onboarding flow
 *   3. Samples    — 3 illustrative recommendation cards (no auth)
 *   4. Footer     — legal links (BR-11 public allowlist)
 */

export const metadata: Metadata = {
  title: "AI Editorial — Which AI tool is actually worth using?",
  description:
    "Honest, role-specific recommendations for the AI tools genuinely worth your time. Skip the listicles.",
};

const VALUE_PROPS = [
  "Curated, not crowdsourced — every tool is hand-evaluated.",
  "Ranked for your role and daily tasks, not generic categories.",
  "Trust score, productivity impact, and ease of use — visible up front.",
];

const STEPS = [
  {
    n: 1,
    title: "Tell us what you do",
    body: "Department, role, the tasks that consume your day, and what you value. Four steps, under two minutes.",
  },
  {
    n: 2,
    title: "Get a ranked feed",
    body: "We score tools against your profile and show six worth your time — no listicle padding, no pay-for-placement.",
  },
  {
    n: 3,
    title: "Compare, bookmark, decide",
    body: "Side-by-side comparisons, an AI assistant for follow-up questions, and bookmarks that survive across sessions.",
  },
];

const SAMPLE_CARDS = [
  {
    name: "Cursor",
    category: "ide",
    whyForYou: "Matches your daily work: coding, debugging.",
    trust: 88,
    productivity: 92,
    ease: 85,
  },
  {
    name: "Linear",
    category: "project mgmt",
    whyForYou: "Aligned with what you value: save time.",
    trust: 90,
    productivity: 86,
    ease: 94,
  },
  {
    name: "Notion AI",
    category: "notes",
    whyForYou: "Built for full-stack engineers like you.",
    trust: 78,
    productivity: 80,
    ease: 88,
  },
];

export default function Home() {
  return (
    <>
      <PublicTopBar />
      <main>
        <section className="mx-auto max-w-4xl px-6 pb-12 pt-16 text-center sm:pb-16 sm:pt-24">
          <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">
            Which AI tool is actually worth using for your work?
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-base leading-relaxed text-muted-foreground sm:text-lg">
            Stop testing AI tools you found in generic directories. AI Editorial gives you ranked,
            scored picks — honest enough to flag what's overhyped.
          </p>
          <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Button asChild size="lg">
              <Link href="/login" data-testid="cta-get-started">
                Get started
              </Link>
            </Button>
            <Button asChild size="lg" variant="outline">
              <Link href="#how-it-works">How it works</Link>
            </Button>
          </div>
          <ul className="mx-auto mt-12 grid max-w-3xl gap-3 text-sm text-muted-foreground sm:grid-cols-3">
            {VALUE_PROPS.map((v) => (
              <li
                key={v}
                className="rounded-md border bg-muted/40 px-4 py-3 text-left leading-snug"
              >
                {v}
              </li>
            ))}
          </ul>
        </section>

        <section
          id="how-it-works"
          className="mx-auto max-w-5xl px-6 py-16 sm:py-20"
          data-testid="how-it-works"
        >
          <h2 className="text-2xl font-semibold tracking-tight sm:text-3xl">How it works</h2>
          <ol className="mt-8 grid gap-6 sm:grid-cols-3">
            {STEPS.map((s) => (
              <li key={s.n} className="rounded-lg border bg-card p-5 shadow-sm">
                <span className="font-mono text-xs uppercase tracking-wide text-primary">
                  Step {s.n}
                </span>
                <h3 className="mt-2 text-lg font-semibold">{s.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{s.body}</p>
              </li>
            ))}
          </ol>
        </section>

        <section
          className="mx-auto max-w-5xl px-6 py-16 sm:py-20"
          data-testid="sample-recommendations"
          aria-labelledby="samples-heading"
        >
          <h2 id="samples-heading" className="text-2xl font-semibold tracking-tight sm:text-3xl">
            What you'll see
          </h2>
          <p className="mt-2 text-sm text-muted-foreground">
            A snapshot of what the dashboard delivers for a frontend engineer.
          </p>
          <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {SAMPLE_CARDS.map((c) => (
              <SampleCard key={c.name} {...c} />
            ))}
          </div>
        </section>
      </main>
      <PublicFooter />
    </>
  );
}

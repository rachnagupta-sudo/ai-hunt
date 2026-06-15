import type { Metadata } from "next";

import { StaticPage } from "@/components/static-page";

export const metadata: Metadata = {
  title: "About — AI Editorial",
  description:
    "AI Editorial is an honest, role-specific guide to AI tools genuinely worth using for your work.",
};

const LAST_UPDATED = "2026-06-13";

export default function AboutPage() {
  return (
    <StaticPage title="About AI Editorial" lastUpdated={LAST_UPDATED}>
      <section>
        <h2 className="text-xl font-semibold">Why we built this</h2>
        <p>
          Working professionals lose hours every month testing AI tools they find in generic
          directories. Most lists rank by traffic, partnerships, or vibes — not by whether the tool
          earns its place in your day.
        </p>
        <p>
          AI Editorial flips the model: tell us your role, the tasks that consume your time, and
          what you value. We return a ranked, scored list of tools genuinely worth your time — each
          with an honest trust score, productivity impact, ease-of-use rating, and a one-line
          rationale.
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">How recommendations work</h2>
        <p>
          Every tool in our catalog is hand-evaluated by our editors. We score on three dimensions:{" "}
          <strong>trust</strong> (does it do what it claims),
          <strong> productivity impact</strong> (does it actually save you time), and{" "}
          <strong>ease of use</strong> (will you still be using it next week).
        </p>
        <p>
          Your personalised feed combines those editorial scores with how well the tool fits your
          declared tasks, role, and priorities. Tools below a quality floor never appear in your
          feed regardless of category — we'd rather show you fewer cards than waste your time.
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">What we don't do</h2>
        <ul className="list-disc space-y-2 pl-6">
          <li>We don't sell your data.</li>
          <li>We don't take pay-for-placement from vendors.</li>
          <li>We don't pad lists. If we don't trust a tool, it's not in the catalog.</li>
        </ul>
      </section>

      <section>
        <h2 className="text-xl font-semibold">Contact</h2>
        <p>
          Questions, corrections, or tool suggestions: drop a line at{" "}
          <a className="underline" href="mailto:hello@aieditorial.example">
            hello@aieditorial.example
          </a>
          .
        </p>
      </section>
    </StaticPage>
  );
}

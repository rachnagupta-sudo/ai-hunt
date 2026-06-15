import type { Metadata } from "next";

import { StaticPage } from "@/components/static-page";

export const metadata: Metadata = {
  title: "Privacy Policy — AI Editorial",
  description: "How AI Editorial handles your data.",
};

const LAST_UPDATED = "2026-06-13";

/**
 * NOTE: This is a working draft for the dev/staging environment only.
 * Legal copy MUST be reviewed and replaced by counsel before public
 * launch (E07-Th02-S01-T05 is owned by [human] for exactly this reason).
 */
export default function PrivacyPage() {
  return (
    <StaticPage title="Privacy Policy" lastUpdated={LAST_UPDATED}>
      <section className="border-warning bg-warning/10 mb-6 rounded-md border p-4 text-sm">
        <strong>Draft — under legal review.</strong> This document is a placeholder for the v1
        launch. Final copy is owned by counsel and replaces this page before public launch.
      </section>

      <section>
        <h2 className="text-xl font-semibold">What we collect</h2>
        <p>When you sign in we collect:</p>
        <ul className="list-disc space-y-2 pl-6">
          <li>
            <strong>Account email</strong> — used to identify your account and send essential
            service messages. Authentication is handled by Clerk (clerk.com); refer to their privacy
            policy for how Clerk processes your email.
          </li>
          <li>
            <strong>Profile information</strong> — your department, role, daily tasks, and
            priorities, captured during onboarding. Used solely to rank tool recommendations for
            you.
          </li>
          <li>
            <strong>Usage signals</strong> — bookmarks, reviews you choose to post, and aggregate
            engagement data (views, clicks). Reviews are public when posted.
          </li>
        </ul>
      </section>

      <section>
        <h2 className="text-xl font-semibold">What we don't collect</h2>
        <ul className="list-disc space-y-2 pl-6">
          <li>We do not sell your data.</li>
          <li>We do not share your profile with vendors or advertisers.</li>
          <li>
            We do not place tracking cookies for cross-site advertising. The only cookies we set are
            required for authentication (Clerk session) and preference persistence (theme,
            accepted-cookies banner).
          </li>
        </ul>
      </section>

      <section>
        <h2 className="text-xl font-semibold">How long we keep it</h2>
        <p>
          We hold profile and usage data for the lifetime of your account. When you delete your
          account, we soft-delete immediately and hard-delete (with cascading deletion of profile,
          bookmarks, reviews, and assistant conversations) after 30 days. AI assistant message
          history is purged after 90 days regardless of account state.
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">Your rights</h2>
        <p>
          You can edit your profile or delete your account at any time from{" "}
          <a className="underline" href="/account">
            /account
          </a>
          . For other GDPR / CCPA requests (export, correction, restriction), email{" "}
          <a className="underline" href="mailto:privacy@aieditorial.example">
            privacy@aieditorial.example
          </a>
          .
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">Sub-processors</h2>
        <p>
          We use Clerk (authentication), Vercel and Render (hosting), Supabase (database), Upstash
          (cache), and Sentry (error monitoring). Each sub-processor sees the minimum data needed
          for its function.
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">Contact</h2>
        <p>
          Email{" "}
          <a className="underline" href="mailto:privacy@aieditorial.example">
            privacy@aieditorial.example
          </a>{" "}
          for any privacy question.
        </p>
      </section>
    </StaticPage>
  );
}

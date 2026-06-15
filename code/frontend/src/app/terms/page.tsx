import type { Metadata } from "next";

import { StaticPage } from "@/components/static-page";

export const metadata: Metadata = {
  title: "Terms of Service — AI Editorial",
  description: "Terms of using AI Editorial.",
};

const LAST_UPDATED = "2026-06-13";

/**
 * NOTE: This is a working draft for the dev/staging environment only.
 * Legal copy MUST be reviewed and replaced by counsel before public
 * launch (E07-Th02-S01-T05 is owned by [human] for exactly this reason).
 */
export default function TermsPage() {
  return (
    <StaticPage title="Terms of Service" lastUpdated={LAST_UPDATED}>
      <section className="border-warning bg-warning/10 mb-6 rounded-md border p-4 text-sm">
        <strong>Draft — under legal review.</strong> This document is a placeholder for the v1
        launch. Final copy is owned by counsel and replaces this page before public launch.
      </section>

      <section>
        <h2 className="text-xl font-semibold">1. Acceptance</h2>
        <p>
          By creating an account on AI Editorial you agree to these Terms. If you don't agree, don't
          use the service.
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">2. Account</h2>
        <p>
          You're responsible for keeping your authentication credentials secure. One person, one
          account. You must be old enough to consent to data processing in your jurisdiction
          (typically 13+ or 16+).
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">3. Acceptable use</h2>
        <p>You agree not to:</p>
        <ul className="list-disc space-y-2 pl-6">
          <li>Scrape, mirror, or republish our catalog data without permission.</li>
          <li>Post reviews containing harassment, hate speech, or illegal content.</li>
          <li>Use the AI assistant to generate prohibited content.</li>
          <li>Attempt to circumvent rate limits or cost-cap protections.</li>
        </ul>
        <p>We reserve the right to remove content and suspend accounts that violate these rules.</p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">4. User content</h2>
        <p>
          When you post a review, you grant us a non-exclusive, worldwide license to display it on
          the service. You retain ownership of what you write. You can delete your reviews at any
          time.
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">5. Editorial recommendations</h2>
        <p>
          Our recommendations are editorial opinions. We strive to be accurate but we don't
          guarantee that any tool will work for your specific case. Always evaluate a tool against
          your own requirements before relying on it.
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">6. Third-party tools</h2>
        <p>
          We link to and describe third-party tools but we don't operate them. Your use of any
          third-party tool is governed by that vendor's own terms.
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">7. Disclaimer of warranties</h2>
        <p>
          The service is provided "as is" without warranties of any kind, express or implied. We
          don't promise the service will be uninterrupted or error-free.
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">8. Limitation of liability</h2>
        <p>
          To the maximum extent permitted by law, AI Editorial isn't liable for any indirect,
          incidental, or consequential damages arising from your use of the service.
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">9. Changes</h2>
        <p>
          We may update these Terms; we'll post the updated version with a new "Last updated" date.
          Continued use after changes means you accept them.
        </p>
      </section>

      <section>
        <h2 className="text-xl font-semibold">10. Contact</h2>
        <p>
          Email{" "}
          <a className="underline" href="mailto:legal@aieditorial.example">
            legal@aieditorial.example
          </a>{" "}
          with questions about these Terms.
        </p>
      </section>
    </StaticPage>
  );
}

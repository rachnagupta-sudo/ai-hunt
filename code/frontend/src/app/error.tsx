"use client";

import { useEffect } from "react";

import { ErrorState } from "@/components/error-state";

/**
 * Segment error boundary for the entire app router.
 *
 * Next.js calls this when any server / client render in a segment
 * throws. We log the error to the console for now; once Sentry is
 * wired up (E07-Th02-S01-T04, depends on [human] DSN provisioning) we
 * `Sentry.captureException(error)` here.
 *
 * The `reset` callback re-renders the segment — useful for transient
 * failures (network blip, brief 5xx). For permanent failures the user
 * lands on home via the secondary CTA.
 */
interface ErrorPageProps {
  error: Error & { digest?: string };
  reset: () => void;
}

export default function Error({ error, reset }: ErrorPageProps) {
  useEffect(() => {
    // TODO(E07-Th02-S01-T04): Sentry.captureException(error)
    // For now: stderr in dev, structured-ish console in prod.
    console.error("[error.tsx]", error);
  }, [error]);

  return <ErrorState onRetry={reset} digest={error.digest} />;
}

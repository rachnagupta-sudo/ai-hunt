"use client";

import Link from "next/link";

interface ErrorStateProps {
  /** Optional caller-provided header. Defaults to a friendly generic. */
  title?: string;
  description?: string;
  /** When provided, renders a 'Try again' button calling this. Wired by
   *  app/error.tsx (Next.js's segment error boundary passes a `reset`
   *  callback that re-renders the segment). */
  onRetry?: () => void;
  /** Where the secondary CTA navigates. Defaults to /. */
  homeHref?: string;
  homeLabel?: string;
  /** Sentry-correlated error digest, when available. Surfaced as a
   *  monospace footer so support can copy/paste. */
  digest?: string;
}

/**
 * SC-018 generic error frame.
 *
 * Sister to NotFoundState, but wired for runtime errors: includes an
 * optional 'Try again' action (Next's `reset()`) and a digest line so
 * the user can quote it to support.
 *
 * Marked "use client" because Next's error.tsx must be a Client
 * Component (the `reset` callback is an interactive boundary).
 */
export function ErrorState({
  title = "Something went wrong",
  description = "We hit an unexpected error. The team has been notified.",
  onRetry,
  homeHref = "/",
  homeLabel = "Back to home",
  digest,
}: ErrorStateProps) {
  return (
    <main
      className="mx-auto flex min-h-[60vh] max-w-xl flex-col items-center justify-center px-6 py-16 text-center"
      data-testid="error-state"
    >
      <p className="text-sm font-medium uppercase tracking-wide text-muted-foreground">Error</p>
      <h1 className="mt-3 text-3xl font-semibold tracking-tight">{title}</h1>
      <p className="mt-3 text-sm leading-relaxed text-muted-foreground">{description}</p>

      <div className="mt-8 flex flex-col items-center gap-3 sm:flex-row">
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex h-10 items-center justify-center rounded-md bg-primary px-5 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
            data-testid="error-retry"
          >
            Try again
          </button>
        )}
        <Link
          href={homeHref}
          className="inline-flex h-10 items-center justify-center rounded-md border border-input bg-background px-5 text-sm font-medium transition-colors hover:bg-accent hover:text-accent-foreground"
          data-testid="error-home"
        >
          {homeLabel}
        </Link>
      </div>

      {digest && (
        <p className="mt-8 font-mono text-xs text-muted-foreground" data-testid="error-digest">
          ref: {digest}
        </p>
      )}
    </main>
  );
}

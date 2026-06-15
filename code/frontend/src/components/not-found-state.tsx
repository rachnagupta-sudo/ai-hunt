import Link from "next/link";

interface NotFoundStateProps {
  title?: string;
  description?: string;
  /** Default: "Back to dashboard". Override per surface. */
  ctaHref?: string;
  ctaLabel?: string;
}

/**
 * Reusable 404 chrome. SC-018 calls for "Not found" framing with one
 * primary action — kept minimal so any segment-scoped not-found.tsx
 * (e.g. /tools/[slug]/not-found) can drop it in without inventing a
 * new layout per surface.
 *
 * Used by:
 *   - app/tools/[slug]/not-found.tsx (this task)
 *   - app/not-found.tsx (E07-Th03-S01-T02 — global 404, pending)
 */
export function NotFoundState({
  title = "Not found",
  description = "We couldn't find that page.",
  ctaHref = "/dashboard",
  ctaLabel = "Back to dashboard",
}: NotFoundStateProps) {
  return (
    <main
      className="mx-auto flex min-h-[60vh] max-w-xl flex-col items-center justify-center px-6 py-16 text-center"
      data-testid="not-found-state"
    >
      <p className="text-sm font-medium uppercase tracking-wide text-muted-foreground">404</p>
      <h1 className="mt-3 text-3xl font-semibold tracking-tight">{title}</h1>
      <p className="mt-3 text-sm leading-relaxed text-muted-foreground">{description}</p>
      <Link
        href={ctaHref}
        className="mt-8 inline-flex h-10 items-center justify-center rounded-md bg-primary px-5 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
        data-testid="not-found-cta"
      >
        {ctaLabel}
      </Link>
    </main>
  );
}

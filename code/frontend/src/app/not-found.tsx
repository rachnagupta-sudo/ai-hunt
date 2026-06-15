import { NotFoundState } from "@/components/not-found-state";

/**
 * Global 404. Triggered by Next.js for any unmatched path or any
 * `notFound()` call from a segment that doesn't have its own
 * not-found.tsx (segment-scoped 404s — e.g. /tools/[slug]/not-found.tsx
 * — take precedence).
 *
 * SC-018: friendly fallback, never a stack trace.
 */
export default function NotFound() {
  return (
    <NotFoundState
      title="Page not found"
      description="The page you're looking for doesn't exist or has moved."
      ctaHref="/"
      ctaLabel="Back to home"
    />
  );
}

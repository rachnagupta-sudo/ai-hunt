import { NotFoundState } from "@/components/not-found-state";

/**
 * Segment-scoped 404 for /tools/{slug}.
 *
 * Triggered automatically by `notFound()` calls inside this segment's
 * page.tsx (and any future loaders). SC-018 says reuse the friendly
 * 404 frame inline — the message names what wasn't found ("tool")
 * rather than the generic "page" so the user knows they probably
 * mistyped a slug or followed a stale link.
 */
export default function ToolNotFound() {
  return (
    <NotFoundState
      title="Tool not found"
      description="That tool isn't in our catalog. It may have been retracted, or the URL might be a typo."
      ctaHref="/dashboard"
      ctaLabel="Browse the catalog"
    />
  );
}

import Link from "next/link";

/**
 * Landing footer. Three legal links + small editorial line.
 *
 * Routes are public (BR-11 allowlist in src/lib/routes.ts). Used by the
 * landing page; authenticated layouts have their own footer when those
 * pages land.
 */
export function PublicFooter() {
  return (
    <footer className="mt-24 border-t border-border/60" data-testid="public-footer">
      <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-6 py-10 text-xs text-muted-foreground sm:flex-row">
        <p>© {new Date().getFullYear()} AI Editorial. Honest picks, not listicles.</p>
        <nav aria-label="Footer">
          <ul className="flex items-center gap-6">
            <li>
              <Link href="/about" className="hover:underline">
                About
              </Link>
            </li>
            <li>
              <Link href="/privacy" className="hover:underline">
                Privacy
              </Link>
            </li>
            <li>
              <Link href="/terms" className="hover:underline">
                Terms
              </Link>
            </li>
          </ul>
        </nav>
      </div>
    </footer>
  );
}

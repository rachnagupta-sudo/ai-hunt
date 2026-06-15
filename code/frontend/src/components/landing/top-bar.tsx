import Link from "next/link";

/**
 * Public top app bar (anonymous-only). Logo + Sign-in link.
 *
 * The authenticated app bar (with hamburger + avatar) is a separate
 * component that lives behind the auth gate — bottom-tab bars and
 * authenticated chrome MUST NOT render in the anonymous DOM (per the
 * SC-001 hand-off note).
 */
export function PublicTopBar() {
  return (
    <header className="sticky top-0 z-40 border-b border-border/60 bg-background/80 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-6">
        <Link href="/" className="text-base font-semibold tracking-tight">
          AI Editorial
        </Link>
        <Link
          href="/login"
          className="text-sm font-medium hover:underline"
          data-testid="nav-sign-in"
        >
          Sign in
        </Link>
      </div>
    </header>
  );
}

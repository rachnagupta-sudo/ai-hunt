/**
 * Route metadata.
 *
 * `PUBLIC_ROUTES` is the BR-11 allowlist: paths that must NOT be auth-gated
 * by the Clerk middleware. Everything else requires a session.
 *
 * Keep this in one place so the middleware (E02-Th01-S01-T05) and any
 * other route checks stay consistent.
 */

export const PUBLIC_ROUTES = ["/", "/login", "/about", "/privacy", "/terms"] as const;

export type PublicRoute = (typeof PUBLIC_ROUTES)[number];

export function isPublicRoute(pathname: string): boolean {
  // Exact match — sub-paths under these prefixes are not public unless
  // explicitly added (e.g. `/privacy/cookies` would have to be added).
  return (PUBLIC_ROUTES as readonly string[]).includes(pathname);
}

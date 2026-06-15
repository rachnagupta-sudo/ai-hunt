/** @type {import('next').NextConfig} */

// NFR-6 — security baseline. CSP is intentionally permissive on the
// styling axis because Next.js + Tailwind + Clerk all need inline + CDN
// resources at runtime; we tighten the script axis instead.
//
// Clerk's hosted widgets load from clerk.com / clerk.accounts.dev; CSP
// must include those origins explicitly. The CLERK_FRONTEND_API env is
// read at build time and rolled into the policy. In dev we relax to
// include localhost: ports.
const isProd = process.env.NODE_ENV === "production";
const clerkFrontend = process.env.NEXT_PUBLIC_CLERK_FRONTEND_API ?? "";
const clerkOrigins = [
  "https://*.clerk.com",
  "https://*.clerk.accounts.dev",
  clerkFrontend && new URL(clerkFrontend).origin,
]
  .filter(Boolean)
  .join(" ");

// Backend API origin the FE talks to.
const apiOrigin = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const csp = [
  "default-src 'self'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
  "object-src 'none'",
  // Next.js dev needs eval for HMR; production strips it.
  `script-src 'self' 'unsafe-inline' ${isProd ? "" : "'unsafe-eval'"} ${clerkOrigins}`,
  // Tailwind injects styles via <style> tags; 'unsafe-inline' is required
  // until we wire nonces (later optimisation).
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob: https:",
  "font-src 'self' data:",
  `connect-src 'self' ${apiOrigin} ${clerkOrigins} https://*.sentry.io`,
  `frame-src 'self' ${clerkOrigins}`,
  "worker-src 'self' blob:",
  "media-src 'self'",
  "manifest-src 'self'",
]
  .join("; ")
  .replace(/\s+/g, " ")
  .trim();

const securityHeaders = [
  { key: "Content-Security-Policy", value: csp },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  {
    key: "Permissions-Policy",
    value:
      "accelerometer=(), camera=(), geolocation=(), gyroscope=(), " +
      "magnetometer=(), microphone=(), payment=(), usb=()",
  },
  { key: "X-Permitted-Cross-Domain-Policies", value: "none" },
  { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
];

if (isProd) {
  securityHeaders.push({
    key: "Strict-Transport-Security",
    value: "max-age=63072000; includeSubDomains; preload",
  });
}

const nextConfig = {
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: securityHeaders,
      },
    ];
  },
};

export default nextConfig;

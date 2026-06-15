/**
 * Smoke test for next.config.mjs's security headers (NFR-6).
 *
 * We can't easily run Next's headers() pipeline in unit tests, so we
 * import the resolved object and assert on the values that came back —
 * proves the conditional logic (NODE_ENV / Clerk origins) computes
 * something sane.
 */

import { describe, expect, it } from "vitest";

// eslint-disable-next-line @typescript-eslint/ban-ts-comment
// @ts-ignore - .mjs imports work at runtime via vitest's ESM loader
import nextConfig from "../../next.config.mjs";

describe("next.config security headers", () => {
  it("emits a single (.*) rule covering all routes", async () => {
    const headers = await nextConfig.headers();
    expect(headers).toHaveLength(1);
    expect(headers[0].source).toBe("/(.*)");
  });

  it("includes the OWASP baseline", async () => {
    const headers = await nextConfig.headers();
    const flat = Object.fromEntries(
      headers[0].headers.map((h: { key: string; value: string }) => [h.key, h.value]),
    );

    expect(flat["X-Content-Type-Options"]).toBe("nosniff");
    expect(flat["X-Frame-Options"]).toBe("DENY");
    expect(flat["Referrer-Policy"]).toBe("strict-origin-when-cross-origin");
    expect(flat["Permissions-Policy"]).toBeDefined();
    expect(flat["X-Permitted-Cross-Domain-Policies"]).toBe("none");
    expect(flat["Cross-Origin-Opener-Policy"]).toBe("same-origin");
  });

  it("includes a Content-Security-Policy", async () => {
    const headers = await nextConfig.headers();
    const csp = headers[0].headers.find(
      (h: { key: string }) => h.key === "Content-Security-Policy",
    )?.value;

    expect(csp).toBeDefined();
    expect(csp).toContain("default-src 'self'");
    expect(csp).toContain("frame-ancestors 'none'");
    expect(csp).toContain("base-uri 'self'");
    expect(csp).toContain("form-action 'self'");
    expect(csp).toContain("object-src 'none'");
  });
});

/**
 * fetchTool() — the BE client used by /tools/[slug]/page.tsx.
 *
 * The 404 -> ToolNotFoundError translation is the load-bearing piece
 * for this task: the page calls notFound() iff fetchTool throws
 * ToolNotFoundError, which is what triggers the segment-scoped
 * not-found.tsx surface.
 */

import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchTool, ToolNotFoundError } from "./tools";

// Mock next/headers so cookies() doesn't blow up under vitest.
vi.mock("next/headers", () => ({
  cookies: () => ({ getAll: () => [] }),
}));

afterEach(() => {
  vi.unstubAllGlobals();
});

function stubFetch(impl: (input: RequestInfo | URL) => Promise<Response>): void {
  vi.stubGlobal("fetch", vi.fn(impl));
}

describe("fetchTool", () => {
  it("returns the parsed DTO on 200", async () => {
    const dto = {
      slug: "cursor",
      name: "Cursor",
      category: "ide",
      description: "AI-first editor.",
      pros: [],
      cons: [],
      pricing: {},
      free_tier: true,
      roles: [],
      tasks: [],
      priorities: [],
      score_trust: 88,
      score_productivity: 92,
      score_ease: 85,
      website_url: "https://cursor.com",
      visibility_tier: "standard",
      updated_at: "2026-06-13T00:00:00Z",
      alternatives: [],
    };
    stubFetch(async () => new Response(JSON.stringify(dto), { status: 200 }));

    const result = await fetchTool("cursor");
    expect(result.slug).toBe("cursor");
    expect(result.score_trust).toBe(88);
  });

  it("throws ToolNotFoundError on 404 — typed so the page can branch", async () => {
    stubFetch(
      async () => new Response(JSON.stringify({ detail: "tool_not_found" }), { status: 404 }),
    );

    await expect(fetchTool("ghost")).rejects.toBeInstanceOf(ToolNotFoundError);
  });

  it("ToolNotFoundError carries the slug for logging", async () => {
    stubFetch(async () => new Response("", { status: 404 }));

    try {
      await fetchTool("ghost");
      expect.unreachable("expected throw");
    } catch (err) {
      expect(err).toBeInstanceOf(ToolNotFoundError);
      expect((err as ToolNotFoundError).slug).toBe("ghost");
    }
  });

  it("throws a generic Error on 5xx — page bubbles it for an error boundary", async () => {
    stubFetch(async () => new Response("", { status: 500 }));

    await expect(fetchTool("cursor")).rejects.toBeInstanceOf(Error);
    await expect(fetchTool("cursor")).rejects.not.toBeInstanceOf(ToolNotFoundError);
  });

  it("URL-encodes the slug", async () => {
    let calledUrl = "";
    stubFetch(async (input) => {
      calledUrl = String(input);
      return new Response(JSON.stringify({}), { status: 404 });
    });

    await expect(fetchTool("weird/slug?")).rejects.toBeInstanceOf(ToolNotFoundError);
    expect(calledUrl).toContain("weird%2Fslug%3F");
  });
});

/**
 * Backend client for /api/tools/{slug}.
 *
 * Tiny fetch wrapper that knows the BE shape and translates a 404 into
 * a typed `ToolNotFoundError` so the page can decide whether to call
 * Next's `notFound()` or surface a different error UI.
 *
 * Imports `cookies()` lazily to forward the Clerk session — the BE
 * gates this endpoint behind auth.
 */

import { cookies } from "next/headers";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ToolNotFoundError extends Error {
  readonly slug: string;
  constructor(slug: string) {
    super(`tool_not_found: ${slug}`);
    this.name = "ToolNotFoundError";
    this.slug = slug;
  }
}

export interface ToolDetail {
  slug: string;
  name: string;
  category: string;
  description: string;
  pros: string[];
  cons: string[];
  pricing: Record<string, unknown>;
  free_tier: boolean;
  roles: string[];
  tasks: string[];
  priorities: string[];
  score_trust: number;
  score_productivity: number;
  score_ease: number;
  website_url: string;
  visibility_tier: string;
  updated_at: string;
  alternatives: Array<{
    slug: string;
    name: string;
    category: string;
    score_trust: number;
    score_productivity: number;
    score_ease: number;
    visibility_tier: string;
  }>;
}

/**
 * Fetch a tool by slug. Throws `ToolNotFoundError` on 404, regular
 * `Error` on any other non-2xx.
 */
export async function fetchTool(slug: string): Promise<ToolDetail> {
  const cookieHeader = cookies()
    .getAll()
    .map((c) => `${c.name}=${c.value}`)
    .join("; ");

  const resp = await fetch(`${API_BASE}/api/tools/${encodeURIComponent(slug)}`, {
    headers: cookieHeader ? { cookie: cookieHeader } : {},
    // Tool detail can be cached briefly; SC-008 doesn't need real-time
    // freshness on editorial fields.
    next: { revalidate: 60 },
  });

  if (resp.status === 404) {
    throw new ToolNotFoundError(slug);
  }
  if (!resp.ok) {
    throw new Error(`tool fetch failed: ${resp.status}`);
  }
  return (await resp.json()) as ToolDetail;
}

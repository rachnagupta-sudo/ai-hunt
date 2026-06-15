import { notFound } from "next/navigation";

import { fetchTool, ToolNotFoundError } from "@/lib/tools";

/**
 * Tool detail page (skeleton).
 *
 * The full SC-008 layout (hero, score bars, tabs, sticky bottom bar)
 * lands in E04-Th01-S01-T01 — it replaces this page's body. THIS task
 * (T04) ships the 404 wiring: a request for an unknown slug calls
 * `notFound()`, which Next renders against /tools/[slug]/not-found.tsx
 * with a 404 status code.
 */

interface PageProps {
  params: { slug: string };
}

export default async function ToolDetailPage({ params }: PageProps) {
  let tool;
  try {
    tool = await fetchTool(params.slug);
  } catch (err) {
    if (err instanceof ToolNotFoundError) {
      notFound();
    }
    throw err;
  }

  // Skeleton — replaced by the SC-008 layout in E04-Th01-S01-T01.
  return (
    <main className="mx-auto max-w-3xl px-6 py-12" data-testid="tool-detail-skeleton">
      <h1 className="text-3xl font-semibold tracking-tight">{tool.name}</h1>
      <p className="mt-2 text-sm text-muted-foreground">{tool.category}</p>
      <p className="mt-6 text-sm leading-relaxed">{tool.description}</p>
      {/* SC-008 layout (score bars, tabs, sticky bottom bar) lands in
          E04-Th01-S01-T01 and replaces this body. */}
    </main>
  );
}

import type { ReactNode } from "react";

interface StaticPageProps {
  title: string;
  lastUpdated: string;
  children: ReactNode;
}

/**
 * Shared chrome for /privacy, /terms, /about.
 *
 * Sticks to a narrow content column with generous line-height — these
 * pages are read, not skimmed. Header repeats the page title so the
 * browser tab and the H1 stay in sync for SEO.
 */
export function StaticPage({ title, lastUpdated, children }: StaticPageProps) {
  return (
    <main className="mx-auto max-w-3xl px-6 py-12">
      <header className="mb-10 border-b pb-8">
        <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
        <p className="mt-2 text-sm text-muted-foreground">Last updated: {lastUpdated}</p>
      </header>
      <article className="prose-sm sm:prose space-y-6 leading-relaxed">{children}</article>
    </main>
  );
}

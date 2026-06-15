"use client";

import { useEffect } from "react";

/**
 * Root-level error boundary. Catches errors that escape app/error.tsx
 * itself (i.e., errors thrown inside the root layout or before any
 * segment boundary mounts).
 *
 * This component MUST own its own <html> and <body> — Next.js wraps
 * the rest of the app inside this one, but only when triggered. So we
 * keep the markup minimal and skip any layout chrome that could itself
 * fail to render.
 *
 * No NotFoundState / ErrorState components here either — they import
 * from @/components which depends on Tailwind tokens; the rendering
 * pipeline at this depth is the most likely thing that's broken when
 * we land here.
 */
interface GlobalErrorProps {
  error: Error & { digest?: string };
  reset: () => void;
}

export default function GlobalError({ error, reset }: GlobalErrorProps) {
  useEffect(() => {
    // TODO(E07-Th02-S01-T04): Sentry.captureException(error, {level: 'fatal'})
    console.error("[global-error.tsx]", error);
  }, [error]);

  return (
    <html lang="en">
      <body
        style={{
          fontFamily: "system-ui, sans-serif",
          margin: 0,
          minHeight: "100vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          padding: "2rem",
          textAlign: "center",
          background: "#fff",
          color: "#111",
        }}
      >
        <main data-testid="global-error-state">
          <p style={{ fontSize: 12, textTransform: "uppercase", color: "#666" }}>Error</p>
          <h1 style={{ fontSize: 28, fontWeight: 600, marginTop: 12 }}>Something went wrong</h1>
          <p style={{ fontSize: 14, color: "#444", marginTop: 12, maxWidth: 480 }}>
            We hit an unexpected error. Please try again, or go back to the home page.
          </p>
          <div style={{ marginTop: 32, display: "flex", gap: 12, justifyContent: "center" }}>
            <button
              type="button"
              onClick={reset}
              style={{
                padding: "8px 20px",
                fontSize: 14,
                background: "#3525CD",
                color: "#fff",
                border: "none",
                borderRadius: 6,
                cursor: "pointer",
              }}
              data-testid="global-error-retry"
            >
              Try again
            </button>
            <a
              href="/"
              style={{
                padding: "8px 20px",
                fontSize: 14,
                background: "#fff",
                color: "#111",
                border: "1px solid #ddd",
                borderRadius: 6,
                textDecoration: "none",
              }}
              data-testid="global-error-home"
            >
              Back to home
            </a>
          </div>
          {error.digest && (
            <p style={{ fontFamily: "monospace", fontSize: 12, color: "#666", marginTop: 32 }}>
              ref: {error.digest}
            </p>
          )}
        </main>
      </body>
    </html>
  );
}

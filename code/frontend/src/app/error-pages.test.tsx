/**
 * Global 404 + 500 surfaces (SC-018).
 *
 * Three Next.js conventions:
 *   - app/not-found.tsx       global 404 (server)
 *   - app/error.tsx           segment error boundary (client, has reset)
 *   - app/global-error.tsx    root-level error boundary (owns html+body)
 *
 * These render outside the normal layout, so the tests focus on:
 *   - the right copy + role/heading
 *   - retry wires through `reset`
 *   - digest renders when present
 *   - global-error doesn't depend on @/components (importable in
 *     isolation — proven by the import + render in this test file)
 */

import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import GlobalError from "./global-error";
import NotFound from "./not-found";

// app/error.tsx is named `Error` which would shadow the global; alias it
// when importing.
import ErrorBoundary from "./error";

describe("Global NotFound (app/not-found.tsx)", () => {
  it("renders the SC-018 generic 404 frame", () => {
    render(<NotFound />);
    expect(screen.getByRole("heading", { level: 1, name: /page not found/i })).toBeInTheDocument();
  });

  it("CTA links to home (not /dashboard — the user might not be authenticated)", () => {
    render(<NotFound />);
    expect(screen.getByTestId("not-found-cta")).toHaveAttribute("href", "/");
  });

  it("does not say 'tool' (segment-scoped /tools/[slug]/not-found.tsx covers that)", () => {
    render(<NotFound />);
    expect(screen.queryByText(/tool not found/i)).not.toBeInTheDocument();
  });
});

describe("ErrorBoundary (app/error.tsx)", () => {
  function makeProps(overrides: Partial<{ digest: string }> = {}) {
    const err = Object.assign(new Error("boom"), { digest: overrides.digest });
    const reset = vi.fn();
    return { error: err, reset };
  }

  it("renders the generic error frame", () => {
    const { error, reset } = makeProps();
    render(<ErrorBoundary error={error} reset={reset} />);
    expect(
      screen.getByRole("heading", { level: 1, name: /something went wrong/i }),
    ).toBeInTheDocument();
  });

  it("Try again button calls reset()", () => {
    const { error, reset } = makeProps();
    render(<ErrorBoundary error={error} reset={reset} />);
    fireEvent.click(screen.getByTestId("error-retry"));
    expect(reset).toHaveBeenCalledTimes(1);
  });

  it("home CTA links to /", () => {
    const { error, reset } = makeProps();
    render(<ErrorBoundary error={error} reset={reset} />);
    expect(screen.getByTestId("error-home")).toHaveAttribute("href", "/");
  });

  it("digest renders when present (support copy-paste)", () => {
    const { error, reset } = makeProps({ digest: "abc123" });
    render(<ErrorBoundary error={error} reset={reset} />);
    expect(screen.getByTestId("error-digest")).toHaveTextContent(/ref: abc123/);
  });

  it("digest is hidden when absent", () => {
    const { error, reset } = makeProps();
    render(<ErrorBoundary error={error} reset={reset} />);
    expect(screen.queryByTestId("error-digest")).not.toBeInTheDocument();
  });

  it("logs the error to console.error", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    const { error, reset } = makeProps();
    render(<ErrorBoundary error={error} reset={reset} />);
    expect(spy).toHaveBeenCalled();
    spy.mockRestore();
  });
});

describe("GlobalError (app/global-error.tsx)", () => {
  it("renders the minimal fallback (works even if Tailwind is broken)", () => {
    const error = Object.assign(new Error("totally hosed"), { digest: "xyz" });
    const reset = vi.fn();
    render(<GlobalError error={error} reset={reset} />);
    expect(screen.getByTestId("global-error-state")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 1, name: /something went wrong/i }),
    ).toBeInTheDocument();
  });

  it("Try again button calls reset()", () => {
    const error = new Error("x");
    const reset = vi.fn();
    render(<GlobalError error={error} reset={reset} />);
    fireEvent.click(screen.getByTestId("global-error-retry"));
    expect(reset).toHaveBeenCalledTimes(1);
  });

  it("home link goes to /", () => {
    const error = new Error("x");
    render(<GlobalError error={error} reset={vi.fn()} />);
    expect(screen.getByTestId("global-error-home")).toHaveAttribute("href", "/");
  });

  it("renders the digest when present", () => {
    const error = Object.assign(new Error("x"), { digest: "deadbeef" });
    render(<GlobalError error={error} reset={vi.fn()} />);
    expect(screen.getByText(/ref: deadbeef/)).toBeInTheDocument();
  });
});

/**
 * /tools/[slug]/not-found.tsx + the shared NotFoundState chrome.
 *
 * The not-found segment renders when `notFound()` is called from the
 * page (or any loader in this segment). Next.js handles the 404 status
 * code and route-mounting; we only test the rendered UI here.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { NotFoundState } from "@/components/not-found-state";

import ToolNotFound from "./not-found";

describe("ToolNotFound", () => {
  it("names the resource that wasn't found", () => {
    render(<ToolNotFound />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(/tool not found/i);
  });

  it("offers a CTA back to the catalog (default safe destination)", () => {
    render(<ToolNotFound />);
    const cta = screen.getByTestId("not-found-cta");
    expect(cta).toHaveAttribute("href", "/dashboard");
    expect(cta).toHaveTextContent(/browse the catalog/i);
  });

  it("explains why the slug might be missing (mistyped / retracted)", () => {
    render(<ToolNotFound />);
    expect(screen.getByText(/retracted|typo/i)).toBeInTheDocument();
  });
});

describe("NotFoundState defaults", () => {
  it("uses generic copy when no props given", () => {
    render(<NotFoundState />);
    expect(screen.getByRole("heading", { level: 1, name: /not found/i })).toBeInTheDocument();
    expect(screen.getByTestId("not-found-cta")).toHaveAttribute("href", "/dashboard");
  });

  it("respects per-surface override props", () => {
    render(
      <NotFoundState
        title="Custom"
        description="Custom description."
        ctaHref="/somewhere"
        ctaLabel="Go elsewhere"
      />,
    );
    expect(screen.getByRole("heading", { level: 1, name: /^custom$/i })).toBeInTheDocument();
    expect(screen.getByText("Custom description.")).toBeInTheDocument();
    const cta = screen.getByTestId("not-found-cta");
    expect(cta).toHaveAttribute("href", "/somewhere");
    expect(cta).toHaveTextContent("Go elsewhere");
  });

  it("displays the 404 eyebrow", () => {
    render(<NotFoundState />);
    expect(screen.getByText("404")).toBeInTheDocument();
  });
});

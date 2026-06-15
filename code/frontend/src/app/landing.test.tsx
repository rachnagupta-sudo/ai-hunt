/**
 * Landing page (SC-001) smoke + interaction tests.
 *
 * The landing page is anonymous-only. These tests confirm:
 *   - Hero headline + value prop render
 *   - Both CTAs link to /login (per FR-1, IE-1, IE-2)
 *   - 3-step "How it works" section renders all steps
 *   - 3 sample cards render with score meters
 *   - Footer carries the BR-11 public links (about/privacy/terms)
 *   - Authenticated chrome (bottom tab bar) is NOT in the anonymous DOM
 */

import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import Home, { metadata } from "./page";

describe("Landing page (SC-001)", () => {
  it("renders the headline + value prop", () => {
    render(<Home />);
    expect(screen.getByRole("heading", { level: 1, name: /which ai tool/i })).toBeInTheDocument();
  });

  it("Get started CTA links to /login (FR-1, IE-1)", () => {
    render(<Home />);
    const cta = screen.getByTestId("cta-get-started");
    expect(cta).toHaveAttribute("href", "/login");
    expect(cta).toHaveTextContent(/get started/i);
  });

  it("Sign in nav link goes to /login (IE-2)", () => {
    render(<Home />);
    const link = screen.getByTestId("nav-sign-in");
    expect(link).toHaveAttribute("href", "/login");
  });

  it("How it works anchor uses #how-it-works", () => {
    render(<Home />);
    const anchor = screen.getByRole("link", { name: /how it works/i });
    expect(anchor).toHaveAttribute("href", "#how-it-works");
  });

  it("renders all three how-it-works steps", () => {
    render(<Home />);
    const section = screen.getByTestId("how-it-works");
    const steps = within(section).getAllByRole("listitem");
    expect(steps).toHaveLength(3);
  });

  it("renders three sample recommendation cards", () => {
    render(<Home />);
    const samples = screen.getByTestId("sample-recommendations");
    expect(within(samples).getAllByRole("article")).toHaveLength(3);
  });

  it("each sample card exposes 3 score meters with aria-valuenow", () => {
    render(<Home />);
    const meters = screen.getAllByRole("meter");
    // 3 cards x 3 score cells.
    expect(meters).toHaveLength(9);
    for (const m of meters) {
      expect(m).toHaveAttribute("aria-valuemin", "0");
      expect(m).toHaveAttribute("aria-valuemax", "100");
      const v = Number(m.getAttribute("aria-valuenow"));
      expect(v).toBeGreaterThanOrEqual(0);
      expect(v).toBeLessThanOrEqual(100);
    }
  });

  it("footer carries the BR-11 public links", () => {
    render(<Home />);
    const footer = screen.getByTestId("public-footer");
    expect(within(footer).getByRole("link", { name: /about/i })).toHaveAttribute("href", "/about");
    expect(within(footer).getByRole("link", { name: /privacy/i })).toHaveAttribute(
      "href",
      "/privacy",
    );
    expect(within(footer).getByRole("link", { name: /terms/i })).toHaveAttribute("href", "/terms");
  });

  it("does NOT render authenticated chrome in the anonymous DOM", () => {
    render(<Home />);
    // Bottom tab bar (authenticated) and avatar menu must not appear.
    expect(screen.queryByTestId("authenticated-tab-bar")).not.toBeInTheDocument();
    expect(screen.queryByTestId("avatar-menu")).not.toBeInTheDocument();
  });

  it("has SEO metadata", () => {
    expect(metadata.title).toMatch(/ai editorial/i);
    expect(metadata.description).toBeDefined();
  });
});

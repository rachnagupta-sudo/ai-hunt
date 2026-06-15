/**
 * Smoke tests for /privacy, /terms, /about.
 *
 * These pages must render without auth context (BR-11 public allowlist),
 * carry SEO metadata, and surface the legal-review draft warning until
 * counsel signs off.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import AboutPage, { metadata as aboutMetadata } from "./about/page";
import PrivacyPage, { metadata as privacyMetadata } from "./privacy/page";
import TermsPage, { metadata as termsMetadata } from "./terms/page";

import { isPublicRoute, PUBLIC_ROUTES } from "@/lib/routes";

describe("public route allowlist", () => {
  it("includes the BR-11 baseline", () => {
    expect(PUBLIC_ROUTES).toContain("/");
    expect(PUBLIC_ROUTES).toContain("/login");
    expect(PUBLIC_ROUTES).toContain("/about");
    expect(PUBLIC_ROUTES).toContain("/privacy");
    expect(PUBLIC_ROUTES).toContain("/terms");
  });

  it("isPublicRoute() exact-matches", () => {
    expect(isPublicRoute("/about")).toBe(true);
    expect(isPublicRoute("/about/team")).toBe(false);
    expect(isPublicRoute("/dashboard")).toBe(false);
  });
});

describe("AboutPage", () => {
  it("renders the heading + last-updated date", () => {
    render(<AboutPage />);
    expect(
      screen.getByRole("heading", { level: 1, name: /about ai editorial/i }),
    ).toBeInTheDocument();
    expect(screen.getByText(/last updated/i)).toBeInTheDocument();
  });

  it("has SEO metadata", () => {
    expect(aboutMetadata.title).toMatch(/about/i);
    expect(aboutMetadata.description).toBeDefined();
  });

  it("does NOT carry the legal-review banner (about isn't legal copy)", () => {
    render(<AboutPage />);
    expect(screen.queryByText(/under legal review/i)).not.toBeInTheDocument();
  });
});

describe("PrivacyPage", () => {
  it("renders the heading", () => {
    render(<PrivacyPage />);
    expect(screen.getByRole("heading", { level: 1, name: /privacy policy/i })).toBeInTheDocument();
  });

  it("flags the legal-review draft state", () => {
    render(<PrivacyPage />);
    expect(screen.getByText(/under legal review/i)).toBeInTheDocument();
  });

  it("links to the account page for self-service controls", () => {
    render(<PrivacyPage />);
    const accountLink = screen.getByRole("link", { name: /\/account/i });
    expect(accountLink).toHaveAttribute("href", "/account");
  });

  it("has SEO metadata", () => {
    expect(privacyMetadata.title).toMatch(/privacy/i);
    expect(privacyMetadata.description).toBeDefined();
  });
});

describe("TermsPage", () => {
  it("renders the heading", () => {
    render(<TermsPage />);
    expect(
      screen.getByRole("heading", { level: 1, name: /terms of service/i }),
    ).toBeInTheDocument();
  });

  it("flags the legal-review draft state", () => {
    render(<TermsPage />);
    expect(screen.getByText(/under legal review/i)).toBeInTheDocument();
  });

  it("has SEO metadata", () => {
    expect(termsMetadata.title).toMatch(/terms/i);
    expect(termsMetadata.description).toBeDefined();
  });
});

/**
 * Tests for the compare-page controls.
 *
 * Both components are stand-alone — they don't yet have a parent page
 * (E04-Th02-S01-T02 is pending). These tests exercise the contracts the
 * future page will rely on: debounced search, keyboard nav, capacity
 * gating, exclude-list filtering, remove-button accessibility.
 */

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { useState } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AddToolPicker, RemoveColumnButton, type CompareSearchHit, type SearchFn } from "./index";

beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
});

afterEach(() => {
  vi.runOnlyPendingTimers();
  vi.useRealTimers();
});

const HITS: CompareSearchHit[] = [
  { slug: "cursor", name: "Cursor", category: "ide", description: "AI-first IDE" },
  { slug: "copilot", name: "Copilot", category: "ide" },
  { slug: "windsurf", name: "Windsurf", category: "ide" },
];

function makeSearch(): { fn: SearchFn; calls: string[] } {
  const calls: string[] = [];
  return {
    calls,
    fn: async (q: string) => {
      calls.push(q);
      return HITS.filter((h) => h.name.toLowerCase().includes(q.toLowerCase()));
    },
  };
}

function PickerHarness({
  search,
  excludedSlugs,
  atCapacity,
}: {
  search: SearchFn;
  excludedSlugs?: readonly string[];
  atCapacity?: boolean;
}) {
  const [open, setOpen] = useState(true);
  const [picked, setPicked] = useState<CompareSearchHit | null>(null);
  return (
    <>
      <AddToolPicker
        open={open}
        onOpenChange={setOpen}
        onPick={setPicked}
        search={search}
        excludedSlugs={excludedSlugs}
        atCapacity={atCapacity}
      />
      {picked && <p data-testid="picked">{picked.slug}</p>}
      {!open && <p data-testid="closed">closed</p>}
    </>
  );
}

describe("AddToolPicker", () => {
  it("does not render when open=false", () => {
    render(
      <AddToolPicker
        open={false}
        onOpenChange={() => {}}
        onPick={() => {}}
        search={makeSearch().fn}
      />,
    );
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("shows the min-chars hint before the user types enough", () => {
    const { fn } = makeSearch();
    render(<PickerHarness search={fn} />);
    expect(screen.getByText(/at least 2 characters/i)).toBeInTheDocument();
  });

  it("debounces the search call", async () => {
    const { fn, calls } = makeSearch();
    render(<PickerHarness search={fn} />);

    const input = screen.getByTestId("compare-add-tool-input");
    fireEvent.change(input, { target: { value: "c" } });
    fireEvent.change(input, { target: { value: "cu" } });
    fireEvent.change(input, { target: { value: "cur" } });

    // Nothing fires until the debounce window passes.
    expect(calls).toEqual([]);
    await vi.advanceTimersByTimeAsync(250);
    expect(calls).toEqual(["cur"]);
  });

  it("renders results and calls onPick on click", async () => {
    const { fn } = makeSearch();
    render(<PickerHarness search={fn} />);

    fireEvent.change(screen.getByTestId("compare-add-tool-input"), {
      target: { value: "cur" },
    });
    await vi.advanceTimersByTimeAsync(250);

    const cursor = await screen.findByTestId("compare-add-tool-option-cursor");
    fireEvent.click(cursor);

    await waitFor(() => {
      expect(screen.getByTestId("picked")).toHaveTextContent("cursor");
      expect(screen.getByTestId("closed")).toBeInTheDocument();
    });
  });

  it("filters out excluded slugs", async () => {
    const { fn } = makeSearch();
    render(<PickerHarness search={fn} excludedSlugs={["cursor"]} />);

    fireEvent.change(screen.getByTestId("compare-add-tool-input"), {
      target: { value: "c" },
    });
    fireEvent.change(screen.getByTestId("compare-add-tool-input"), {
      target: { value: "co" },
    });
    await vi.advanceTimersByTimeAsync(250);

    await screen.findByTestId("compare-add-tool-option-copilot");
    expect(screen.queryByTestId("compare-add-tool-option-cursor")).not.toBeInTheDocument();
  });

  it("disables selection when at capacity but still shows results", async () => {
    const { fn } = makeSearch();
    render(<PickerHarness search={fn} atCapacity />);

    fireEvent.change(screen.getByTestId("compare-add-tool-input"), {
      target: { value: "cu" },
    });
    await vi.advanceTimersByTimeAsync(250);

    expect(screen.getByTestId("compare-add-tool-capacity")).toHaveTextContent(
      /comparison is full/i,
    );
    const opt = await screen.findByTestId("compare-add-tool-option-cursor");
    expect(opt).toBeDisabled();

    fireEvent.click(opt);
    expect(screen.queryByTestId("picked")).not.toBeInTheDocument();
  });

  it("ArrowDown / Enter picks the highlighted result", async () => {
    const { fn } = makeSearch();
    render(<PickerHarness search={fn} />);

    fireEvent.change(screen.getByTestId("compare-add-tool-input"), {
      target: { value: "co" },
    });
    fireEvent.change(screen.getByTestId("compare-add-tool-input"), {
      target: { value: "co" },
    });
    await vi.advanceTimersByTimeAsync(250);

    await screen.findByTestId("compare-add-tool-option-copilot");
    const dialog = screen.getByRole("dialog");
    fireEvent.keyDown(dialog, { key: "ArrowDown" });
    fireEvent.keyDown(dialog, { key: "Enter" });

    await waitFor(() => {
      // Two hits matched 'co' (Cursor and Copilot, since 'co' is in 'cursor').
      // ArrowDown moves from index 0 (Cursor) to 1 (Copilot).
      expect(screen.getByTestId("picked")).toHaveTextContent("copilot");
    });
  });

  it("Escape closes the dialog", async () => {
    const { fn } = makeSearch();
    render(<PickerHarness search={fn} />);

    fireEvent.keyDown(screen.getByRole("dialog"), { key: "Escape" });
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("X button closes the dialog", async () => {
    const { fn } = makeSearch();
    render(<PickerHarness search={fn} />);

    fireEvent.click(screen.getByTestId("compare-add-tool-close"));
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("shows error state when search rejects", async () => {
    const failing: SearchFn = async () => {
      throw new Error("backend down");
    };
    render(<PickerHarness search={failing} />);

    fireEvent.change(screen.getByTestId("compare-add-tool-input"), {
      target: { value: "cu" },
    });
    await vi.advanceTimersByTimeAsync(250);

    expect(await screen.findByRole("alert")).toHaveTextContent(/backend down/);
  });

  it("shows 'No matches' when search returns []", async () => {
    const noResults: SearchFn = async () => [];
    render(<PickerHarness search={noResults} />);

    fireEvent.change(screen.getByTestId("compare-add-tool-input"), {
      target: { value: "zz" },
    });
    await vi.advanceTimersByTimeAsync(250);

    expect(await screen.findByText(/no matches/i)).toBeInTheDocument();
  });
});

describe("RemoveColumnButton", () => {
  it("calls onRemove with the slug", () => {
    const onRemove = vi.fn();
    render(<RemoveColumnButton slug="cursor" toolName="Cursor" onRemove={onRemove} />);
    fireEvent.click(screen.getByTestId("compare-remove-cursor"));
    expect(onRemove).toHaveBeenCalledWith("cursor");
  });

  it("has an accessible name including the tool name", () => {
    render(<RemoveColumnButton slug="cursor" toolName="Cursor" onRemove={() => {}} />);
    expect(
      screen.getByRole("button", { name: /remove cursor from comparison/i }),
    ).toBeInTheDocument();
  });
});

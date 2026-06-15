"use client";

import { useCallback, useEffect, useId, useRef, useState } from "react";

import { cn } from "@/lib/utils";

import type { CompareSearchHit, SearchFn } from "./types";

const DEBOUNCE_MS = 200;
const MIN_QUERY_CHARS = 2;

interface AddToolPickerProps {
  /** Whether the picker dialog is open. The parent owns the state so the
   *  compare-page header button can drive it via `useState`. */
  open: boolean;
  /** Called when the user closes the picker (Escape, backdrop click, X). */
  onOpenChange: (open: boolean) => void;
  /** Called with the chosen hit when the user picks a result. The parent
   *  decides what to do (push to URL, append to comparison set, etc.). */
  onPick: (hit: CompareSearchHit) => void;
  /** Async search backed by `/api/search`. Wired by the compare page. */
  search: SearchFn;
  /** Slugs already in the comparison set — these get filtered out of
   *  results so the user doesn't add the same tool twice. */
  excludedSlugs?: readonly string[];
  /** True when the parent has already hit the 4-tool ceiling. The picker
   *  still opens (so the user knows it exists) but disables submission. */
  atCapacity?: boolean;
}

/**
 * Add-to-compare picker. Modal dialog with debounced typeahead.
 *
 * SC-009 IE-2: "compare-add-tool" → opens this. Selecting a result calls
 * `onPick` and closes the dialog.
 *
 * Built without a dialog library so we don't pull in @radix-ui/react-dialog
 * for one surface — the focus trap and Escape handling are short.
 */
export function AddToolPicker({
  open,
  onOpenChange,
  onPick,
  search,
  excludedSlugs = [],
  atCapacity = false,
}: AddToolPickerProps) {
  const titleId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const dialogRef = useRef<HTMLDivElement>(null);

  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<CompareSearchHit[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeIndex, setActiveIndex] = useState(0);

  // Reset on open/close so the modal opens fresh each time.
  useEffect(() => {
    if (open) {
      setQuery("");
      setHits([]);
      setError(null);
      setActiveIndex(0);
      // Autofocus the input after the dialog renders.
      requestAnimationFrame(() => inputRef.current?.focus());
    }
  }, [open]);

  // Debounced search. Each keystroke schedules a fetch; the previous one
  // is cancelled if it hasn't fired yet, and stale results are dropped if
  // the query has changed by the time they resolve.
  useEffect(() => {
    if (!open) return;
    if (query.trim().length < MIN_QUERY_CHARS) {
      setHits([]);
      setLoading(false);
      return;
    }

    const trimmed = query.trim();
    let cancelled = false;
    const t = window.setTimeout(async () => {
      setLoading(true);
      setError(null);
      try {
        const results = await search(trimmed);
        if (cancelled) return;
        setHits(results);
        setActiveIndex(0);
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Search failed");
        setHits([]);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }, DEBOUNCE_MS);

    return () => {
      cancelled = true;
      window.clearTimeout(t);
    };
  }, [query, search, open]);

  // Filter out tools already in the comparison set.
  const filtered = hits.filter((h) => !excludedSlugs.includes(h.slug));

  const handleSelect = useCallback(
    (hit: CompareSearchHit) => {
      if (atCapacity) return;
      onPick(hit);
      onOpenChange(false);
    },
    [atCapacity, onPick, onOpenChange],
  );

  // Keyboard navigation: arrows move highlight, Enter selects, Escape closes.
  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLDivElement>) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onOpenChange(false);
        return;
      }
      if (filtered.length === 0) return;
      if (e.key === "ArrowDown") {
        e.preventDefault();
        setActiveIndex((i) => (i + 1) % filtered.length);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        setActiveIndex((i) => (i - 1 + filtered.length) % filtered.length);
      } else if (e.key === "Enter") {
        e.preventDefault();
        const hit = filtered[activeIndex];
        if (hit) handleSelect(hit);
      }
    },
    [filtered, activeIndex, handleSelect, onOpenChange],
  );

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/50 px-4 pt-16 sm:pt-24"
      role="dialog"
      aria-modal="true"
      aria-labelledby={titleId}
      data-testid="compare-add-tool-dialog"
      onClick={(e) => {
        // Backdrop click closes; clicks inside the dialog content don't.
        if (e.target === e.currentTarget) onOpenChange(false);
      }}
      onKeyDown={handleKeyDown}
    >
      <div ref={dialogRef} className="w-full max-w-md rounded-lg border bg-background shadow-lg">
        <header className="flex items-center justify-between border-b px-4 py-3">
          <h2 id={titleId} className="text-base font-semibold">
            Add a tool to compare
          </h2>
          <button
            type="button"
            className="text-sm text-muted-foreground hover:text-foreground"
            onClick={() => onOpenChange(false)}
            aria-label="Close"
            data-testid="compare-add-tool-close"
          >
            ✕
          </button>
        </header>

        <div className="px-4 pt-3">
          <input
            ref={inputRef}
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search tools…"
            className="w-full rounded-md border bg-transparent px-3 py-2 text-sm ring-ring focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/50"
            aria-label="Search tools to add"
            aria-controls={`${titleId}-listbox`}
            aria-autocomplete="list"
            data-testid="compare-add-tool-input"
          />

          {atCapacity && (
            <p
              className="mt-2 text-xs text-muted-foreground"
              role="status"
              data-testid="compare-add-tool-capacity"
            >
              Comparison is full (max 4 tools). Remove one first.
            </p>
          )}
        </div>

        <ul
          id={`${titleId}-listbox`}
          role="listbox"
          aria-busy={loading}
          className="max-h-64 overflow-y-auto p-2"
          data-testid="compare-add-tool-results"
        >
          {loading && <li className="px-2 py-3 text-xs text-muted-foreground">Searching…</li>}
          {!loading && error && (
            <li className="px-2 py-3 text-xs text-destructive" role="alert">
              {error}
            </li>
          )}
          {!loading && !error && query.trim().length < MIN_QUERY_CHARS && (
            <li className="px-2 py-3 text-xs text-muted-foreground">
              Type at least {MIN_QUERY_CHARS} characters.
            </li>
          )}
          {!loading &&
            !error &&
            query.trim().length >= MIN_QUERY_CHARS &&
            filtered.length === 0 && (
              <li className="px-2 py-3 text-xs text-muted-foreground">No matches.</li>
            )}
          {!loading &&
            !error &&
            filtered.map((hit, i) => (
              <li key={hit.slug}>
                <button
                  type="button"
                  role="option"
                  aria-selected={i === activeIndex}
                  className={cn(
                    "w-full rounded-md px-2 py-2 text-left text-sm",
                    i === activeIndex ? "bg-accent text-accent-foreground" : "hover:bg-accent/60",
                    atCapacity && "cursor-not-allowed opacity-50",
                  )}
                  onMouseEnter={() => setActiveIndex(i)}
                  onClick={() => handleSelect(hit)}
                  disabled={atCapacity}
                  data-testid={`compare-add-tool-option-${hit.slug}`}
                >
                  <div className="font-medium">{hit.name}</div>
                  <div className="text-xs text-muted-foreground">
                    {hit.category}
                    {hit.description ? ` · ${hit.description}` : ""}
                  </div>
                </button>
              </li>
            ))}
        </ul>
      </div>
    </div>
  );
}

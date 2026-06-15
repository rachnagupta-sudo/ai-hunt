"use client";

interface RemoveColumnButtonProps {
  /** Slug of the tool the column represents — used in the data-testid so
   *  E2E tests can target the exact column to remove. */
  slug: string;
  /** Display name for the aria-label (so screen readers say "Remove
   *  Cursor from comparison" instead of just "Remove"). */
  toolName: string;
  /** Called when the user confirms removal. The parent owns the
   *  comparison set; this button just signals intent. */
  onRemove: (slug: string) => void;
}

/**
 * Remove-column control. Per SC-009, comparison columns can be removed
 * down to a 1-tool minimum (which the parent renders as the "minimum-not-
 * met" empty state).
 *
 * Stays a small button rather than a destructive-confirm dialog — undo is
 * cheap (just re-add via the picker). If editorial decides removal needs
 * confirmation we can swap the click handler later.
 */
export function RemoveColumnButton({ slug, toolName, onRemove }: RemoveColumnButtonProps) {
  return (
    <button
      type="button"
      onClick={() => onRemove(slug)}
      className="inline-flex h-7 w-7 items-center justify-center rounded-full text-muted-foreground transition-colors hover:text-destructive focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/50"
      aria-label={`Remove ${toolName} from comparison`}
      data-testid={`compare-remove-${slug}`}
    >
      ✕
    </button>
  );
}

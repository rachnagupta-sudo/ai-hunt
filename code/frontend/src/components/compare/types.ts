/**
 * Lightweight DTO for tools surfaced in the compare picker. Matches the
 * field set the BE's `/api/search` will return; an upper bound on what
 * the picker actually renders. Kept here so the picker tests don't need
 * to import the real (heavier) Tool type.
 */
export interface CompareSearchHit {
  slug: string;
  name: string;
  category: string;
  /** Optional short description for the secondary line in the result. */
  description?: string;
}

/** Async search function the picker calls on each debounced keystroke.
 *  When `/api/search` lands (E05-Th01-S01-T03) the compare page just passes
 *  a fetch-wrapper here. */
export type SearchFn = (query: string) => Promise<CompareSearchHit[]>;

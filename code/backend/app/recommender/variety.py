"""Recommender — BR-7 variety dedupe.

After scoring, we have a list of `(tool, score)` pairs sorted by score
desc. The user sees a "top 6" feed (SC-007). BR-7 says:

    No category should appear more than once in the top 6.

Why: editorial honesty. If "code completion" tools were the user's three
top results we want to show their #1 tool there, then surface variety
beneath it. The non-top picks aren't dropped — they spill into a "More
worth considering" section below the fold.

## Algorithm

Greedy, score-ordered. Walk the (already-sorted) input. For each item:
  - If we have <`top_n` picks AND the item's category isn't already in
    `top`, add it to `top`.
  - Else add it to `rest`.

After the walk, if we still have <`top_n` picks (because the input had
too few categories to fill the slots), backfill from the front of
`rest` so the dashboard doesn't render with empty cards.

This keeps the top set diverse AND keeps the relative score ordering
inside `top` and `rest`. The score tie-breaker is stable — Python's sort
is, and we never re-sort.

## Public API

  apply_variety(scored, *, top_n=6) -> VarietySplit
    where VarietySplit has `top: list[T]` and `rest: list[T]`.

`scored` is a sequence of `(item, category)` pairs OR objects exposing
`.category`. We accept both so the caller can stay flexible.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar, runtime_checkable


@runtime_checkable
class _HasCategory(Protocol):
    category: str


T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class VarietySplit(Generic[T]):
    """Result of `apply_variety`.

    `top` is the dashboard "above the fold" — at most `top_n` items, no
    repeated category until backfill kicks in. `rest` is everything else,
    in the order it was rejected — the FE shows it as "More worth
    considering".
    """

    top: list[T]
    rest: list[T]


def _category_of(item: object, category_lookup: dict[int, str] | None) -> str:
    if category_lookup is not None:
        return category_lookup.get(id(item), "")
    if isinstance(item, _HasCategory):
        return item.category
    raise TypeError(
        "apply_variety: items must expose .category or be paired with a category map",
    )


def apply_variety(
    items: Iterable[T],
    *,
    top_n: int = 6,
    categories: Sequence[str] | None = None,
) -> VarietySplit[T]:
    """Split a score-sorted iterable into `(top, rest)` per BR-7.

    Args:
      items: score-sorted iterable. The function does NOT re-sort.
      top_n: target size of the top set (default 6 per SC-007).
      categories: optional parallel sequence of category strings. If given,
        items[i]'s category is `categories[i]` instead of `items[i].category`.
        Useful when items are bare ScoreBreakdown-like objects without
        category metadata attached.

    Returns:
      VarietySplit with `top` and `rest`.
    """
    if top_n < 0:
        raise ValueError("top_n must be >= 0")

    items_list: list[T] = list(items)
    if categories is not None and len(categories) != len(items_list):
        raise ValueError("categories must be the same length as items")

    cat_map: dict[int, str] | None = (
        {id(item): cat for item, cat in zip(items_list, categories, strict=True)}
        if categories is not None
        else None
    )

    top: list[T] = []
    rest: list[T] = []
    seen_categories: set[str] = set()

    for item in items_list:
        cat = _category_of(item, cat_map)
        if len(top) < top_n and cat not in seen_categories:
            top.append(item)
            seen_categories.add(cat)
        else:
            rest.append(item)

    # Backfill: if the input had fewer distinct categories than top_n, pull
    # from the front of `rest` so the dashboard isn't underfilled. The
    # result still respects score order — we draw from the highest-scoring
    # leftovers.
    while len(top) < top_n and rest:
        top.append(rest.pop(0))

    return VarietySplit(top=top, rest=rest)


__all__ = ["VarietySplit", "apply_variety"]

"""Tests for BR-7 variety dedupe."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from app.recommender.variety import VarietySplit, apply_variety


@dataclass
class Item:
    slug: str
    category: str


def _items(*pairs: tuple[str, str]) -> list[Item]:
    return [Item(slug=s, category=c) for s, c in pairs]


def test_top_6_no_repeated_category() -> None:
    """Three IDEs in the input — only the highest-scoring one ends up in
    the top set; the others spill to rest."""
    sorted_items = _items(
        ("cursor", "ide"),
        ("copilot", "ide"),
        ("windsurf", "ide"),
        ("notion", "notes"),
        ("linear", "project_mgmt"),
        ("figma", "design"),
        ("vercel", "hosting"),
        ("supabase", "database"),
    )
    split = apply_variety(sorted_items, top_n=6)
    cats = [i.category for i in split.top]
    assert len(split.top) == 6
    assert len(set(cats)) == 6  # no repeats
    assert "cursor" in {i.slug for i in split.top}  # highest IDE preserved
    rest_slugs = {i.slug for i in split.rest}
    assert "copilot" in rest_slugs and "windsurf" in rest_slugs


def test_returns_variety_split() -> None:
    sorted_items = _items(("a", "x"), ("b", "y"))
    split = apply_variety(sorted_items, top_n=6)
    assert isinstance(split, VarietySplit)


def test_preserves_score_order_in_top() -> None:
    """Greedy walk; never re-sorts. Top set comes out in input order."""
    sorted_items = _items(
        ("first", "a"),
        ("second", "b"),
        ("third", "c"),
    )
    split = apply_variety(sorted_items, top_n=6)
    assert [i.slug for i in split.top] == ["first", "second", "third"]


def test_rest_preserves_input_order() -> None:
    sorted_items = _items(
        ("a1", "a"),
        ("b1", "b"),
        ("a2", "a"),  # bumped from top
        ("a3", "a"),  # bumped from top
        ("c1", "c"),
    )
    split = apply_variety(sorted_items, top_n=6)
    # Top: a1, b1, c1 (3 picks; rest pulled into top via backfill if needed)
    # With top_n=6 and only 3 distinct cats, rest's a2/a3 get backfilled.
    assert [i.slug for i in split.top] == ["a1", "b1", "c1", "a2", "a3"]
    assert split.rest == []


def test_backfills_when_fewer_categories_than_top_n() -> None:
    """5 items, 2 distinct categories, top_n=6: top should hold all 5,
    rest empty (don't underfill the dashboard)."""
    sorted_items = _items(
        ("a1", "a"),
        ("a2", "a"),
        ("b1", "b"),
        ("a3", "a"),
        ("a4", "a"),
    )
    split = apply_variety(sorted_items, top_n=6)
    assert len(split.top) == 5
    assert split.rest == []


def test_top_n_zero_returns_empty_top_full_rest() -> None:
    sorted_items = _items(("a", "x"), ("b", "y"))
    split = apply_variety(sorted_items, top_n=0)
    assert split.top == []
    assert [i.slug for i in split.rest] == ["a", "b"]


def test_top_n_negative_raises() -> None:
    with pytest.raises(ValueError):
        apply_variety([], top_n=-1)


def test_categories_parameter_overrides_attribute() -> None:
    """Items might be bare objects (e.g. ScoreBreakdown) without a category
    attr — the caller hands a parallel categories list."""
    raw = ["hi", "lo", "med"]
    cats = ["a", "a", "b"]
    split = apply_variety(raw, top_n=6, categories=cats)
    # Top: 'hi' (cat a), 'med' (cat b); 'lo' goes to rest then backfills.
    assert split.top == ["hi", "med", "lo"]
    assert split.rest == []


def test_categories_length_mismatch_raises() -> None:
    with pytest.raises(ValueError):
        apply_variety(["a", "b"], top_n=6, categories=["x"])


def test_empty_input_is_empty_split() -> None:
    split: VarietySplit[Item] = apply_variety([], top_n=6)
    assert split.top == []
    assert split.rest == []


def test_pure_function_does_not_mutate_input() -> None:
    sorted_items = _items(("a", "x"), ("b", "y"), ("c", "x"))
    snapshot = [(i.slug, i.category) for i in sorted_items]
    apply_variety(sorted_items, top_n=6)
    assert [(i.slug, i.category) for i in sorted_items] == snapshot


def test_item_without_category_attr_raises() -> None:
    """Plain objects need the categories= override; raise loudly otherwise."""
    with pytest.raises(TypeError):
        apply_variety([object(), object()], top_n=6)


def test_seven_distinct_categories_top_6_drops_lowest() -> None:
    """7 unique categories → top 6 are picks 1..6, pick 7 goes to rest."""
    sorted_items = _items(
        ("t1", "a"),
        ("t2", "b"),
        ("t3", "c"),
        ("t4", "d"),
        ("t5", "e"),
        ("t6", "f"),
        ("t7", "g"),  # falls below top-6
    )
    split = apply_variety(sorted_items, top_n=6)
    assert [i.slug for i in split.top] == ["t1", "t2", "t3", "t4", "t5", "t6"]
    assert [i.slug for i in split.rest] == ["t7"]

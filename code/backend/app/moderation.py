"""Banned-word filter (BR-9).

Lazy-loads a newline-separated list from disk at first use. The path is
configurable via `BANNED_WORDS_PATH` so the editorial team's curated list
(E06-Th01-S01-T03) can drop in without a code change.

A tiny default list ships in-tree so the test suite + dev paths get a
sensible filter even before the human-curated list lands. The default list
is deliberately conservative — production should override it.

Matching: case-insensitive, whole-word (so "ass" doesn't match "class").
"""

from __future__ import annotations

import os
import re
import threading
from pathlib import Path

# Conservative default — overridden by data/banned_words.txt or
# BANNED_WORDS_PATH. This is a placeholder for review tests, not a content
# policy decision.
_DEFAULT_BANNED = (
    "spam",
    "scam",
    "shitty",
)

_DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "banned_words.txt"

_lock = threading.Lock()
_cached: tuple[frozenset[str], re.Pattern[str]] | None = None


def _load_words(path: Path) -> list[str]:
    """Read newline-separated words from disk. Comments (`#`) and blanks
    are skipped. Falls back silently to the in-code default if the path
    doesn't exist yet."""
    if not path.exists():
        return list(_DEFAULT_BANNED)
    out: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        word = raw.strip()
        if not word or word.startswith("#"):
            continue
        out.append(word.lower())
    return out or list(_DEFAULT_BANNED)


def _compile(words: list[str]) -> tuple[frozenset[str], re.Pattern[str]]:
    s = frozenset(w.lower() for w in words)
    if not s:
        # Pattern that matches nothing.
        return s, re.compile(r"^\b\B$")
    pattern = r"\b(?:" + "|".join(re.escape(w) for w in s) + r")\b"
    return s, re.compile(pattern, re.IGNORECASE)


def _get_state() -> tuple[frozenset[str], re.Pattern[str]]:
    global _cached
    with _lock:
        if _cached is not None:
            return _cached
        path = Path(os.environ.get("BANNED_WORDS_PATH", _DEFAULT_PATH))
        words = _load_words(path)
        _cached = _compile(words)
        return _cached


def reset_cache() -> None:
    """Test seam — drop the cached state so the next call re-reads disk."""
    global _cached
    with _lock:
        _cached = None


def contains_banned_word(text: str) -> bool:
    """True if the text matches any banned word (case-insensitive, whole-word)."""
    _, pattern = _get_state()
    return bool(pattern.search(text))


def banned_words() -> frozenset[str]:
    """Inspection / debugging — the active banned-word set."""
    s, _ = _get_state()
    return s


__all__ = ["banned_words", "contains_banned_word", "reset_cache"]

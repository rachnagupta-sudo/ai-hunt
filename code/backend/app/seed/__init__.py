"""Seed loaders.

Each module exposes a `seed(session)` callable. The full pipeline runs
via `python -m app.seed` (see __main__.py) and the per-loader entrypoints
(`python -m app.seed.tools`, etc.) work on their own for partial reseeds.
"""

from __future__ import annotations

from app.seed import news, taxonomy, tools

__all__ = ["news", "taxonomy", "tools"]

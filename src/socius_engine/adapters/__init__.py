"""Benchmark-only adapters (baselines). Never imported by the product path."""

from __future__ import annotations

from .baselines import (
    BaselineContext,
    FullContextBaseline,
    VectorBaseline,
    graphrag_tokens,
    hashing_embed,
)

__all__ = [
    "BaselineContext",
    "FullContextBaseline",
    "VectorBaseline",
    "graphrag_tokens",
    "hashing_embed",
]

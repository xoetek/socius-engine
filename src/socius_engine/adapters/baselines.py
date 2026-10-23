"""Benchmark-only context baselines (M8-T2).

Both baselines render text under the *same* token accounting as ``ContextBuilder`` (``estimate_tokens``
and the same budget), so a comparison against GraphRAG isolates the retrieval strategy rather than
the prompt size. They are selected only by the benchmark harness — never in the product path.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from ..graph.serializer import estimate_tokens
from ..graph.snapshot import GraphContext, GraphNode
from ..orchestrator.context_builder import BuiltContext

__all__ = ["BaselineContext", "VectorBaseline", "FullContextBaseline", "hashing_embed"]

_DIM = 256


def hashing_embed(text: str) -> list[float]:
    """Deterministic bag-of-words embedding (no model download required in CI).

    The reference baseline in the thesis uses ``all-MiniLM-L6-v2``; that model cannot be fetched in
    an offline/CI sandbox, so this is a plug-in stand-in with the same interface. Swapping it changes
    a single function, and the report records which embedder was used.
    """
    vector = [0.0] * _DIM
    for token in text.lower().split():
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=4).digest()
        index = int.from_bytes(digest, "big") % _DIM
        vector[index] += 1.0
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))  # both are unit-norm


@dataclass(frozen=True)
class BaselineContext:
    text: str
    tokens: int
    truncated: bool
    items: int
    strategy: str
    embedder: str = "hashing-256"
    # same prompt facts as ContextBuilder so the trace fields work for every configuration
    prompt_hash: str = ""
    events_kept: int = 0
    events_dropped: int = 0


def _node_line(node: GraphNode) -> str:
    props = "|".join(f"{k}={v}" for k, v in sorted(node.props.items()) if v is not None)
    return f"{node.label} {node.key}|{props}"


def _candidate_lines(ctx: GraphContext) -> list[tuple[str, str]]:
    """(text, source text used for similarity) for facts, events, agents, locations, items."""
    rows: list[tuple[str, str]] = []
    for node in sorted(ctx.nodes, key=lambda n: (n.label, n.key)):
        line = _node_line(node)
        source = " ".join(
            str(node.props.get(key, ""))
            for key in ("statement", "summary", "name", "predicate", "role", "kind")
        )
        rows.append((line, source or line))
    return rows


def _pack(
    header: str, rows: list[str], other: list[str], budget: int, strategy: str
) -> BaselineContext:
    lines = [header]
    truncated = False
    for line in rows:
        candidate = estimate_tokens("\n".join([*lines, line]))
        if candidate > budget:
            truncated = True
            break
        lines.append(line)
    for line in other:  # tasks last: they are cheap and mandatory
        candidate = estimate_tokens("\n".join([*lines, line]))
        if candidate > budget:
            truncated = True
            break
        lines.append(line)
    text = "\n".join(lines)
    return BaselineContext(
        text=text,
        tokens=int(estimate_tokens(text)),
        truncated=truncated,
        items=len(lines) - 1,
        strategy=strategy,
    )


class FullContextBaseline:
    """All facts and the whole dialogue, truncated to the model window (no selection)."""

    def build(
        self,
        ctx: GraphContext,
        *,
        tasks: Sequence[dict[str, Any]] = (),
        budget: int = 1200,
    ) -> BaselineContext:
        header = f"SIM t={ctx.tick} mode=full"
        rows = [line for line, _src in _candidate_lines(ctx)]
        task_lines = [f"TASK {t.get('key')}|{t.get('title')}|{t.get('status')}" for t in tasks]
        return _pack(header, rows, task_lines, budget, "full")


class VectorBaseline:
    """Top-k by embedding similarity to the agent's query, under the same budget."""

    def __init__(self, *, top_k: int = 12, embedder: str = "hashing-256") -> None:
        self.top_k = top_k
        self.embedder = embedder

    def build(
        self,
        ctx: GraphContext,
        *,
        query: str,
        tasks: Sequence[dict[str, Any]] = (),
        budget: int = 1200,
    ) -> BaselineContext:
        header = f"SIM t={ctx.tick} mode=vector k={self.top_k}"
        query_vec = hashing_embed(query)
        scored: list[tuple[float, int, str]] = []
        for index, (line, source) in enumerate(_candidate_lines(ctx)):
            scored.append((-_cosine(query_vec, hashing_embed(source)), index, line))
        scored.sort()
        rows = [line for _score, _index, line in scored[: self.top_k]]
        task_lines = [f"TASK {t.get('key')}|{t.get('title')}|{t.get('status')}" for t in tasks]
        return _pack(header, rows, task_lines, budget, "vector")


def graphrag_tokens(ctx: GraphContext, *, agent_key: str, budget: int = 1200) -> BuiltContext:
    """Reference point: the product path's own builder, for like-for-like comparison."""
    from ..orchestrator.context_builder import ContextBuilder

    return ContextBuilder(budget_tokens=budget).build(ctx, agent_key=agent_key)

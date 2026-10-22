"""Context budget: node/edge/token caps and deterministic ranking (A §1.5(f)).

``raw_limit`` in the query is deliberately oversized; ``select`` trims to the budget so that
truncation always drops the farthest, stalest nodes, at most 12 facts per subject and 15 events
survive, and edges are dropped only after their endpoints (referential closure).
"""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from dataclasses import dataclass

from .snapshot import GraphEdge, GraphNode

__all__ = ["TYPE_W", "Budget", "bfs_hops", "score", "select"]

# System 2 reflection uses max_tokens=3200 (A §1.5(f)).
TYPE_W: dict[str, float] = {
    "Agent": 1.0,
    "Location": 0.8,
    "Task": 0.9,
    "Fact": 0.6,
    "Event": 0.5,
}


@dataclass(frozen=True)
class Budget:
    max_nodes: int = 120
    max_edges: int = 200
    max_tokens: int = 1200


def score(node: GraphNode, tick: int) -> float:
    observed = int(node.props.get("observed_tick", node.props.get("updated_tick", 0)))
    age = max(0, tick - observed)
    confidence = float(node.props.get("confidence", 1.0))
    return TYPE_W.get(node.label, 0.5) * (1.0 / (1.0 + age / 20.0)) * (0.5 + 0.5 * confidence)


def bfs_hops(root_key: str, edges: list[GraphEdge], max_depth: int = 3) -> dict[str, int]:
    adj: dict[str, set[str]] = defaultdict(set)
    for e in edges:
        adj[e.source].add(e.target)
        adj[e.target].add(e.source)

    hops: dict[str, int] = {root_key: 0}
    frontier = deque([root_key])
    depth = 0
    while frontier and depth < max_depth:
        nxt: deque[str] = deque()
        for node_key in frontier:
            for neighbour in adj[node_key]:
                if neighbour not in hops:
                    hops[neighbour] = depth + 1
                    nxt.append(neighbour)
        frontier = nxt
        depth += 1
    return hops


def select(
    nodes: list[GraphNode],
    edges: list[GraphEdge],
    root_key: str,
    tick: int,
    limits: Budget,
) -> tuple[list[GraphNode], list[GraphEdge]]:
    """Deterministically trim to ``limits`` (ordering: hop asc, score desc, label, key)."""
    hop = bfs_hops(root_key, edges, max_depth=3)
    ranked = sorted(nodes, key=lambda n: (hop.get(n.key, 999), -score(n, tick), n.label, n.key))

    keep: list[GraphNode] = []
    per_anchor: Counter[str] = Counter()
    for node in ranked:
        if node.label == "Fact":
            anchor = str(node.props.get("subject_key", ""))
            if per_anchor[anchor] >= 12:
                continue
            per_anchor[anchor] += 1
        if node.label == "Event" and sum(k.label == "Event" for k in keep) >= 15:
            continue
        keep.append(node)
        if len(keep) == limits.max_nodes:
            break

    kept = {n.key for n in keep}
    kept_edges = sorted(
        (e for e in edges if e.source in kept and e.target in kept),
        key=lambda e: (e.type, e.source, e.target),
    )[: limits.max_edges]
    return keep, kept_edges

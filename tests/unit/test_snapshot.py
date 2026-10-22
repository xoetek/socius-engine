"""Snapshot checksum: deterministic, order-independent, changes on any mutation."""

from __future__ import annotations

from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode, LockToken


def _context() -> GraphContext:
    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "version": 1}),
        GraphNode(key="barris", label="Agent", props={"name": "Barris", "version": 1}),
    )
    edges = (GraphEdge(type="KNOWS", source="kael", target="barris", props={"trust": 0.3}),)
    return GraphContext(
        root_key="kael",
        tick=1,
        depth=2,
        graph_version=0,
        nodes=nodes,
        edges=edges,
        lock_tokens={"Agent:kael": LockToken(version=1, updated_tick=0)},
    )


def test_checksum_deterministic():
    assert _context().checksum() == _context().checksum()


def test_checksum_order_independent():
    a = _context()
    b = GraphContext(
        root_key="kael",
        tick=1,
        depth=2,
        graph_version=0,
        nodes=tuple(reversed(a.nodes)),
        edges=a.edges,
        lock_tokens=a.lock_tokens,
    )
    assert a.checksum() == b.checksum()


def test_checksum_changes_on_prop_change():
    a = _context()
    mutated = a.model_copy(
        update={
            "nodes": (
                GraphNode(key="kael", label="Agent", props={"name": "Kael", "version": 2}),
                a.nodes[1],
            )
        }
    )
    assert a.checksum() != mutated.checksum()


def test_checksum_is_64_hex():
    checksum = _context().checksum()
    assert len(checksum) == 64 and all(c in "0123456789abcdef" for c in checksum)

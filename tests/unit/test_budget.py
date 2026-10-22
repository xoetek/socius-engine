"""Budget ranking: hop-first, fact-per-subject cap, event cap, referential closure."""

from __future__ import annotations

from socius_engine.graph.budget import Budget, bfs_hops, score, select
from socius_engine.graph.snapshot import GraphEdge, GraphNode


def _node(key, label, **props):
    return GraphNode(key=key, label=label, props=props)


def test_bfs_hops_from_root():
    edges = [
        GraphEdge(type="KNOWS", source="kael", target="barris"),
        GraphEdge(type="KNOWS", source="barris", target="marta"),
    ]
    hops = bfs_hops("kael", edges, max_depth=3)
    assert hops == {"kael": 0, "barris": 1, "marta": 2}


def test_select_orders_by_hop_then_score():
    root = _node("kael", "Agent", confidence=1.0)
    near = _node("barris", "Agent", confidence=1.0)
    far = _node("marta", "Agent", confidence=1.0)
    edges = [
        GraphEdge(type="KNOWS", source="kael", target="barris"),
        GraphEdge(type="KNOWS", source="barris", target="marta"),
    ]
    nodes = [far, root, near]
    kept, _ = select(nodes, edges, "kael", tick=0, limits=Budget(max_nodes=2, max_edges=10))
    assert [n.key for n in kept] == ["kael", "barris"]


def test_fact_per_subject_cap():
    nodes = [_node(f"f_{i}", "Fact", subject_key="barris", confidence=0.9) for i in range(20)]
    kept, _ = select(nodes, [], "kael", tick=0, limits=Budget(max_nodes=100, max_edges=100))
    facts = [n for n in kept if n.label == "Fact"]
    assert len(facts) == 12  # at most 12 facts per subject


def test_event_cap():
    nodes = [_node(f"e_{i}", "Event", confidence=0.9) for i in range(30)]
    kept, _ = select(nodes, [], "kael", tick=0, limits=Budget(max_nodes=100, max_edges=100))
    events = [n for n in kept if n.label == "Event"]
    assert len(events) == 15


def test_edges_never_dangle_after_nodes():
    root = _node("kael", "Agent")
    far = _node("marta", "Agent")
    edges = [GraphEdge(type="KNOWS", source="kael", target="faraway")]
    kept, kept_edges = select(
        [root, far], edges, "kael", tick=0, limits=Budget(max_nodes=1, max_edges=10)
    )
    kept_keys = {n.key for n in kept}
    assert all(e.source in kept_keys and e.target in kept_keys for e in kept_edges)


def test_score_decays_with_age():
    fresh = _node("f1", "Fact", observed_tick=10, confidence=1.0)
    stale = _node("f2", "Fact", observed_tick=0, confidence=1.0)
    assert score(fresh, tick=10) > score(stale, tick=10)

"""M5-T2: deterministic, budgeted context rendering (WN_04)."""

from __future__ import annotations

from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.orchestrator import ContextBuilder


def _graph(n_nodes: int = 80, *, secret: bool = False) -> GraphContext:
    nodes = [
        GraphNode(
            key="kael",
            label="Agent",
            props={
                "name": "Kael",
                "role": "szynkarz",
                "mood": 0.6,
                "energy": 0.8,
                "gold": 14,
                "visibility": "PUBLIC",
                "source": "world_init",
            },
        ),
        GraphNode(
            key="barris",
            label="Agent",
            props={
                "name": "Barris",
                "role": "najemnik",
                "visibility": "PUBLIC",
                "source": "world_init",
            },
        ),
    ]
    for i in range(n_nodes):
        nodes.append(
            GraphNode(
                key=f"f_{i:03d}",
                label="Fact",
                props={
                    "subject_key": "barris",
                    "predicate": "LUBI",
                    "object_key": "kael",
                    "confidence": 0.9,
                    "truth": "objective",
                    "visibility": "SECRET" if secret else "PUBLIC",
                    "source": "llm",
                    "observed_tick": i,
                },
            )
        )
    edges = [GraphEdge(type="KNOWS", source="kael", target="barris", props={})]
    return GraphContext(
        root_key="kael", tick=10, depth=2, graph_version=1, nodes=tuple(nodes), edges=tuple(edges)
    )


def _build(budget: int, **kw) -> object:
    return ContextBuilder(budget_tokens=budget).build(
        _graph(**kw),
        agent_key="kael",
        tasks=[{"key": "t_seed_debt", "title": "Ściągnąć dług", "status": "open", "priority": 7}],
    )


def test_s1_budget_enforced():
    built = _build(1200)
    assert built.tokens <= 1200
    assert built.truncated is True


def test_s2_budget_allows_more():
    s1 = _build(1200)
    s2 = _build(3200)
    assert s2.tokens > s1.tokens
    assert s2.tokens <= 3200


def test_render_is_deterministic():
    assert _build(1200).text == _build(1200).text
    assert _build(1200).prompt_hash == _build(1200).prompt_hash


def test_sections_and_provenance():
    text = _build(3200).text
    assert text.startswith("SIM t=10")
    assert "AGENT a:kael|Kael" in text
    assert "ZADANIE t_seed_debt" in text
    assert "PRAWDA" in text
    assert "vis=PUBLIC" in text and "src=" in text


def test_truncation_drops_farthest_first():
    built = _build(1200)
    text = built.text
    assert "f_000" in text  # freshest/earliest kept
    assert "f_079" not in text  # farthest dropped

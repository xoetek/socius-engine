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
    assert s2.tokens >= s1.tokens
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


def test_s2_mode_gets_s2_budget():
    """mode='S2' must relax the budget to 3200 (audit round 11)."""
    ctx = _graph()
    s1 = ContextBuilder().build(ctx, agent_key="kael", mode="S1")
    s2 = ContextBuilder().build(ctx, agent_key="kael", mode="S2")
    assert s1.tokens <= 1200
    assert s2.tokens >= s1.tokens
    assert s2.tokens <= 3200


def test_secret_nodes_never_rendered():
    """Defence in depth: an unfiltered slice must not leak SECRET facts (INV-13)."""
    built = ContextBuilder(budget_tokens=3200).build(
        _graph(secret=True),
        agent_key="kael",
    )
    assert "f_000" not in built.text
    assert "SECRET" not in built.text


def test_owned_nodes_visible_to_owner():
    from socius_engine.graph.snapshot import GraphContext, GraphNode

    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
        GraphNode(
            key="f_own",
            label="Fact",
            props={
                "subject_key": "kael",
                "predicate": "UKRYWA",
                "object_key": "kael",
                "visibility": "OWNER",
                "owner_id": "kael",
                "truth": "claim",
            },
        ),
    )
    ctx = GraphContext(root_key="kael", tick=1, depth=1, graph_version=0, nodes=nodes, edges=())
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael")
    assert "f_own" in built.text


# -- X2-T2.4/T5.2: current location and co-location ----------------------------


def _located() -> GraphContext:
    nodes = tuple(
        GraphNode(key=key, label=label, props={"name": key.title(), "visibility": "PUBLIC"})
        for key, label in (
            ("kael", "Agent"),
            ("barris", "Agent"),
            ("marta", "Agent"),
            ("rynek", "Location"),
            ("karczma", "Location"),
        )
    )
    edges = (
        GraphEdge(type="LOCATED_IN", source="kael", target="rynek", props={}),
        GraphEdge(type="LOCATED_IN", source="barris", target="rynek", props={}),
        GraphEdge(type="LOCATED_IN", source="marta", target="karczma", props={}),
        # a closed edge must be ignored
        GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={"valid_to_tick": 3}),
    )
    return GraphContext(
        root_key="kael", tick=10, depth=2, graph_version=1, nodes=nodes, edges=edges
    )


def test_current_location_and_co_located_agents():
    built = ContextBuilder(budget_tokens=1200).build(_located(), agent_key="kael")
    line = next(x for x in built.text.splitlines() if x.startswith("LOKALIZACJA"))
    assert line == "LOKALIZACJA l:rynek|wspolobecni=a:barris"
    assert built.tokens <= 1200


def test_location_line_is_deterministic():
    a = ContextBuilder(budget_tokens=1200).build(_located(), agent_key="kael")
    b = ContextBuilder(budget_tokens=1200).build(_located(), agent_key="kael")
    assert a.text == b.text and a.prompt_hash == b.prompt_hash


def test_unknown_location_is_explicit():
    built = ContextBuilder(budget_tokens=1200).build(_graph(n_nodes=0), agent_key="kael")
    assert "LOKALIZACJA l:?|wspolobecni=-" in built.text


def test_location_line_does_not_evict_events():
    """The readability line is cheap enough that all dialogue events survive the 1 200 budget."""
    events = [
        {
            "key": f"e_{i:02d}",
            "kind": "dialogue",
            "tick": i,
            "actor_key": "kael",
            "target_key": "barris",
            "summary": f"Rozmowa numer {i} o dlugu i terminie splaty.",
        }
        for i in range(12)
    ]
    built = ContextBuilder(budget_tokens=1200).build(_located(), agent_key="kael", events=events)
    assert "LOKALIZACJA l:rynek" in built.text
    assert built.events_kept == 12
    assert built.events_dropped == 0
    assert built.tokens <= 1200

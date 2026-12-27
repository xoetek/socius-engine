"""D38-T5: relationship props rendered only on outgoing KNOWS edges (S1 prompt)."""

from __future__ import annotations

from typing import Any

from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.orchestrator.context_builder import ContextBuilder


def _fact(key: str = "f_pub") -> GraphNode:
    return GraphNode(
        key=key,
        label="Fact",
        props={
            "subject_key": "barris",
            "predicate": "LUBI",
            "object_key": "kael",
            "confidence": 0.9,
            "truth": "objective",
            "visibility": "PUBLIC",
            "source": "llm",
            "observed_tick": 1,
        },
    )


def _node(key: str, label: str = "Agent", **props: Any) -> GraphNode:
    base: dict[str, Any] = {"name": key.title(), "visibility": "PUBLIC"}
    base.update(props)
    return GraphNode(key=key, label=label, props=base)


def _ctx(nodes: tuple[GraphNode, ...], edges: tuple[GraphEdge, ...]) -> GraphContext:
    # D93: every pair of agents has introduced itself so display names follow the claim map.
    agents = [n for n in nodes if n.label == "Agent"]
    calls = tuple(
        GraphEdge(
            type="CALLS",
            source=source.key,
            target=target.key,
            props={"name": str(target.props.get("name") or target.key), "learned_tick": 0},
        )
        for source in agents
        for target in agents
        if source.key != target.key
    )
    return GraphContext(
        root_key="kael",
        tick=10,
        depth=2,
        graph_version=1,
        nodes=nodes,
        edges=(*edges, *calls),
        lock_tokens={},
    )


def _build(ctx: GraphContext, *, agent_key: str = "kael", budget: int = 3200) -> Any:
    return ContextBuilder(budget_tokens=budget).build(ctx, agent_key=agent_key)


def test_outgoing_knows_edge_renders_trust_and_affinity() -> None:
    nodes = (
        _node("kael"),
        _node("a:barris"),
        _node("f_pub", "Fact"),
    )
    edges = (
        GraphEdge(
            type="KNOWS", source="kael", target="a:barris", props={"trust": 0.3, "affinity": 0.4}
        ),
    )
    built = _build(_ctx(nodes, edges))
    lines = built.text.splitlines()
    assert "KRAW a:kael (Kael)|KNOWS|a:barris (A:Barris)|trust=0.3|aff=0.4" in lines


def test_seeded_raw_key_outgoing_edge_renders_target_handle() -> None:
    """Real seeded graphs store raw keys: target Agent renders as ``a:<key>``."""
    nodes = (_node("kael"), _node("barris"))
    edges = (
        GraphEdge(
            type="KNOWS", source="kael", target="barris", props={"trust": 0.3, "affinity": 0.4}
        ),
    )
    built = _build(_ctx(nodes, edges))
    assert "KRAW a:kael (Kael)|KNOWS|a:barris (Barris)|trust=0.3|aff=0.4" in built.text.splitlines()


def test_outgoing_edge_formats_float_noise_deterministically() -> None:
    nodes = (_node("kael"), _node("barris"))
    edges = (
        GraphEdge(
            type="KNOWS",
            source="kael",
            target="barris",
            props={"trust": 0.30000000000000004, "affinity": 0.4},
        ),
    )
    built = _build(_ctx(nodes, edges))
    assert "KRAW a:kael (Kael)|KNOWS|a:barris (Barris)|trust=0.3|aff=0.4" in built.text.splitlines()


def test_incoming_knows_edge_stays_bare_for_both_directions() -> None:
    # kael -> barris when asking barris is incoming: bare.
    nodes = (_node("kael"), _node("barris"))
    edges = (
        GraphEdge(
            type="KNOWS", source="kael", target="barris", props={"trust": 0.3, "affinity": 0.4}
        ),
    )
    incoming_to_barris = _build(_ctx(nodes, edges), agent_key="barris")
    assert "KRAW a:kael (Kael)|KNOWS|a:barris (Barris)" in incoming_to_barris.text.splitlines()
    assert "trust=" not in incoming_to_barris.text
    assert "aff=" not in incoming_to_barris.text

    # barris -> kael when asking kael is incoming: bare.
    edges_other = (
        GraphEdge(
            type="KNOWS", source="barris", target="kael", props={"trust": 0.3, "affinity": 0.4}
        ),
    )
    incoming_to_kael = _build(_ctx(nodes, edges_other), agent_key="kael")
    assert "KRAW a:barris (Barris)|KNOWS|a:kael (Kael)" in incoming_to_kael.text.splitlines()
    assert "trust=" not in incoming_to_kael.text
    assert "aff=" not in incoming_to_kael.text


def test_bare_edge_with_empty_props_is_unchanged() -> None:
    nodes = (_node("kael"), _fact("f_pub"))
    edges = (GraphEdge(type="KNOWS", source="kael", target="f_pub", props={}),)
    built = _build(_ctx(nodes, edges))
    assert "KRAW a:kael (Kael)|KNOWS|f_pub" in built.text.splitlines()
    assert "trust=" not in built.text
    assert "aff=" not in built.text


def test_only_one_present_prop_is_appended() -> None:
    nodes = (_node("kael"), _node("a:barris"))
    trust_only = _ctx(
        nodes,
        (GraphEdge(type="KNOWS", source="kael", target="a:barris", props={"trust": 0.3}),),
    )
    assert (
        "KRAW a:kael (Kael)|KNOWS|a:barris (A:Barris)|trust=0.3"
        in _build(trust_only).text.splitlines()
    )

    aff_only = _ctx(
        nodes,
        (GraphEdge(type="KNOWS", source="kael", target="a:barris", props={"affinity": 0.4}),),
    )
    assert (
        "KRAW a:kael (Kael)|KNOWS|a:barris (A:Barris)|aff=0.4" in _build(aff_only).text.splitlines()
    )


def test_render_is_deterministic_same_text_and_hash() -> None:
    nodes = (_node("kael"), _node("a:barris"))
    edges = (
        GraphEdge(
            type="KNOWS", source="kael", target="a:barris", props={"trust": 0.3, "affinity": 0.4}
        ),
    )
    ctx = _ctx(nodes, edges)
    first = _build(ctx)
    second = _build(ctx)
    assert first.text == second.text
    assert first.prompt_hash == second.prompt_hash


def test_non_knows_edge_with_relation_props_stays_bare() -> None:
    nodes = (_node("kael"), _node("barris"))
    edges = (
        GraphEdge(
            type="KNOWS_ABOUT",
            source="kael",
            target="barris",
            props={"trust": 0.3, "affinity": 0.4},
        ),
    )
    built = _build(_ctx(nodes, edges))
    assert "KRAW a:kael (Kael)|KNOWS_ABOUT|a:barris (Barris)" in built.text.splitlines()
    assert "trust=" not in built.text
    assert "aff=" not in built.text


def test_s2_mode_uses_the_same_edge_rendering() -> None:
    nodes = (_node("kael"), _node("a:barris"))
    edges = (
        GraphEdge(
            type="KNOWS", source="kael", target="a:barris", props={"trust": 0.3, "affinity": 0.4}
        ),
    )
    built = ContextBuilder().build(_ctx(nodes, edges), agent_key="kael", mode="S2")
    assert (
        "KRAW a:kael (Kael)|KNOWS|a:barris (A:Barris)|trust=0.3|aff=0.4" in built.text.splitlines()
    )

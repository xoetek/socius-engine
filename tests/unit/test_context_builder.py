"""M5-T2: deterministic, budgeted context rendering (WN_04)."""

from __future__ import annotations

import pytest

from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.orchestrator import ContextBuilder
from socius_engine.orchestrator.context_builder import SECTION_ORDER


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
                "traits": ["lojalny", "podejrzliwy"],
                "social": 0.5,
                "purpose": 0.5,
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
    # D45-T3: the core AGENT line grew with needs but stays mandatory and intact; non-core
    # facts are what gets truncated under the unchanged S1 budget.
    agent_line = next(x for x in built.text.splitlines() if x.startswith("AGENT a:kael"))
    assert agent_line.endswith("|social=0.50|purpose=0.50")
    assert "ZADANIE t_seed_debt" in built.text
    assert "f_079" not in built.text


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
    assert text.splitlines()[1] == "DZIEN 1 | faza=wieczor | godzina=12 | noc=nie"
    assert "AGENT a:kael (Kael)" in text
    assert "ZADANIE t_seed_debt" in text
    assert "PRAWDA" in text
    assert "vis=PUBLIC" in text and "src=" in text
    line = next(x for x in text.splitlines() if x.startswith("FAKT f_000"))
    assert line.endswith("|vis=PUBLIC|src=llm|t=0|via=PUBLIC")


def test_traits_render_after_gold_in_seed_order():
    """D39-T1: traits appear comma-joined, in seed order, after the gold bit."""
    built = _build(3200)
    line = next(x for x in built.text.splitlines() if x.startswith("AGENT a:kael"))
    assert line == (
        "AGENT a:kael (Kael)|szynkarz|mood=0.60|energy=0.80|gold=14|"
        "traits=lojalny,podejrzliwy|social=0.50|purpose=0.50"
    )
    assert "traits=lojalny,podejrzliwy" in line
    again = _build(3200)
    assert again.text == built.text and again.prompt_hash == built.prompt_hash


def test_agent_without_traits_renders_byte_identical_to_old_line():
    """D39-T1: absent/empty/non-sequence traits leave the AGENT line unchanged."""
    base: dict[str, object] = {
        "name": "Anon",
        "role": "gosc",
        "mood": -0.2,
        "energy": 0.55,
        "gold": 3,
        "visibility": "PUBLIC",
    }
    old_line = "AGENT a:anon (Anon)|gosc|mood=-0.20|energy=0.55|gold=3"
    for extra in ({}, {"traits": []}, {"traits": ()}, {"traits": "lojalny,podejrzliwy"}):
        node = GraphNode(key="anon", label="Agent", props={**base, **extra})
        ctx = GraphContext(
            root_key="anon", tick=1, depth=1, graph_version=0, nodes=(node,), edges=()
        )
        built = ContextBuilder(budget_tokens=1200).build(ctx, agent_key="anon")
        line = next(x for x in built.text.splitlines() if x.startswith("AGENT a:anon"))
        assert line == old_line
        assert "traits=" not in line
        assert "social=" not in line and "purpose=" not in line
        again = ContextBuilder(budget_tokens=1200).build(ctx, agent_key="anon")
        assert again.text == built.text and again.prompt_hash == built.prompt_hash


def test_absent_needs_render_byte_identical_to_pre_d45_line_with_traits():
    """D45-T3: present traits but absent needs keep the exact D39 AGENT line."""
    props: dict[str, object] = {
        "name": "Kael",
        "role": "szynkarz",
        "mood": 0.6,
        "energy": 0.8,
        "gold": 14,
        "traits": ["lojalny", "podejrzliwy"],
        "visibility": "PUBLIC",
    }
    old_line = (
        "AGENT a:kael (Kael)|szynkarz|mood=0.60|energy=0.80|gold=14|traits=lojalny,podejrzliwy"
    )
    for extra in ({}, {"social": None, "purpose": None}):
        node = GraphNode(key="kael", label="Agent", props={**props, **extra})
        ctx = GraphContext(
            root_key="kael", tick=1, depth=1, graph_version=0, nodes=(node,), edges=()
        )
        built = ContextBuilder(budget_tokens=1200).build(ctx, agent_key="kael")
        line = next(x for x in built.text.splitlines() if x.startswith("AGENT a:kael"))
        assert line == old_line
        assert "social=" not in line and "purpose=" not in line


def test_needs_render_in_fixed_order_with_two_decimals():
    """D45-T3: social then purpose after traits, 2 dp, each rendered only when present."""
    base: dict[str, object] = {
        "name": "Kael",
        "role": "szynkarz",
        "mood": 0.6,
        "energy": 0.8,
        "gold": 14,
        "traits": ["lojalny"],
        "visibility": "PUBLIC",
    }
    cases = (
        (
            {"social": 0.6, "purpose": 0.4},
            "AGENT a:kael (Kael)|szynkarz|mood=0.60|energy=0.80|gold=14|"
            "traits=lojalny|social=0.60|purpose=0.40",
        ),
        (
            {"purpose": 0.444},
            "AGENT a:kael (Kael)|szynkarz|mood=0.60|energy=0.80|gold=14|traits=lojalny|purpose=0.44",
        ),
        (
            {"social": 0},
            "AGENT a:kael (Kael)|szynkarz|mood=0.60|energy=0.80|gold=14|traits=lojalny|social=0.00",
        ),
    )
    for extra, expected in cases:
        node = GraphNode(key="kael", label="Agent", props={**base, **extra})
        ctx = GraphContext(
            root_key="kael", tick=1, depth=1, graph_version=0, nodes=(node,), edges=()
        )
        built = ContextBuilder(budget_tokens=1200).build(ctx, agent_key="kael")
        line = next(x for x in built.text.splitlines() if x.startswith("AGENT a:kael"))
        assert line == expected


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
        # D93: kael has learned barris's name by introduction.
        GraphEdge(
            type="CALLS",
            source="kael",
            target="barris",
            props={"name": "Barris", "learned_tick": 0},
        ),
    )
    return GraphContext(
        root_key="kael", tick=10, depth=2, graph_version=1, nodes=nodes, edges=edges
    )


def test_current_location_and_co_located_agents():
    built = ContextBuilder(budget_tokens=1200).build(_located(), agent_key="kael")
    line = next(x for x in built.text.splitlines() if x.startswith("LOKALIZACJA"))
    assert line == "LOKALIZACJA l:rynek|wspolobecni=a:barris (Barris)"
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


# -- D36-T1: renderer fails closed -------------------------------------------


def _fact_node(key: str, **props: object) -> GraphNode:
    base: dict[str, object] = {
        "subject_key": "kael",
        "predicate": "LUBI",
        "object_literal": "x",
        "confidence": 0.9,
        "truth": "objective",
        "visibility": "PUBLIC",
        "source": "llm",
        "observed_tick": 1,
    }
    base.update(props)
    return GraphNode(key=key, label="Fact", props=base)


def test_missing_root_fails_closed_no_node_lines():
    """D36-T1(a): a slice lacking the root authorises nothing."""
    nodes = (
        GraphNode(key="other", label="Agent", props={"name": "Other", "visibility": "PUBLIC"}),
        _fact_node("f_secret", visibility="SECRET"),
    )
    ctx = GraphContext(
        root_key="kael",
        tick=5,
        depth=2,
        graph_version=0,
        nodes=nodes,
        edges=(GraphEdge(type="KNOWS", source="other", target="f_secret", props={}),),
    )
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael")
    assert built.sections["PRAWDA"] == ()
    assert built.sections["PRZEKONANIA"] == ()
    assert built.sections["RELACJE"] == ()
    # D44-T1: the DZIEN day/phase header is still rendered (a header line, not a node leak).
    lines = built.text.splitlines()
    assert lines[0] == "SIM t=5 d=2 mode=S1"
    assert lines[1] == "DZIEN 1 | faza=poludnie | godzina=6 | noc=nie"
    assert built.sections["AGENT"] == ("DZIEN 1 | faza=poludnie | godzina=6 | noc=nie",)
    assert not any(
        line.startswith("AGENT ")
        or line.startswith(("FAKT ", "ITEM ", "MIEJSCE ", "ZDARZ ", "KRAW "))
        for line in lines
    )
    assert "f_secret" not in built.text
    assert "SECRET" not in built.text


def test_edge_to_withheld_node_never_appears_in_raw_text():
    """D36-T1(b): an edge is rendered only when both endpoints are authorised."""
    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
        _fact_node("f_pub"),
        _fact_node("f_secret", visibility="SECRET"),
    )
    edges = (
        GraphEdge(type="KNOWS", source="kael", target="f_pub", props={}),
        GraphEdge(type="KNOWS", source="kael", target="f_secret", props={}),
    )
    ctx = GraphContext(root_key="kael", tick=10, depth=2, graph_version=0, nodes=nodes, edges=edges)
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael")
    assert "f_pub" in built.text
    assert "KRAW a:kael (Kael)|KNOWS|f_pub" in built.text
    assert "f_secret" not in built.text
    assert "SECRET" not in built.text


def test_location_nodes_are_exclusive_and_scoped():
    """D36-T1(c)/T3 defence: on-location LOCATION nodes render, off-location never do."""
    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
        GraphNode(key="rynek", label="Location", props={"name": "Rynek", "visibility": "PUBLIC"}),
        GraphNode(
            key="karczma", label="Location", props={"name": "Karczma", "visibility": "PUBLIC"}
        ),
        GraphNode(
            key="i_on",
            label="Item",
            props={
                "name": "kubek",
                "kind": "tool",
                "visibility": "LOCATION",
                "location_key": "rynek",
            },
        ),
        GraphNode(
            key="i_off",
            label="Item",
            props={
                "name": "koszyk",
                "kind": "tool",
                "visibility": "LOCATION",
                "location_key": "karczma",
            },
        ),
        _fact_node("f_on", visibility="LOCATION", location_key="rynek", truth="objective"),
        _fact_node("f_off", visibility="LOCATION", location_key="karczma", truth="claim"),
    )
    edges = (
        GraphEdge(
            type="LOCATED_IN",
            source="kael",
            target="rynek",
            props={"valid_from_tick": 0, "valid_to_tick": None},
        ),
        # closed edge to the other location must be ignored
        GraphEdge(
            type="LOCATED_IN",
            source="kael",
            target="karczma",
            props={"valid_from_tick": 0, "valid_to_tick": 3},
        ),
        # LOCATION is exclusive: even a belief edge cannot admit the off-location fact
        GraphEdge(
            type="KNOWS_ABOUT",
            source="kael",
            target="f_off",
            props={"learned_tick": 0},
        ),
    )
    ctx = GraphContext(root_key="kael", tick=10, depth=2, graph_version=0, nodes=nodes, edges=edges)
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael")
    assert "i_on" in built.text and "f_on" in built.text
    assert "i_off" not in built.text and "f_off" not in built.text
    assert "vis=LOCATION" in built.text
    fact_line = next(line for line in built.text.splitlines() if line.startswith("FAKT f_on"))
    assert fact_line.endswith("|vis=LOCATION|src=llm|t=1|via=PUBLIC")
    assert any("f_on" in line for line in built.sections["PRAWDA"])
    assert built.sections["PRZEKONANIA"] == ()


# -- D36-T2: PRAWDA/PRZEKONANIA by belief admission + provenance ---------------


def test_believed_secret_fact_is_przekonanie_with_belief_provenance():
    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
        _fact_node("f_belief", visibility="SECRET", truth="objective"),
    )
    edges = (
        GraphEdge(
            type="KNOWS_ABOUT",
            source="kael",
            target="f_belief",
            props={"learned_tick": 4},
        ),
    )
    ctx = GraphContext(root_key="kael", tick=10, depth=2, graph_version=0, nodes=nodes, edges=edges)
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael")
    assert any("f_belief" in line for line in built.sections["PRZEKONANIA"])
    assert built.sections["PRAWDA"] == ()
    assert "PRZEKONANIA" in built.text
    line = next(x for x in built.text.splitlines() if x.startswith("FAKT f_belief"))
    assert line.endswith("|vis=SECRET|src=llm|t=1|learn=4|via=KNOWS_ABOUT")

    again = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael")
    assert again.text == built.text and again.prompt_hash == built.prompt_hash


def test_missing_learned_tick_is_zero_and_edge_choice_is_deterministic():
    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
        _fact_node("f_belief", visibility="SECRET"),
    )
    edges = (
        GraphEdge(
            type="PERCEIVED",
            source="kael",
            target="f_belief",
            props={"learned_tick": 7},
        ),
        GraphEdge(type="KNOWS_ABOUT", source="kael", target="f_belief", props={}),
    )
    ctx = GraphContext(root_key="kael", tick=10, depth=2, graph_version=0, nodes=nodes, edges=edges)
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael")
    line = next(x for x in built.text.splitlines() if x.startswith("FAKT f_belief"))
    assert "learn=0|via=KNOWS_ABOUT" in line


def test_fact_sections_follow_admission_not_truth():
    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
        _fact_node("f_public_claim", truth="claim", visibility="PUBLIC"),
        _fact_node("f_public_obj", truth="objective", visibility="PUBLIC"),
        _fact_node("f_public_believed", truth="claim", visibility="PUBLIC"),
        _fact_node("f_owner_claim", truth="claim", visibility="OWNER", owner_id="kael"),
    )
    edges = (
        GraphEdge(
            type="KNOWS_ABOUT",
            source="kael",
            target="f_public_believed",
            props={"learned_tick": 2},
        ),
    )
    ctx = GraphContext(root_key="kael", tick=10, depth=2, graph_version=0, nodes=nodes, edges=edges)
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael")
    prawda = "\n".join(built.sections["PRAWDA"])
    for key in ("f_public_claim", "f_public_obj", "f_public_believed", "f_owner_claim"):
        assert key in prawda
    assert built.sections["PRZEKONANIA"] == ()
    lines = {
        line.split()[1].split("|", 1)[0]: line
        for line in built.text.splitlines()
        if line.startswith("FAKT ")
    }
    assert lines["f_public_claim"].endswith("|via=PUBLIC")
    assert lines["f_public_obj"].endswith("|via=PUBLIC")
    assert lines["f_public_believed"].endswith("|via=PUBLIC")
    assert "learn=" not in lines["f_public_believed"]
    assert lines["f_owner_claim"].endswith("|via=OWNER")


# -- D44-T1: deterministic DZIEN line in the mandatory core bucket ------------


@pytest.mark.parametrize(
    "tick,expected",
    [
        (0, "DZIEN 1 | faza=rano | godzina=0 | noc=tak"),
        (4, "DZIEN 1 | faza=rano | godzina=4 | noc=tak"),
        (5, "DZIEN 1 | faza=poludnie | godzina=6 | noc=nie"),
        (19, "DZIEN 1 | faza=noc | godzina=22 | noc=tak"),
        (20, "DZIEN 2 | faza=rano | godzina=0 | noc=tak"),
        (39, "DZIEN 2 | faza=noc | godzina=22 | noc=tak"),
        (40, "DZIEN 3 | faza=rano | godzina=0 | noc=tak"),
    ],
)
def test_dzien_line_is_second_header_at_day_phase_boundaries(tick: int, expected: str):
    ctx = _graph(n_nodes=0).model_copy(update={"tick": tick})
    built = ContextBuilder(budget_tokens=1200).build(ctx, agent_key="kael")
    lines = built.text.splitlines()
    assert lines[0] == f"SIM t={tick} d=2 mode=S1"
    assert lines[1] == expected
    assert built.sections["AGENT"][0] == expected
    again = ContextBuilder(budget_tokens=1200).build(ctx, agent_key="kael")
    assert again.text == built.text and again.prompt_hash == built.prompt_hash


def test_dzien_line_is_mandatory_core_and_survives_tiny_budget():
    built = ContextBuilder(budget_tokens=1).build(
        _graph(),
        agent_key="kael",
        tasks=[{"key": "t_seed_debt", "title": "Ściągnąć dług", "status": "open"}],
    )
    lines = built.text.splitlines()
    assert built.truncated is True
    assert lines[0] == "SIM t=10 d=2 mode=S1"
    assert lines[1] == "DZIEN 1 | faza=wieczor | godzina=12 | noc=nie"
    assert built.sections["AGENT"][0] == "DZIEN 1 | faza=wieczor | godzina=12 | noc=nie"


def _rich_context() -> tuple[GraphContext, list[dict[str, object]]]:
    nodes = (
        GraphNode(
            key="kael",
            label="Agent",
            props={"name": "Kael", "role": "szynkarz", "visibility": "PUBLIC"},
        ),
        GraphNode(key="barris", label="Agent", props={"name": "Barris", "visibility": "PUBLIC"}),
        GraphNode(key="marta", label="Agent", props={"name": "Marta", "visibility": "PUBLIC"}),
        GraphNode(key="rynek", label="Location", props={"name": "Rynek", "kind": "square"}),
        _fact_node("f_pub"),
        _fact_node("f_belief", visibility="SECRET", truth="claim"),
        GraphNode(
            key="i_on",
            label="Item",
            props={
                "name": "kubek",
                "kind": "tool",
                "visibility": "LOCATION",
                "location_key": "rynek",
            },
        ),
    )
    edges = (
        GraphEdge(
            type="LOCATED_IN",
            source="kael",
            target="rynek",
            props={"valid_from_tick": 0, "valid_to_tick": None},
        ),
        GraphEdge(type="KNOWS", source="kael", target="barris", props={"trust": 0.5}),
        GraphEdge(type="KNOWS", source="barris", target="marta", props={}),
        GraphEdge(type="KNOWS_ABOUT", source="kael", target="f_belief", props={"learned_tick": 2}),
    )
    ctx = GraphContext(root_key="kael", tick=10, depth=2, graph_version=1, nodes=nodes, edges=edges)
    events: list[dict[str, object]] = [
        {
            "key": "e_0",
            "kind": "dialogue",
            "tick": 9,
            "actor_key": "kael",
            "target_key": "barris",
            "summary": "hej",
        }
    ]
    return ctx, events


def test_every_rendered_line_prefix_is_allowlisted():
    allowlist = {
        "SIM",
        "DZIEN",
        *SECTION_ORDER,
        "LOKALIZACJA",
        "ZASADA:",
        "ZADANIE",
        "PYTANIE",
        "ZDARZ",
        "FAKT",
        "ITEM",
        "PRZEDMIOT",
        "MIEJSCE",
        "LEGENDA:",
        "KRAW",
        "DALSZE",
        "KRAWEDZIE",
    }
    ctx, events = _rich_context()
    built = ContextBuilder(budget_tokens=3200).build(
        ctx,
        agent_key="kael",
        tasks=[{"key": "t_seed_debt", "title": "Ściągnąć dług", "status": "open"}],
        events=events,
    )
    prefixes = {line.split(" ", 1)[0] for line in built.text.splitlines()}
    assert prefixes <= allowlist, f"unexpected line prefixes: {sorted(prefixes - allowlist)}"
    for header in ("SIM", "DZIEN", "ZADANIA", "RELACJE", "PRAWDA", "PRZEKONANIA", "ZDARZENIA"):
        assert header in prefixes
    assert "DALSZE" in prefixes and "KRAWEDZIE" in prefixes


def test_d96_day_header_adds_hour_and_night_only():
    from socius_engine.api import ClockConfig, clock_for

    tick = 80  # year 2, day 5, spring, morning at 20 ticks/day and days_per_year=4
    view = clock_for(tick, ClockConfig(ticks_per_day=20, days_per_year=4))
    assert (view.day, view.year, view.day_of_year, view.season, view.phase) == (
        5,
        2,
        1,
        "wiosna",
        "rano",
    )
    ctx = _graph(n_nodes=0).model_copy(update={"tick": tick})
    built = ContextBuilder(budget_tokens=1200).build(ctx, agent_key="kael")
    lines = built.text.splitlines()
    assert lines[1] == "DZIEN 5 | faza=rano | godzina=0 | noc=tak"
    assert "wiosna" not in built.text
    assert "rok" not in built.text.lower()

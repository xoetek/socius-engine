"""D83 serializer depth: helper formatting, every node label, classification, belief metadata.

Behavioural tests for ``socius_engine.graph.serializer`` — the fixed line grammar, the
TRUTH/BELIEF/UNCERTAIN classification rules, the root-scoped belief metadata edges, and the
deterministic node/edge ordering. No Neo4j, no network.
"""

from __future__ import annotations

from typing import Any

import pytest

from socius_engine.graph.serializer import GraphSerializer, _clean, _fmt, _handle
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode


def _ctx(
    *nodes: GraphNode,
    edges: tuple[GraphEdge, ...] = (),
    root_key: str = "kael",
    tick: int = 7,
    truncated: bool = False,
) -> GraphContext:
    return GraphContext(
        root_key=root_key,
        tick=tick,
        depth=2,
        graph_version=3,
        nodes=nodes,
        edges=edges,
        truncated=truncated,
    )


def _fact(key: str, **props: Any) -> GraphNode:
    return GraphNode(key=key, label="Fact", props=props)


def test_clean_strips_delimiters_newlines_and_control_chars() -> None:
    assert _clean(None) == ""
    assert _clean("") == ""
    assert _clean("a|b\nc\rd\te") == "abcde"
    assert _clean("ok\x00\x1f") == "ok"
    assert _clean(42) == "42"


def test_fmt_rounds_floats_and_cleans_non_floats() -> None:
    assert _fmt(None) == ""
    assert _fmt(0.5) == "0.50"
    assert _fmt(1.234) == "1.23"
    assert _fmt(-0.2) == "-0.20"
    assert _fmt(0.0) == "0.00"
    assert _fmt(7) == "7"
    assert _fmt("a|b\nc") == "abc"


def test_handle_prefixes_only_agent_and_location() -> None:
    labels = {"kael": "Agent", "rynek": "Location", "f_1": "Fact"}
    assert _handle("kael", labels) == "a:kael"
    assert _handle("rynek", labels) == "l:rynek"
    assert _handle("f_1", labels) == "f_1"
    assert _handle("ghost", labels) == "ghost"


def test_empty_context_renders_header_only() -> None:
    text = GraphSerializer().render(_ctx())
    assert text == "SIM t=7 n=0 e=0 trunc=0 vis=1"
    assert text.splitlines() == ["SIM t=7 n=0 e=0 trunc=0 vis=1"]


def test_truncated_flag_is_rendered_in_header() -> None:
    text = GraphSerializer().render(_ctx(truncated=True))
    assert text == "SIM t=7 n=0 e=0 trunc=1 vis=1"


def test_all_node_labels_optional_props_and_unknown_label_fallback() -> None:
    nodes = (
        # Agent: cleaned name (pipe/newline/control removed), all optional numeric props.
        GraphNode(
            key="kael",
            label="Agent",
            props={
                "name": "Ka|el\nX\x00Y",
                "role": "szynkarz",
                "mood": 0.6,
                "energy": 0.8,
                "gold": 14,
                "v": 7,
            },
        ),
        # Agent with no props at all: missing name/role/optional fields vanish silently.
        GraphNode(key="bare", label="Agent", props={}),
        GraphNode(key="brama", label="Location", props={"name": "Brama"}),
        GraphNode(
            key="rynek",
            label="Location",
            props={"name": "Rynek", "kind": "market", "vis": "PUBLIC"},
        ),
        GraphNode(
            key="i_noz",
            label="Item",
            props={"name": "nóż", "kind": "tool", "vis": "PUBLIC"},
        ),
        GraphNode(key="i_rope", label="Item", props={"name": "sznur", "kind": "tool"}),
        GraphNode(
            key="t_full",
            label="Task",
            props={
                "title": "Zbierz zioła",
                "status": "in_progress",
                "pri": 2,
                "prog": 0.5,
                "due": 10,
                "by": "barris",
                "vis": "PUBLIC",
            },
        ),
        GraphNode(key="t_min", label="Task", props={"title": "Czekaj", "status": "open"}),
        GraphNode(
            key="e_full",
            label="Event",
            props={
                "kind": "dialogue",
                "tick": 4,
                "summary": "Kael|mówi\ncicho\r!",
                "actor": "kael",
                "loc": "rynek",
                "vis": "PUBLIC",
            },
        ),
        GraphNode(
            key="e_min",
            label="Event",
            props={"kind": "ambient", "tick": 0, "summary": "tło"},
        ),
        GraphNode(key="w_1", label="Widget", props={}),
    )
    text = GraphSerializer().render(
        GraphContext(
            root_key="kael",
            tick=7,
            depth=2,
            graph_version=3,
            nodes=nodes,
        )
    )
    expected = [
        "SIM t=7 n=11 e=0 trunc=0 vis=1",
        "TRUTH",
        "AGENT a:bare",
        "AGENT a:kael|KaelXY|szynkarz|mood=0.60|energy=0.80|gold=14|v=7",
        "LOC l:brama|Brama",
        "LOC l:rynek|Rynek|market|vis=PUBLIC",
        "ITEM i_noz|nóż|tool|vis=PUBLIC",
        "ITEM i_rope|sznur|tool",
        "TASK t_full|Zbierz zioła|in_progress|pri=2|prog=0.50|due=10|by=barris|vis=PUBLIC",
        "TASK t_min|Czekaj|open",
        "EVENT e_full|dialogue|4|Kaelmówicicho!|actor=kael|loc=rynek|vis=PUBLIC",
        "EVENT e_min|ambient|0|tło",
        "WIDGET w_1",
    ]
    assert text.splitlines() == expected
    # One line per node plus the header and the single section header.
    assert len(text.splitlines()) == 1 + 1 + len(nodes)


def test_fact_classification_sections_and_fact_fields() -> None:
    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "role": "szynkarz"}),
        GraphNode(key="rynek", label="Location", props={"name": "Rynek", "kind": "market"}),
        # TRUTH: objective, confidence >= 0.7, no conflict; object_key wins over object_literal.
        _fact(
            "f_both",
            subject_key="kael",
            predicate="MA_DŁUG",
            object_key="rynek",
            object_literal="LITERAL",
            amount=3,
            confidence=0.9,
        ),
        # TRUTH: missing truth/confidence default to objective/1.0; object_literal is cleaned.
        _fact("f_literal", subject_key="kael", predicate="UKRYWA", object_literal="A|B\nC"),
        # TRUTH: all optional Fact props rendered.
        _fact(
            "f_truth",
            subject_key="kael",
            predicate="MA_DŁUG",
            object_key="rynek",
            amount=20,
            truth="objective",
            confidence=0.95,
            conf=0.95,
            t=5,
            st="active",
            vis="PUBLIC",
            org="world_init",
        ),
        # BELIEF: current logic — non-objective (claim) truth with conf >= 0.7 and no conflict.
        _fact(
            "f_claim",
            subject_key="kael",
            predicate="SĄDZI",
            object_key="barris",
            truth="claim",
            confidence=0.8,
            conf=0.8,
        ),
        # BELIEF: no object_key / object_literal at all.
        _fact(
            "f_no_obj",
            subject_key="kael",
            predicate="WIERZY",
            truth="claim",
            confidence=0.9,
        ),
        # UNCERTAIN: claim truth below the confidence threshold.
        _fact(
            "f_claim_low",
            subject_key="kael",
            predicate="CLAIM_LOW",
            object_literal="x",
            truth="claim",
            confidence=0.5,
        ),
        # UNCERTAIN: objective truth with conflict=True.
        _fact(
            "f_conflict",
            subject_key="kael",
            predicate="CONF",
            object_literal="y",
            truth="objective",
            confidence=0.95,
            conflict=True,
        ),
        # UNCERTAIN: objective truth with confidence below 0.7.
        _fact(
            "f_low",
            subject_key="kael",
            predicate="LOW",
            object_key="rynek",
            truth="objective",
            confidence=0.5,
        ),
        # Non-Fact node with conflict=True is UNCERTAIN as well.
        GraphNode(
            key="i_conflict",
            label="Item",
            props={"name": "nóż", "kind": "tool", "conflict": True},
        ),
    )
    text = GraphSerializer().render(
        GraphContext(root_key="kael", tick=7, depth=2, graph_version=3, nodes=nodes)
    )
    expected = [
        "SIM t=7 n=11 e=0 trunc=0 vis=1",
        "TRUTH",
        "AGENT a:kael|Kael|szynkarz",
        "LOC l:rynek|Rynek|market",
        "FACT f_both|s=a:kael|p=MA_DŁUG|o=l:rynek|amt=3",
        "FACT f_literal|s=a:kael|p=UKRYWA|o=ABC",
        (
            "FACT f_truth|s=a:kael|p=MA_DŁUG|o=l:rynek|amt=20|conf=0.95|t=5|"
            "st=active|vis=PUBLIC|org=world_init"
        ),
        "BELIEF",
        "FACT f_claim|s=a:kael|p=SĄDZI|o=barris|conf=0.80",
        "FACT f_no_obj|s=a:kael|p=WIERZY",
        "UNCERTAIN",
        "FACT f_claim_low|s=a:kael|p=CLAIM_LOW|o=x",
        "FACT f_conflict|s=a:kael|p=CONF|o=y",
        "FACT f_low|s=a:kael|p=LOW|o=l:rynek",
        "ITEM i_conflict|nóż|tool",
    ]
    assert text.splitlines() == expected


def test_belief_metadata_comes_only_from_root_knows_about_or_perceived() -> None:
    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael"}),
        _fact(
            "f_knows",
            subject_key="kael",
            predicate="P_KNOWS",
            truth="claim",
            confidence=0.8,
        ),
        _fact(
            "f_perceived",
            subject_key="kael",
            predicate="P_PERCEIVED",
            truth="claim",
            confidence=0.8,
        ),
        _fact("f_bare", subject_key="kael", predicate="P_BARE", truth="claim", confidence=0.8),
        _fact(
            "f_meta_empty",
            subject_key="kael",
            predicate="P_META",
            truth="claim",
            confidence=0.8,
        ),
        _fact(
            "f_nonroot",
            subject_key="kael",
            predicate="P_NONROOT",
            truth="claim",
            confidence=0.8,
        ),
        _fact(
            "f_other_edge",
            subject_key="kael",
            predicate="P_OTHER",
            truth="claim",
            confidence=0.8,
        ),
    )
    edges = (
        GraphEdge(
            type="KNOWS_ABOUT",
            source="kael",
            target="f_knows",
            props={"learned_tick": 42, "confidence": 0.8},
        ),
        GraphEdge(type="PERCEIVED", source="kael", target="f_perceived", props={"tick": 7}),
        GraphEdge(type="PERCEIVED", source="kael", target="f_meta_empty", props={}),
        GraphEdge(
            type="KNOWS_ABOUT",
            source="barris",
            target="f_nonroot",
            props={"learned_tick": 5, "confidence": 0.4},
        ),
        GraphEdge(type="KNOWS", source="kael", target="f_other_edge", props={}),
    )
    text = GraphSerializer().render(
        GraphContext(
            root_key="kael",
            tick=3,
            depth=2,
            graph_version=3,
            nodes=nodes,
            edges=edges,
        )
    )
    lines = text.splitlines()
    assert lines[:9] == [
        "SIM t=3 n=7 e=5 trunc=0 vis=1",
        "TRUTH",
        "AGENT a:kael|Kael",
        "BELIEF",
        "FACT f_bare|s=a:kael|p=P_BARE",
        "FACT f_knows|s=a:kael|p=P_KNOWS|via=KNOWS_ABOUT|learn=42|conf=0.80",
        "FACT f_meta_empty|s=a:kael|p=P_META|via=PERCEIVED",
        "FACT f_nonroot|s=a:kael|p=P_NONROOT",
        "FACT f_other_edge|s=a:kael|p=P_OTHER",
    ]
    assert lines[9] == "FACT f_perceived|s=a:kael|p=P_PERCEIVED|via=PERCEIVED|learn=7"
    assert lines[10] == "EDGE"
    assert len(lines) == 1 + 2 + 7 + 1 + len(edges)


def test_edges_sort_by_type_rank_render_all_props_and_handles() -> None:
    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "role": "szynkarz"}),
        GraphNode(key="barris", label="Agent", props={"name": "Barris", "role": "najemnik"}),
        GraphNode(key="rynek", label="Location", props={"name": "Rynek", "kind": "market"}),
        _fact(
            "f_1",
            subject_key="kael",
            predicate="MA_DŁUG",
            object_key="barris",
            amount=5,
        ),
    )
    edges = (
        GraphEdge(type="ZZZ_UNKNOWN", source="kael", target="ghost", props={}),
        GraphEdge(type="OWNS", source="kael", target="f_1", props={}),
        GraphEdge(type="MA_DŁUG", source="kael", target="f_1", props={}),
        GraphEdge(
            type="KNOWS",
            source="kael",
            target="barris",
            props={
                "trust": 0.3,
                "aff": -0.2,
                "last": 41,
                "amt": 5,
                "fact": "f_1",
                "qty": 2,
                "since": 3,
                "learn": 7,
                "via": "PERCEIVED",
                "chan": "spe|ech\nX",
                "vis": "PUBLIC",
            },
        ),
        GraphEdge(type="LOCATED_IN", source="kael", target="rynek", props={}),
        GraphEdge(type="LOCATED_IN", source="barris", target="rynek", props={}),
    )
    text = GraphSerializer().render(
        GraphContext(
            root_key="kael",
            tick=1,
            depth=2,
            graph_version=3,
            nodes=nodes,
            edges=edges,
        )
    )
    expected = [
        "SIM t=1 n=4 e=6 trunc=0 vis=1",
        "TRUTH",
        "AGENT a:barris|Barris|najemnik",
        "AGENT a:kael|Kael|szynkarz",
        "LOC l:rynek|Rynek|market",
        "FACT f_1|s=a:kael|p=MA_DŁUG|o=a:barris|amt=5",
        "EDGE",
        "e1|a:barris|LOCATED_IN|l:rynek",
        "e2|a:kael|LOCATED_IN|l:rynek",
        (
            "e3|a:kael|KNOWS|a:barris|trust=0.30|aff=-0.20|last=41|amt=5|fact=f_1|"
            "qty=2|since=3|learn=7|via=PERCEIVED|chan=speechX|vis=PUBLIC"
        ),
        "e4|a:kael|MA_DŁUG|f_1",
        "e5|a:kael|OWNS|f_1",
        "e6|a:kael|ZZZ_UNKNOWN|ghost",
    ]
    lines = text.splitlines()
    assert lines == expected
    # Present props render in fixed key order; absent optional edge props are omitted.
    assert "|trust=0.30|aff=-0.20|" in lines[9]
    assert "trust=" not in lines[11]
    assert lines[11] == "e5|a:kael|OWNS|f_1"


@pytest.mark.parametrize(
    ("nodes", "expected_sections"),
    [
        (
            (_fact("f_1", subject_key="kael", predicate="P", truth="claim", confidence=0.8),),
            ["SIM t=2 n=1 e=0 trunc=0 vis=1", "BELIEF", "FACT f_1|s=kael|p=P"],
        ),
        (
            (
                _fact(
                    "f_1",
                    subject_key="kael",
                    predicate="P",
                    truth="claim",
                    confidence=0.4,
                ),
            ),
            ["SIM t=2 n=1 e=0 trunc=0 vis=1", "UNCERTAIN", "FACT f_1|s=kael|p=P"],
        ),
        (
            (GraphNode(key="kael", label="Agent", props={"name": "Kael"}),),
            ["SIM t=2 n=1 e=0 trunc=0 vis=1", "TRUTH", "AGENT a:kael|Kael"],
        ),
    ],
)
def test_hidden_and_empty_sections_are_omitted_silently(
    nodes: tuple[GraphNode, ...],
    expected_sections: list[str],
) -> None:
    text = GraphSerializer().render(
        GraphContext(root_key="kael", tick=2, depth=2, graph_version=3, nodes=nodes)
    )
    assert text.splitlines() == expected_sections
    assert "EDGE" not in text


def test_node_and_edge_ordering_is_deterministic_regardless_of_input_order() -> None:
    nodes = (
        GraphNode(key="w_1", label="Widget", props={}),
        GraphNode(key="i_1", label="Item", props={"name": "nóż"}),
        _fact(
            "f_b",
            subject_key="kael",
            predicate="B",
            truth="claim",
            confidence=0.3,
        ),
        _fact(
            "f_a",
            subject_key="kael",
            predicate="A",
            truth="claim",
            confidence=0.9,
        ),
        GraphNode(key="rynek", label="Location", props={"name": "Rynek"}),
        GraphNode(key="kael", label="Agent", props={"name": "Kael"}),
    )
    edges = (
        GraphEdge(type="ZZZ", source="kael", target="rynek", props={}),
        GraphEdge(type="KNOWS", source="kael", target="rynek", props={"trust": 0.4}),
        GraphEdge(type="LOCATED_IN", source="kael", target="rynek", props={}),
    )
    first = GraphSerializer().render(
        GraphContext(
            root_key="kael",
            tick=5,
            depth=2,
            graph_version=3,
            nodes=nodes,
            edges=edges,
        )
    )
    second = GraphSerializer().render(
        GraphContext(
            root_key="kael",
            tick=5,
            depth=2,
            graph_version=3,
            nodes=tuple(reversed(nodes)),
            edges=tuple(reversed(edges)),
        )
    )
    assert first == second
    lines = first.splitlines()
    # header + 3 section headers (TRUTH/BELIEF/UNCERTAIN each have nodes) + 6 nodes +
    # EDGE header + 3 edges.
    assert len(lines) == 1 + 3 + len(nodes) + 1 + len(edges)
    assert lines[:3] == ["SIM t=5 n=6 e=3 trunc=0 vis=1", "TRUTH", "AGENT a:kael|Kael"]
    # Fully ordered by label rank within each section and by (TYPE_RANK, source, target).
    assert lines.index("TRUTH") < lines.index("BELIEF") < lines.index("UNCERTAIN")
    assert lines[-4:] == [
        "EDGE",
        "e1|a:kael|LOCATED_IN|l:rynek",
        "e2|a:kael|KNOWS|l:rynek|trust=0.40",
        "e3|a:kael|ZZZ|l:rynek",
    ]

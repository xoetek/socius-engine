"""Line-oriented renderer: sections, classification, determinism, token estimate."""

from __future__ import annotations

import pytest

from socius_engine.graph.serializer import GraphSerializer, estimate_tokens
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode


def _demo_context() -> GraphContext:
    nodes = (
        GraphNode(
            key="kael",
            label="Agent",
            props={
                "name": "Kael",
                "role": "szynkarz",
                "mood": 0.6,
                "energy": 0.8,
                "gold": 14,
                "v": 7,
            },
        ),
        GraphNode(
            key="barris",
            label="Agent",
            props={
                "name": "Barris",
                "role": "najemnik",
                "mood": -0.2,
                "energy": 0.55,
                "gold": 3,
                "v": 5,
            },
        ),
        GraphNode(
            key="f_seed_debt",
            label="Fact",
            props={
                "subject_key": "barris",
                "predicate": "MA_DŁUG",
                "object_key": "kael",
                "amount": 20,
                "confidence": 0.95,
                "observed_tick": 0,
                "status": "active",
                "truth": "objective",
                "visibility": "PUBLIC",
                "origin": "world_init",
            },
        ),
        GraphNode(
            key="f_secret",
            label="Fact",
            props={
                "subject_key": "barris",
                "predicate": "UKRYWA",
                "object_key": "i_noz",
                "confidence": 0.8,
                "observed_tick": 42,
                "status": "active",
                "truth": "claim",
                "visibility": "SECRET",
            },
        ),
    )
    edges = (
        GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={"since": 3}),
        GraphEdge(
            type="KNOWS",
            source="kael",
            target="barris",
            props={"trust": 0.3, "aff": 0.4, "last": 41},
        ),
        GraphEdge(
            type="KNOWS_ABOUT",
            source="kael",
            target="f_secret",
            props={"learned_tick": 42, "confidence": 0.8},
        ),
    )
    return GraphContext(
        root_key="kael", tick=42, depth=2, graph_version=0, nodes=nodes, edges=edges
    )


def test_header_and_sections():
    text = GraphSerializer().render(_demo_context())
    assert text.startswith("SIM t=42 n=4 e=3 trunc=0 vis=1")
    assert "TRUTH" in text and "BELIEF" in text and "EDGE" in text


def test_objective_fact_in_truth_claim_in_belief():
    text = GraphSerializer().render(_demo_context())
    truth_block = text.split("TRUTH")[1].split("BELIEF")[0]
    belief_block = text.split("BELIEF")[1].split("EDGE")[0]
    assert "f_seed_debt" in truth_block
    assert "f_secret" in belief_block
    assert "via=KNOWS_ABOUT" in belief_block and "learn=42" in belief_block


def test_floats_rounded():
    text = GraphSerializer().render(_demo_context())
    assert "mood=0.60" in text and "trust=0.30" in text and "aff=0.40" in text


def test_pipes_and_newlines_stripped_from_values():
    ctx = _demo_context().model_copy(
        update={
            "nodes": (
                _demo_context()
                .nodes[0]
                .model_copy(update={"props": {"name": "Ka|el\n", "role": "szynkarz"}}),
            )
            + _demo_context().nodes[1:]
        }
    )
    text = GraphSerializer().render(ctx)
    assert "Ka|el" not in text
    assert "Ka" in text


def test_deterministic_render():
    assert GraphSerializer().render(_demo_context()) == GraphSerializer().render(_demo_context())


def test_estimate_tokens():
    text = GraphSerializer().render(_demo_context())
    assert estimate_tokens(text) == pytest.approx(len(text) / 3.6)

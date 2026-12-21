"""Validation chain: grammar (parse/schema) and semantic (refs/policy) gates."""

from __future__ import annotations

from uuid import uuid4

from socius_engine.domain import ErrorCode, MoveTo, SpeakTo
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.orchestrator import GrammarValidator, SemanticValidator


def _ctx(*, graph_version: int = 0) -> GraphContext:
    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael"}),
        GraphNode(key="barris", label="Agent", props={"name": "Barris"}),
        GraphNode(key="karczma", label="Location", props={"name": "Karczma"}),
        GraphNode(key="rynek", label="Location", props={"name": "Rynek"}),
    )
    edges = (
        GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
        GraphEdge(type="CONNECTS", source="karczma", target="rynek", props={"travel_ticks": 2}),
    )
    return GraphContext(
        root_key="kael",
        tick=0,
        depth=2,
        graph_version=graph_version,
        nodes=nodes,
        edges=edges,
    )


def _decision_json(action_type="MOVE_TO", **extra):
    action = {
        "type": action_type,
        "target_location_id": "l:rynek" if action_type == "MOVE_TO" else "a:barris",
        "rationale": "r",
    }
    if action_type == "SPEAK_TO":
        action = {
            "type": "SPEAK_TO",
            "target_agent_id": "a:barris",
            "dialogue": "cześć",
            "rationale": "r",
        }
    base = {
        "schema_version": "1.0",
        "decision_id": str(uuid4()),
        "session_id": "s",
        "tick_id": 0,
        "agent_id": "kael",
        "context_id": str(uuid4()),
        "action": action,
        "rationale": "r",
    }
    base.update(extra)
    return base


def test_grammar_valid_decision_passes():
    data = _decision_json()
    context_id = uuid4()
    data["context_id"] = str(context_id)
    import json

    result = GrammarValidator().validate(json.dumps(data), context_id=context_id, agent_id="kael")
    assert result.ok and result.decision is not None


def test_grammar_invalid_json():

    result = GrammarValidator().validate("{not json", context_id=uuid4(), agent_id="kael")
    assert not result.ok and result.report.code is ErrorCode.E_JSON_PARSE


def test_grammar_unknown_action():
    import json

    data = _decision_json(action_type="RUN_QUERY")
    result = GrammarValidator().validate(json.dumps(data), context_id=uuid4(), agent_id="kael")
    assert not result.ok and result.report.code is ErrorCode.E_UNKNOWN_ACTION


def test_grammar_context_mismatch():
    import json

    data = _decision_json()
    result = GrammarValidator().validate(json.dumps(data), context_id=uuid4(), agent_id="kael")
    assert not result.ok and result.report.code is ErrorCode.E_CONTEXT_STALE


def test_semantic_unknown_reference():
    decision = MoveTo(type="MOVE_TO", target_location_id="l:nowhere", rationale="r")
    from socius_engine.domain import AgentDecision

    d = AgentDecision(
        decision_id=uuid4(),
        session_id="s",
        tick_id=0,
        agent_id="kael",
        context_id=uuid4(),
        action=decision,
        rationale="r",
    )
    result = SemanticValidator().validate(d, _ctx(), agent_id="kael")
    assert not result.ok and result.report.code is ErrorCode.E_REF_UNKNOWN_NODE


def test_semantic_self_target():
    from socius_engine.domain import AgentDecision

    d = AgentDecision(
        decision_id=uuid4(),
        session_id="s",
        tick_id=0,
        agent_id="kael",
        context_id=uuid4(),
        action=SpeakTo(type="SPEAK_TO", target_agent_id="a:kael", dialogue="x", rationale="r"),
        dialogue="x",
        rationale="r",
    )
    result = SemanticValidator().validate(d, _ctx(), agent_id="kael")
    assert not result.ok and result.report.code is ErrorCode.E_SELF_TARGET


def test_semantic_cypher_leak():
    from socius_engine.domain import AgentDecision

    d = AgentDecision(
        decision_id=uuid4(),
        session_id="s",
        tick_id=0,
        agent_id="kael",
        context_id=uuid4(),
        action=MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="MATCH (n) DELETE n"),
        rationale="r",
    )
    result = SemanticValidator().validate(d, _ctx(), agent_id="kael")
    assert not result.ok and result.report.code is ErrorCode.E_CYPHER_LEAK


def test_semantic_valid_passes():
    from socius_engine.domain import AgentDecision

    d = AgentDecision(
        decision_id=uuid4(),
        session_id="s",
        tick_id=0,
        agent_id="kael",
        context_id=uuid4(),
        action=MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="r"),
        rationale="r",
    )
    result = SemanticValidator().validate(d, _ctx(), agent_id="kael")
    assert result.ok


def test_grammar_non_object_action_is_reported_not_crashed():
    """A real model can emit `"action": "WAIT"`; that must be E_UNKNOWN_ACTION, not a crash."""
    import json

    data = _decision_json()
    data["action"] = "WAIT"
    result = GrammarValidator().validate(json.dumps(data), context_id=uuid4(), agent_id="kael")
    assert not result.ok
    assert result.report.code is ErrorCode.E_UNKNOWN_ACTION

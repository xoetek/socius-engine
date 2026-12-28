"""Decision contract: action union, memory proposals, decision/context validators."""

from __future__ import annotations

from uuid import uuid4

import pytest
from pydantic import ValidationError

from socius_engine.domain import (
    AgentContext,
    AgentDecision,
    MemoryProposal,
    MemoryProposalKind,
    MoveTo,
    ObservationEvent,
    SpeakTo,
    Subgraph,
    SubgraphNode,
)


def _subgraph() -> Subgraph:
    return Subgraph(
        nodes=(SubgraphNode(node_id="a:kael", label="Agent"),),
        edges=(),
        root_agent_id="kael",
        depth=2,
        graph_version=0,
    )


def _decision(action, **kwargs) -> AgentDecision:
    return AgentDecision(
        decision_id=uuid4(),
        session_id="s",
        tick_id=1,
        agent_id="kael",
        context_id=uuid4(),
        action=action,
        rationale="r",
        **kwargs,
    )


def test_move_action_roundtrip():
    d = _decision(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idź na rynek"))
    assert d.action.type == "MOVE_TO"
    assert d.action.target_location_id == "l:rynek"


def test_unknown_action_rejected():
    with pytest.raises(ValidationError):
        _decision({"type": "RUN_QUERY", "rationale": "x"})


def test_dialogue_is_legal_on_any_action_and_speak_to_keeps_action_dialogue():
    """D95-D2.1: the top-level dialogue rides any action; SPEAK_TO still requires its own
    action.dialogue, and tone/private/introduces_as stay SPEAK_TO-only action fields."""
    moved = _decision(
        MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="x"),
        dialogue="cześć",
    )
    assert moved.dialogue == "cześć" and moved.action.type == "MOVE_TO"
    with pytest.raises(ValidationError):
        AgentDecision.model_validate(
            {
                "schema_version": "1.0",
                "decision_id": str(uuid4()),
                "session_id": "s",
                "tick_id": 0,
                "agent_id": "kael",
                "context_id": str(uuid4()),
                "action": {"type": "SPEAK_TO", "target_agent_id": "a:barris", "rationale": "x"},
                "dialogue": "cześć",
                "rationale": "x",
            }
        )
    for extra in ({"tone": "warm"}, {"introduces_as": "Kael"}):
        with pytest.raises(ValidationError):
            AgentDecision.model_validate(
                {
                    "schema_version": "1.0",
                    "decision_id": str(uuid4()),
                    "session_id": "s",
                    "tick_id": 0,
                    "agent_id": "kael",
                    "context_id": str(uuid4()),
                    "action": {
                        "type": "WAIT",
                        "duration_ticks": 1,
                        "rationale": "x",
                        **extra,
                    },
                    "dialogue": "cześć",
                    "rationale": "x",
                }
            )


def test_speak_to_roundtrip():
    d = _decision(
        SpeakTo(type="SPEAK_TO", target_agent_id="a:barris", dialogue="Oddaj dług", rationale="x"),
        dialogue="Oddaj dług",
    )
    assert d.action.type == "SPEAK_TO"
    assert d.action.dialogue == "Oddaj dług"
    assert d.dialogue == "Oddaj dług"


def test_llm_cannot_propose_truth_fact():
    prop = MemoryProposal(
        proposal_id=uuid4(),
        kind=MemoryProposalKind.TRUTH_FACT,
        predicate="OWNS",
        target_id="i_noz",
        statement="x",
        confidence=0.5,
        evidence_event_id="e_1",
    )
    with pytest.raises(ValidationError):
        _decision(
            MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="x"),
            memory_proposals=(prop,),
        )


def test_truth_fact_requires_evidence():
    with pytest.raises(ValidationError):
        MemoryProposal(
            proposal_id=uuid4(),
            kind=MemoryProposalKind.TRUTH_FACT,
            predicate="OWNS",
            target_id="i_noz",
            statement="x",
            confidence=0.5,
        )


def test_context_budget_enforced():
    with pytest.raises(ValidationError):
        AgentContext(
            context_id=uuid4(),
            session_id="s",
            tick_id=1,
            agent_id="kael",
            subgraph=_subgraph(),
            context_tokens=3000,
            token_budget=2048,
            prompt_hash="a" * 64,
        )


def test_observation_location_change_requires_location():
    from datetime import datetime

    with pytest.raises(ValidationError):
        ObservationEvent(
            event_id=uuid4(),
            session_id="s",
            tick_id=1,
            occurred_at=datetime.now(),
            kind="LOCATION_CHANGE",
            source="adapter",
        )

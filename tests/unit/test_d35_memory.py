"""D35 orchestrator contract tests (no Neo4j required).

Covers the belief write surface (``memory_proposals`` → ``knows_about``), the graph-key
``evidence_event_id`` contract (B1), explicit refusals (A1/C1), and the ``json_object`` hint.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from socius_engine.domain import (
    AgentDecision,
    ErrorCode,
    MemoryProposal,
    MemoryProposalKind,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WaitAction,
)
from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.graph.writer import Writer
from socius_engine.inference import InferenceCapabilities, MockInference
from socius_engine.orchestrator import (
    GrammarValidator,
    SemanticValidator,
    TurnRunner,
    to_validated_actions,
)
from socius_engine.orchestrator.turn import SYSTEM_PROMPT

_CONTEXT_ID = "00000000-0000-4000-8000-0000000000c1"


def _ctx(*, graph_version: int = 0) -> GraphContext:
    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael"}),
        GraphNode(key="f_known", label="Fact", props={"statement": "znany fakt"}),
        GraphNode(key="f_seed_debt", label="Fact", props={"statement": "dług"}),
        GraphNode(key="f_target", label="Fact", props={"statement": "cel"}),
        GraphNode(key="e_seed_02", label="Event", props={"summary": "obserwacja"}),
    )
    return GraphContext(root_key="kael", tick=3, depth=2, graph_version=graph_version, nodes=nodes)


def _wait(rationale: str = "czekam") -> WaitAction:
    return WaitAction(type="WAIT", duration_ticks=1, rationale=rationale)


def _proposal(**overrides: Any) -> MemoryProposal:
    data: dict[str, Any] = {
        "proposal_id": uuid4(),
        "kind": MemoryProposalKind.BELIEF,
        "predicate": "KNOWS_ABOUT",
        "target_id": "f_target",
        "statement": "Barris szanuje Kaela",
        "confidence": 0.8,
        "evidence_event_id": "f_seed_debt",
    }
    data.update(overrides)
    return MemoryProposal(**data)


def _decision(
    proposals: tuple[MemoryProposal, ...] = (),
    *,
    action: WaitAction | None = None,
) -> AgentDecision:
    return AgentDecision(
        decision_id=uuid4(),
        session_id="s",
        tick_id=0,
        agent_id="kael",
        context_id=uuid4(),
        action=action or _wait(),
        memory_proposals=proposals,
        rationale="czekam",
    )


def _raw_proposal(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "proposal_id": str(uuid4()),
        "kind": "BELIEF",
        "predicate": "KNOWS_ABOUT",
        "target_id": "f_known",
        "statement": "notatka",
        "confidence": 0.8,
        "evidence_event_id": "f_known",
    }
    data.update(overrides)
    return data


def _raw_decision(
    proposals: list[dict[str, Any]] | None = None,
    *,
    context_id: str = _CONTEXT_ID,
) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "decision_id": str(uuid4()),
        "session_id": "s",
        "tick_id": 0,
        "agent_id": "kael",
        "context_id": context_id,
        "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"},
        "rationale": "czekam",
        "memory_proposals": proposals if proposals is not None else [_raw_proposal()],
    }


class _JsonObjectOnly(MockInference):
    async def probe(self) -> InferenceCapabilities:
        return InferenceCapabilities(
            provider="openai_compatible", supports_json_object=True, supports_json_schema=False
        )


# -- B1: schema accepts graph-key evidence_event_id ---------------------------


def test_schema_accepts_graph_key_and_has_no_uuid_format() -> None:
    schema = AgentDecision.model_json_schema(mode="validation")
    field_schema = schema["$defs"]["MemoryProposal"]["properties"]["evidence_event_id"]
    assert "uuid" not in json.dumps(field_schema).lower()

    proposal = _proposal(evidence_event_id="f_seed_debt")
    assert proposal.evidence_event_id == "f_seed_debt"

    # A syntactically non-UUID key is schema-valid; the snapshot check refuses it.
    unknown = _proposal(evidence_event_id="not-a-uuid", target_id="f_known")
    result = SemanticValidator().validate(_decision((unknown,)), _ctx(), agent_id="kael")
    assert not result.ok
    assert result.report is not None
    assert result.report.code is ErrorCode.E_REF_UNKNOWN_NODE
    assert result.report.json_pointer == "/memory_proposals/0/evidence_event_id"


def test_schema_rejects_empty_evidence_event_id() -> None:
    with pytest.raises(ValidationError):
        _proposal(evidence_event_id="")


# -- D41 rejection payload shape ----------------------------------------------


def test_known_graph_key_passes_grammar_and_semantic() -> None:
    text = json.dumps(_raw_decision())
    grammar = GrammarValidator().validate(text, context_id=UUID(_CONTEXT_ID), agent_id="kael")
    assert grammar.ok and grammar.decision is not None
    semantic = SemanticValidator().validate(grammar.decision, _ctx(), agent_id="kael")
    assert semantic.ok


def test_unknown_evidence_graph_key_is_refused_typed() -> None:
    text = json.dumps(_raw_decision([_raw_proposal(evidence_event_id="not-a-uuid")]))
    grammar = GrammarValidator().validate(text, context_id=UUID(_CONTEXT_ID), agent_id="kael")
    assert grammar.ok and grammar.decision is not None
    semantic = SemanticValidator().validate(grammar.decision, _ctx(), agent_id="kael")
    assert not semantic.ok
    assert semantic.report is not None
    assert semantic.report.code is ErrorCode.E_REF_UNKNOWN_NODE
    assert semantic.report.json_pointer == "/memory_proposals/0/evidence_event_id"

    with pytest.raises(TurnRejected) as exc:
        to_validated_actions(grammar.decision, ctx=_ctx())
    assert exc.value.code is ErrorCode.E_REF_UNKNOWN_NODE


def test_grammar_truth_fact_proposal_is_typed_forbidden() -> None:
    raw = _raw_decision(
        [
            _raw_proposal(
                kind="TRUTH_FACT",
                target_id="f_known",
                evidence_event_id="e_seed_02",
            )
        ]
    )
    result = GrammarValidator().validate(
        json.dumps(raw), context_id=UUID(_CONTEXT_ID), agent_id="kael"
    )
    assert not result.ok
    assert result.report is not None
    assert result.report.code is ErrorCode.E_TRUTH_FACT_FORBIDDEN


# -- Gatekeeper mapping --------------------------------------------------------


def test_belief_and_observation_map_to_knows_about() -> None:
    belief = _proposal(confidence=0.8, target_id="f_target", evidence_event_id="f_seed_debt")
    actions = to_validated_actions(_decision((belief,)), ctx=_ctx())
    assert [a.kind for a in actions] == ["idle", "knows_about"]
    knows = actions[1]
    assert knows.params == {
        "target_key": "f_target",
        "source": "llm",
        "confidence": 0.8,
        "stance": "believe",
    }

    observation = _proposal(
        kind=MemoryProposalKind.OBSERVATION,
        confidence=0.4,
        target_id="f_target",
        evidence_event_id="e_seed_02",
    )
    obs_actions = to_validated_actions(_decision((observation,)), ctx=_ctx())
    assert [a.kind for a in obs_actions] == ["idle", "knows_about"]
    assert obs_actions[1].params["stance"] == "observation"


def test_multiple_proposals_preserve_order() -> None:
    first = _proposal(target_id="f_target", evidence_event_id="f_seed_debt", confidence=0.1)
    second = _proposal(target_id="f_known", evidence_event_id="e_seed_02", confidence=0.9)
    actions = to_validated_actions(_decision((first, second)), ctx=_ctx())
    assert [a.kind for a in actions] == ["idle", "knows_about", "knows_about"]
    assert [a.params["target_key"] for a in actions[1:]] == ["f_target", "f_known"]


# -- Refusals (typed, never dropped) ------------------------------------------


@pytest.mark.parametrize(
    ("overrides", "code", "field"),
    [
        ({"predicate": "FEELS_ABOUT"}, ErrorCode.E_PREDICATE_NOT_ALLOWED, "predicate"),
        ({"target_id": "f_missing"}, ErrorCode.E_REF_UNKNOWN_NODE, "target_id"),
        ({"evidence_event_id": None}, ErrorCode.E_REF_UNKNOWN_NODE, "evidence_event_id"),
        ({"evidence_event_id": "kael"}, ErrorCode.E_REF_UNKNOWN_NODE, "evidence_event_id"),
    ],
)
def test_invalid_proposal_is_refused_by_validator_and_gatekeeper(
    overrides: dict[str, Any], code: ErrorCode, field: str
) -> None:
    proposal = _proposal(
        **{"target_id": "f_target", "evidence_event_id": "f_seed_debt", **overrides}
    )
    decision = _decision((proposal,))

    semantic = SemanticValidator().validate(decision, _ctx(), agent_id="kael")
    assert not semantic.ok
    assert semantic.report is not None
    assert semantic.report.code is code
    assert semantic.report.json_pointer == f"/memory_proposals/0/{field}"

    with pytest.raises(TurnRejected) as exc:
        to_validated_actions(decision, ctx=_ctx())
    assert exc.value.code is code


def test_truth_fact_proposal_is_refused_even_when_schema_bypassed() -> None:
    proposal = _proposal(
        kind=MemoryProposalKind.TRUTH_FACT,
        target_id="f_target",
        evidence_event_id="e_seed_02",
    )
    decision = AgentDecision.model_construct(
        schema_version="1.0",
        decision_id=uuid4(),
        session_id="s",
        tick_id=0,
        agent_id="kael",
        context_id=uuid4(),
        action=_wait(),
        dialogue=None,
        task_ref=None,
        memory_proposals=(proposal,),
        rationale="czekam",
        confidence=0.6,
    )

    semantic = SemanticValidator().validate(decision, _ctx(), agent_id="kael")
    assert not semantic.ok
    assert semantic.report is not None
    assert semantic.report.code is ErrorCode.E_TRUTH_FACT_FORBIDDEN
    assert semantic.report.json_pointer == "/memory_proposals/0/kind"

    with pytest.raises(TurnRejected) as exc:
        to_validated_actions(decision, ctx=_ctx())
    assert exc.value.code is ErrorCode.E_TRUTH_FACT_FORBIDDEN


def test_unmapped_action_falls_back_to_typed_unsupported_kind() -> None:
    decision = AgentDecision.model_construct(
        schema_version="1.0",
        decision_id=uuid4(),
        session_id="s",
        tick_id=0,
        agent_id="kael",
        context_id=uuid4(),
        action=SimpleNamespace(type="FLY"),
        dialogue=None,
        task_ref=None,
        memory_proposals=(),
        rationale="czekam",
        confidence=0.6,
    )
    with pytest.raises(TurnRejected) as exc:
        to_validated_actions(decision, ctx=_ctx())
    assert exc.value.code is ErrorCode.E_UNSUPPORTED_KIND


# -- assert_fact never reaches writer._params ---------------------------------


async def test_assert_fact_is_refused_before_params(monkeypatch: pytest.MonkeyPatch) -> None:
    def _forbidden_params(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("writer._params must not be reached for assert_fact")

    monkeypatch.setattr(Writer, "_params", staticmethod(_forbidden_params))
    writer = Writer.__new__(Writer)
    turn = ValidatedTurn(
        turn_id="d35:assert-fact",
        session_id="s",
        tick=1,
        agent_key="kael",
        graph_version=0,
    )
    action = ValidatedAction(kind="assert_fact", params={})
    with pytest.raises(TurnRejected) as exc:
        await Writer._apply(writer, None, turn, action, 0)
    assert exc.value.code is ErrorCode.E_UNSUPPORTED_KIND


# -- json_object-only contract hint -------------------------------------------


async def test_json_object_hint_mentions_memory_proposals_and_graph_key() -> None:
    runner = TurnRunner(
        retriever=object(),  # type: ignore[arg-type]
        inference=_JsonObjectOnly(),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id="s",
    )
    hint = await runner._structured_hint()
    assert "memory_proposals" in hint
    assert "max 4" in hint
    assert "evidence_event_id" in hint
    assert "f_.../e_..." in hint
    assert "UUID" in hint

    assembled = SYSTEM_PROMPT + hint
    assert assembled.count('"rationale":') == 1

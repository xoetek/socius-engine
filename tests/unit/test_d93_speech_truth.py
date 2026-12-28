"""D93 unit tests: speech truth — addressee, E_TARGET_LEFT, identity via introduction.

Deterministic, no Neo4j/network: context-builder rendering of addressees and PYTANIA from graph
rows, observer-scoped name claims/placeholder + leak sweep across every render site, the
``SpeakTo.introduces_as`` contract, the ``introduce``/T25/C15 wiring, engine-summary rework, and
the pinned identity paragraph of the S1 prompt/manifest surface.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from pydantic import ValidationError

from socius_engine.domain import (
    INVARIANTS,
    AgentDecision,
    CompleteTask,
    ErrorCode,
    Improvise,
    InteractWith,
    MoveTo,
    SpeakTo,
    TurnRejected,
    ValidationStage,
    WaitAction,
)
from socius_engine.domain.day_clock import plan_daily_task
from socius_engine.domain.predicates import DIRECTIONAL_TYPES, HOP1_TYPES
from socius_engine.domain.prompts_pl import (
    EVENT_SUMMARY_TEMPLATES,
    STRUCTURED_HINT_TEXT,
    SYSTEM_PROMPT,
)
from socius_engine.graph.queries import CHECK_QUERIES, read_query, write_query
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode, LockToken
from socius_engine.graph.writer import TEMPLATE_BY_KIND, Writer
from socius_engine.inference import MockInference
from socius_engine.orchestrator.context_builder import ContextBuilder
from socius_engine.orchestrator.gatekeeper import to_validated_actions
from socius_engine.orchestrator.tick_prompts import arrival_summary
from socius_engine.orchestrator.turn import TurnRunner, action_field_names
from socius_engine.orchestrator.validators import SemanticValidator

CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")
DECISION_ID = UUID("00000000-0000-4000-8000-000000000001")


def _decision(
    action: Any, *, agent: str = "kael", tick: int = 5, task_ref: Any = None
) -> AgentDecision:
    return AgentDecision(
        decision_id=DECISION_ID,
        session_id="d93",
        tick_id=tick,
        agent_id=agent,
        context_id=CONTEXT_ID,
        action=action,
        task_ref=task_ref,
        rationale="test",
    )


def _agent(key: str, name: str | None, **extra: Any) -> GraphNode:
    props: dict[str, Any] = {"visibility": "PUBLIC", **extra}
    if name is not None:
        props["name"] = name
    return GraphNode(key=key, label="Agent", props=props)


def _loc(key: str = "karczma") -> GraphNode:
    return GraphNode(key=key, label="Location", props={"name": key.title(), "visibility": "PUBLIC"})


def _edge(kind: str, source: str, target: str, **props: Any) -> GraphEdge:
    return GraphEdge(type=kind, source=source, target=target, props=props)


def _ctx(
    *,
    nodes: tuple[GraphNode, ...] | None = None,
    edges: tuple[GraphEdge, ...] | None = None,
    agent_key: str = "kael",
    tick: int = 10,
) -> GraphContext:
    default_nodes = (
        _agent("kael", "Kael"),
        _agent("barris", "Barris"),
        _agent("marta", "Marta"),
        _loc("karczma"),
        _loc("rynek"),
        GraphNode(key="i_noz", label="Item", props={"name": "nóż", "visibility": "PUBLIC"}),
    )
    default_edges = (
        _edge("LOCATED_IN", "kael", "karczma"),
        _edge("LOCATED_IN", "barris", "karczma"),
        _edge("LOCATED_IN", "marta", "rynek"),
        _edge("CONNECTS", "karczma", "rynek", travel_ticks=2),
        _edge("OWNS", "kael", "i_noz"),
    )
    return GraphContext(
        root_key=agent_key,
        tick=tick,
        depth=2,
        graph_version=1,
        nodes=default_nodes if nodes is None else nodes,
        edges=default_edges if edges is None else edges,
        lock_tokens={"Agent:kael": LockToken(version=1, updated_tick=0)},
    )


# -- D93-D4.1: introduces_as schema + leak validation -------------------------


def test_speak_to_introduces_as_optional_validation_and_cypher_leak() -> None:
    assert SpeakTo.model_fields["introduces_as"].default is None
    plain = SpeakTo(type="SPEAK_TO", target_agent_id="a:barris", dialogue="Cześć", rationale="r")
    assert plain.introduces_as is None
    claimed = SpeakTo(
        type="SPEAK_TO",
        target_agent_id="a:barris",
        dialogue="Cześć",
        introduces_as="  Maja  ",
        rationale="r",
    )
    assert claimed.introduces_as == "Maja"
    for bad in ("", "   ", "x" * 41):
        with pytest.raises(ValidationError):
            SpeakTo(
                type="SPEAK_TO",
                target_agent_id="a:barris",
                dialogue="Cześć",
                introduces_as=bad,
                rationale="r",
            )
    with pytest.raises(ValidationError):
        SpeakTo(
            type="SPEAK_TO",
            target_agent_id="a:barris",
            dialogue="Cześć",
            introduces_as=7,  # type: ignore[arg-type]
            rationale="r",
        )
    assert "introduces_as" in action_field_names("SPEAK_TO")

    leak = SpeakTo(
        type="SPEAK_TO",
        target_agent_id="a:barris",
        dialogue="Cześć",
        introduces_as="MATCH (n) RETURN n",
        rationale="r",
    )
    result = SemanticValidator().validate(_decision(leak), _ctx(), agent_id="kael")
    assert result.ok is False and result.report is not None
    assert result.report.code is ErrorCode.E_CYPHER_LEAK
    assert result.report.json_pointer == "/action/introduces_as"


# -- D93-D2: addressee on the prompt path + PYTANIA from graph rows -----------


def test_graph_only_recent_event_row_renders_directed_addressee_and_no_addressee_marker() -> None:
    rows = [
        {
            "key": "e_directed",
            "kind": "dialogue",
            "tick": 6,
            "actor_key": "barris",
            "summary": "Czy oddasz dług?",
            "targets": ["kael"],
            "visibility": "PUBLIC",
        },
        {
            "key": "e_world",
            "kind": "action",
            "tick": 5,
            "actor_key": "kael",
            "summary": "czeka",
            "targets": [],
            "visibility": "PUBLIC",
        },
    ]
    built = ContextBuilder(budget_tokens=3200).build(_ctx(), agent_key="kael", events=rows)
    lines = built.text.splitlines()
    assert 'ZDARZ t=6 a:barris (nieznajomy) -> a:kael (Kael): "Czy oddasz dług?"' in lines
    assert 'ZDARZ t=5 a:kael (Kael) (do wszystkich): "czeka"' in lines


def test_pytania_from_graph_rows_witness_scope_and_private_hidden() -> None:
    rows = [
        {
            "key": "e_q_me",
            "kind": "dialogue",
            "tick": 9,
            "actor_key": "barris",
            "summary": "Kiedy oddasz dług?",
            "targets": ["kael"],
            "visibility": "PUBLIC",
        },
        {
            "key": "e_q_other",
            "kind": "dialogue",
            "tick": 8,
            "actor_key": "barris",
            "summary": "Gdzie idziesz?",
            "targets": ["marta"],
            "visibility": "PUBLIC",
        },
        {
            "key": "e_private",
            "kind": "dialogue",
            "tick": 7,
            "actor_key": "marta",
            "summary": "Czy to sekret?",
            "targets": ["kael"],
            "visibility": "PRIVATE",
            "private": True,
        },
    ]
    built = ContextBuilder(budget_tokens=3200).build(_ctx(), agent_key="kael", events=rows)
    assert built.sections["PYTANIA"] == (
        'PYTANIE od a:barris (nieznajomy) (czeka na odpowiedź): "Kiedy oddasz dług?"',
    )
    assert all("Gdzie idziesz?" not in line for line in built.sections["PYTANIA"])
    assert all("Czy to sekret?" not in line for line in built.sections["PYTANIA"])
    # Witness-scoped private metadata keeps the owner's direct line in the new directed form.
    assert 'ZDARZ t=7 a:marta (nieznajomy) -> a:kael (Kael): "Czy to sekret?"' in built.text

    # The witness sees only the question addressed to it, never the other agent's questions.
    marta_ctx = _ctx(agent_key="marta")
    marta = ContextBuilder(budget_tokens=3200).build(marta_ctx, agent_key="marta", events=rows)
    assert marta.sections["PYTANIA"] == (
        'PYTANIE od a:barris (nieznajomy) (czeka na odpowiedź): "Gdzie idziesz?"',
    )


# -- D93-D4.3/D4.4: observer names, leak sweep, no first-contact reveal -------


def _rich_ctx(agent_key: str = "kael") -> GraphContext:
    nodes = (
        _agent("kael", "Kael", gold=5),
        _agent("barris", "Barris"),
        _agent("marta", "Marta"),
        _loc("karczma"),
        GraphNode(key="i_noz", label="Item", props={"name": "nóż", "visibility": "PUBLIC"}),
        GraphNode(
            key="f_1",
            label="Fact",
            props={
                "subject_key": "barris",
                "predicate": "LUBI",
                "object_key": "marta",
                "confidence": 0.9,
                "visibility": "PUBLIC",
            },
        ),
        GraphNode(
            key="t_1",
            label="Task",
            props={
                "title": "Ściągnąć dług od Barrisa",
                "status": "open",
                "condition_kind": "at",
                "condition_agent": "barris",
                "condition_location": "karczma",
                "visibility": "PUBLIC",
            },
        ),
    )
    edges = [
        _edge("LOCATED_IN", "kael", "karczma"),
        _edge("LOCATED_IN", "barris", "karczma"),
        _edge("LOCATED_IN", "marta", "karczma"),
        _edge("KNOWS", "kael", "barris", trust=0.2, affinity=0.5),
        _edge("KNOWS", "barris", "kael", trust=0.1, affinity=0.4),
    ]
    if agent_key == "kael":
        # Observer's own claim for barris (a lie) + an unrelated claim that must not leak.
        edges.append(_edge("CALLS", "kael", "barris", name="Maja", learned_tick=1))
        edges.append(_edge("CALLS", "barris", "marta", name="Fałsz", learned_tick=1))
    return GraphContext(
        root_key=agent_key,
        tick=10,
        depth=2,
        graph_version=1,
        nodes=nodes,
        edges=tuple(edges),
        lock_tokens={"Agent:kael": LockToken(version=1, updated_tick=0)},
    )


def test_observer_claim_placeholder_lie_and_leak_sweep_across_render_sites() -> None:
    events = [
        {
            "key": "e_1",
            "kind": "dialogue",
            "tick": 9,
            "actor_key": "barris",
            "target_key": "marta",
            "targets": ["marta"],
            "summary": "Barris szepcze do Marty.",
            "visibility": "PUBLIC",
        },
        {
            "key": "e_q",
            "kind": "dialogue",
            "tick": 8,
            "actor_key": "barris",
            "targets": ["kael"],
            "summary": "Kiedy oddasz dług?",
            "visibility": "PUBLIC",
        },
    ]
    tasks = [
        {
            "key": "t_1",
            "title": "Ściągnąć dług od Barrisa",
            "status": "open",
            "condition_kind": "at",
            "condition_agent": "barris",
            "condition_location": "karczma",
        }
    ]
    built = ContextBuilder(budget_tokens=3200).build(
        _rich_ctx("kael"), agent_key="kael", tasks=tasks, events=events
    )
    text = built.text
    # Own line keeps the true name; every other stranger/claim is observer-scoped.
    assert "AGENT a:kael (Kael)" in text
    assert "a:barris (Maja)" in text
    assert "a:marta (nieznajomy)" in text
    # Leak sweep: neither other agent's true name appears anywhere in the observer context.
    assert "Barris" not in text
    assert "Marta" not in text
    assert "Fałsz" not in text
    # Every render site audited by D93-D4.3 uses claim/placeholder with the key intact.
    assert "LOKALIZACJA l:karczma|wspolobecni=a:barris (Maja),a:marta (nieznajomy)" in text
    assert "AGENT a:barris (Maja)|SPEAK_TO,PAY_GOLD" in built.sections["DOSTĘPNE"]
    assert "AGENT a:marta (nieznajomy)|SPEAK_TO,PAY_GOLD" in built.sections["DOSTĘPNE"]
    assert any(line.startswith("AGENT a:barris (Maja)|d=1") for line in built.sections["RELACJE"])
    assert (
        'ZDARZ t=9 a:barris (Maja) -> a:marta (nieznajomy): "Maja szepcze do nieznajomy."'
        in built.sections["ZDARZENIA"]
    )
    assert built.sections["PYTANIA"] == (
        'PYTANIE od a:barris (Maja) (czeka na odpowiedź): "Kiedy oddasz dług?"',
    )
    assert "KRAW a:kael (Kael)|KNOWS|a:barris (Maja)|trust=0.2|aff=0.5" in text
    assert not any("KRAW" in line and "CALLS" in line for line in text.splitlines())
    assert "|s=a:barris (Maja)|" in text and "|o=a:marta (nieznajomy)|" in text
    assert "ZADANIE t_1|Ściągnąć dług od Maja|open" in text
    assert "at(a:barris (Maja), karczma)" in text

    # After barris introduces himself to kael, kael sees the claimed name; observers with no
    # claim still see the placeholder, and own AGENT line is unchanged for each observer.
    other = ContextBuilder(budget_tokens=3200).build(
        _rich_ctx("barris"),
        agent_key="barris",
        tasks=tasks,
        events=[
            {
                "key": "e_2",
                "kind": "dialogue",
                "tick": 9,
                "actor_key": "kael",
                "targets": ["barris"],
                "summary": "Kael mówi.",
                "visibility": "PUBLIC",
            }
        ],
    )
    assert "AGENT a:barris (Barris)" in other.text
    assert "a:kael (nieznajomy)" in other.text
    assert "a:marta (nieznajomy)" in other.text
    assert "Kael" not in other.text
    assert "Maja" not in other.text
    assert "Fałsz" not in other.text


def test_agent_directory_renders_absent_references_and_redacts_stranger_names() -> None:
    """D93 follow-up: absent Agent references never render a bare key and strangers' true
    names from the world-wide directory cannot leak through model-authored free text."""
    ctx = GraphContext(
        root_key="kael",
        tick=10,
        depth=2,
        graph_version=1,
        nodes=(
            _agent("kael", "Kael"),
            _agent("barris", "Barris"),
            _loc("karczma"),
        ),
        edges=(
            _edge("LOCATED_IN", "kael", "karczma"),
            _edge("LOCATED_IN", "barris", "karczma"),
            _edge("CALLS", "kael", "barris", name="Maja", learned_tick=1),
        ),
        lock_tokens={"Agent:kael": LockToken(version=1, updated_tick=0)},
    )
    events = [
        {
            "key": "e_stranger",
            "kind": "dialogue",
            "tick": 12,
            "actor_key": "agent_0013",
            "target_key": "kael",
            "summary": "Zdzisław pyta Barrisa o Halinę.",
            "visibility": "PUBLIC",
        },
        {
            "key": "e_unknown",
            "kind": "action",
            "tick": 11,
            "actor_key": "agent_9999",
            "summary": "ktoś czeka",
            "visibility": "PUBLIC",
        },
    ]
    directory = {
        "kael": "Kael",
        "barris": "Barris",
        "agent_0013": "Zdzisław",
        "agent_0007": "Halina Kowalska",
    }
    built = ContextBuilder(budget_tokens=3200).build(
        ctx, agent_key="kael", events=events, agent_directory=directory
    )
    text = built.text
    # Absent Agent references carry the placeholder with the key intact, never a bare key.
    assert "ZDARZ t=12 a:agent_0013 (nieznajomy) -> a:kael (Kael):" in text
    assert "a:agent_0013" in text and "a:agent_0013 (nieznajomy)" in text
    for line in text.splitlines():
        if "a:agent_0013" in line or "a:agent_9999" in line:
            assert "(nieznajomy)" in line, line
    assert "ZDARZ t=11 a:agent_9999 (nieznajomy) (do wszystkich):" in text
    # Strangers' true names (full, first-name token, feminine inflection) are redacted to the
    # neutral placeholder; the claimed agent's claim survives and the observer keeps own name.
    assert "AGENT a:kael (Kael)" in text
    assert "a:barris (Maja)" in text
    assert "nieznajomy pyta Maja o nieznajomy." in text
    for leaked in ("Zdzisław", "Barris", "Halina", "Halinę"):
        assert leaked not in text


def test_first_contact_reveal_is_absent_and_claims_are_outward_only() -> None:
    assert "CALLS" in HOP1_TYPES and "CALLS" in DIRECTIONAL_TYPES
    # A speech event addressed to an agent with no introduces_as writes no claim; without a
    # claim the listener still sees the neutral placeholder (no first-contact reveal).
    ctx = _ctx(
        nodes=(
            _agent("kael", "Kael"),
            _agent("barris", "Barris"),
            _agent("marta", "Marta"),
            _loc("karczma"),
        ),
        edges=(
            _edge("LOCATED_IN", "kael", "karczma"),
            _edge("LOCATED_IN", "barris", "karczma"),
            # Another agent's claim about barris must not enter kael's name map.
            _edge("CALLS", "marta", "barris", name="Obcy", learned_tick=0),
        ),
    )
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael")
    assert "a:barris (nieznajomy)" in built.text
    assert "Obcy" not in built.text


# -- D93-D3: E_TARGET_LEFT semantic refusal + present pass --------------------


def test_e_target_left_semantic_refusal_pointer_hint_and_present_target_pass() -> None:
    speak = SpeakTo(
        type="SPEAK_TO", target_agent_id="a:barris", dialogue="Cześć", rationale="witam"
    )
    present = SemanticValidator().validate(_decision(speak), _ctx(tick=3), agent_id="kael")
    assert present.ok is True

    departed_ctx = _ctx(
        tick=3,
        edges=(
            _edge("LOCATED_IN", "kael", "karczma", valid_from_tick=0, valid_to_tick=None),
            _edge("LOCATED_IN", "barris", "karczma", valid_from_tick=0, valid_to_tick=3),
            _edge("LOCATED_IN", "marta", "rynek", valid_from_tick=0, valid_to_tick=None),
        ),
    )
    result = SemanticValidator().validate(_decision(speak), departed_ctx, agent_id="kael")
    assert result.ok is False and result.report is not None
    assert result.report.code is ErrorCode.E_TARGET_LEFT
    assert result.report.stage is ValidationStage.SEMANTIC
    assert result.report.json_pointer == "/action/target_agent_id"
    assert result.report.retryable is True
    from socius_engine.domain.errors import REPAIR_HINTS, TARGET_LEFT_REPAIR_HINT

    assert (
        result.report.repair_hint
        == TARGET_LEFT_REPAIR_HINT
        == REPAIR_HINTS[ErrorCode.E_TARGET_LEFT]
    )
    assert result.report.repair_hint

    # Target arrived elsewhere in the same tick is still refused.
    moved_ctx = _ctx(
        tick=3,
        edges=(
            _edge("LOCATED_IN", "kael", "karczma"),
            _edge("LOCATED_IN", "barris", "rynek"),
            _edge("LOCATED_IN", "marta", "rynek"),
        ),
    )
    moved = SemanticValidator().validate(_decision(speak), moved_ctx, agent_id="kael")
    assert moved.ok is False and moved.report is not None
    assert moved.report.code is ErrorCode.E_TARGET_LEFT


async def test_player_dialogue_to_departed_target_is_typed_e_target_left() -> None:
    class _Repo:
        async def routes(self) -> list[Any]:
            return []

    class _Retriever:
        def __init__(self) -> None:
            self.repository = _Repo()

        async def retrieve(self, *_args: Any, **_kwargs: Any) -> GraphContext:
            return _ctx(
                tick=5,
                edges=(
                    _edge("LOCATED_IN", "kael", "karczma"),
                    _edge("LOCATED_IN", "barris", "rynek"),
                    _edge("LOCATED_IN", "marta", "rynek"),
                ),
            )

    runner = TurnRunner(
        retriever=_Retriever(),  # type: ignore[arg-type]
        inference=MockInference([]),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id="d93-player",
    )
    validation = await runner.validate_player_dialogue(
        agent_id="kael",
        tick_id=5,
        player_id="alice",
        target_agent_id="a:barris",
        message="Hej, Barris.",
        decision_id=DECISION_ID,
        context_id=CONTEXT_ID,
        private=False,
    )
    assert validation.decision is None
    assert validation.code == ErrorCode.E_TARGET_LEFT.value


# -- D93-D4.2: introduce mapping + T25/C15 template contracts -----------------


def test_introduce_action_mapping_writer_params_and_template_contract() -> None:
    claim = _decision(
        SpeakTo(
            type="SPEAK_TO",
            target_agent_id="a:barris",
            dialogue="Cześć, jestem Kael.",
            introduces_as="Kael",
            rationale="przedstawiam się",
        ),
        tick=1,
    )
    actions = to_validated_actions(claim, ctx=_ctx(tick=1))
    assert [action.kind for action in actions] == ["speak", "introduce", "relation_note"]
    assert actions[1].params == {"introduces_as": "Kael"}

    no_claim = _decision(
        SpeakTo(type="SPEAK_TO", target_agent_id="a:barris", dialogue="Cześć", rationale="r"),
        tick=1,
    )
    assert [a.kind for a in to_validated_actions(no_claim, ctx=_ctx(tick=1))] == [
        "speak",
        "relation_note",
    ]

    from socius_engine.domain import ValidatedAction, ValidatedTurn

    turn = ValidatedTurn(
        turn_id="d93:1:kael",
        session_id="d93",
        tick=1,
        agent_key="kael",
        graph_version=0,
    )
    writer = Writer.__new__(Writer)
    params = writer._params(
        turn,
        ValidatedAction(kind="introduce", params={"introduces_as": "  Kael  "}),
        0,
    )
    assert params["introduces_as"] == "Kael"
    assert params["evidence_event_id"] == "e_d93:1:kael:speak:0"
    assert params["agent_key"] == "kael"
    with pytest.raises(Exception) as missing:
        writer._params(turn, ValidatedAction(kind="introduce", params={}), 0)
    assert getattr(missing.value, "code", None) is ErrorCode.E_SCHEMA_MISSING_FIELD
    with pytest.raises(Exception) as blank:
        writer._params(turn, ValidatedAction(kind="introduce", params={"introduces_as": "   "}), 0)
    assert getattr(blank.value, "code", None) is ErrorCode.E_SCHEMA_TYPE

    assert TEMPLATE_BY_KIND["introduce"] == "T25_introduce"
    t25 = write_query("T25_introduce")
    assert "PARTICIPATED_IN" in t25 and "['listener', 'witness']" in t25
    assert "MERGE (o)-[r:CALLS]->(a)" in t25
    assert "ON MATCH SET" in t25 and "r.version = coalesce(r.version, 0) + 1" in t25
    for field in ("r.name", "r.learned_tick", "r.source_key", "r.evidence_event_id"):
        assert field in t25
    t26 = read_query("T26_speak_target_present")
    assert "LOCATED_IN" in t26 and "-[tl:LOCATED_IN]->(loc)" in t26
    assert "valid_to_tick" in t26
    assert "C15_calls_integrity" in CHECK_QUERIES
    inv16 = next(inv for inv in INVARIANTS if inv.code == "INV-16")
    assert inv16.check == "C15"


def test_introduce_params_rejects_non_string_name_and_evidence_event_id() -> None:
    from socius_engine.domain import ValidatedAction, ValidatedTurn

    turn = ValidatedTurn(
        turn_id="d93:2:kael",
        session_id="d93",
        tick=2,
        agent_key="kael",
        graph_version=0,
    )
    writer = Writer.__new__(Writer)

    with pytest.raises(TurnRejected) as bad_name:
        writer._params(turn, ValidatedAction(kind="introduce", params={"introduces_as": 123}), 0)
    assert bad_name.value.code is ErrorCode.E_SCHEMA_TYPE

    with pytest.raises(TurnRejected) as bad_evidence:
        writer._params(
            turn,
            ValidatedAction(
                kind="introduce",
                params={"introduces_as": "Kael", "evidence_event_id": 123},
            ),
            0,
        )
    assert bad_evidence.value.code is ErrorCode.E_SCHEMA_TYPE

    fallback = writer._params(
        turn,
        ValidatedAction(
            kind="introduce",
            params={"introduces_as": "Kael", "evidence_event_id": ""},
        ),
        0,
    )
    assert fallback["evidence_event_id"] == "e_d93:2:kael:speak:0"


# -- D93-D4.4: engine-authored text carries no true person name ---------------


def test_engine_summaries_and_planner_titles_carry_no_agent_names() -> None:
    ctx = _ctx(tick=2)
    actions = [
        *to_validated_actions(
            _decision(
                MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę"), tick=2
            ),
            ctx=ctx,
        ),
        *to_validated_actions(
            _decision(WaitAction(type="WAIT", duration_ticks=1, rationale="czekam"), tick=2),
            ctx=ctx,
        ),
        *to_validated_actions(
            _decision(Improvise(type="IMPROVISE", what="śpiewa", rationale="r"), tick=2),
            ctx=ctx,
        ),
        *to_validated_actions(
            _decision(
                InteractWith(
                    type="INTERACT_WITH", target_object_id="i:i_noz", verb="USE", rationale="r"
                ),
                tick=2,
            ),
            ctx=ctx,
        ),
        *to_validated_actions(
            _decision(
                CompleteTask(
                    type="COMPLETE_TASK",
                    task_id="t:t_seed_roof",
                    outcome="SUCCESS",
                    rationale="r",
                ),
                tick=2,
                task_ref={
                    "task_id": "t_seed_roof",
                    "title": "Naprawić dach stajni",
                    "status": "in_progress",
                },
            ),
            ctx=ctx,
        ),
    ]
    summaries = [str(action.params.get("summary", "")) for action in actions]
    for summary in summaries:
        for name in ("Kael", "Barris", "Marta"):
            assert name not in summary, summary
    assert any("wyrusza" in summary for summary in summaries)
    for name, template in EVENT_SUMMARY_TEMPLATES.items():
        for person in ("actor_name", "person_label", "recipient_name", "task_title", "to_label"):
            if name == "writer_move" and person == "to_label":
                continue
            if name == "writer_arrive" and person == "to_label":
                continue
            if name == "writer_pay_gold" and person == "to_label":
                continue
            if name == "arrival" and person == "to_label":
                continue
            assert f"%({person})s" not in template, (name, person, template)
    assert "Kael" not in arrival_summary("Rynek", "Karczma -> Rynek")
    refs = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
    for seed in range(8):
        for day in range(1, 4):
            for agent in ("kael", "barris", "marta"):
                plan = plan_daily_task(seed, day, agent, refs)
                if plan is not None:
                    for name in ("Kael", "Barris", "Marta", "kael", "barris", "marta"):
                        assert name not in plan.title, plan.title


def test_system_prompt_and_hint_carry_observer_identity_contract() -> None:
    assert "nieznajomy" in SYSTEM_PROMPT
    assert "introduces_as" in SYSTEM_PROMPT
    assert "przedstawienia" in SYSTEM_PROMPT
    assert "SPEAK_TO.introduces_as" in SYSTEM_PROMPT
    assert "introduces_as" in STRUCTURED_HINT_TEXT
    # The structured hint still advertises the optional field without duplicating rationale.
    assert json.dumps("introduces_as") in STRUCTURED_HINT_TEXT
    prompt_manifest = Path(__file__).resolve().parents[2] / "tools" / "prompt_manifest.py"
    assert prompt_manifest.is_file()

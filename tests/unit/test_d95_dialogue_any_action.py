"""D95 unit tests: dialogue on any action, residual repairs, target-name repair, diagnostics.

Deterministic, no Neo4j/network: the ``AgentDecision`` schema relaxation, envelope hoist/override,
the residual-shape repair table, the gatekeeper-appended public/neutral ``speak`` write and its
``e_<turn>:speak:<idx>`` key, one-attempt commits for PAY_GOLD/MOVE_TO/WAIT + dialogue, the
repeated-dialogue gate on decision-level dialogue, the ``/dialogue`` leak pointer, the
display-name -> key target repair (unambiguous/ambiguous/unknown/player), the stimulus enqueue for
appended speech, and digest exclusion of the new diagnostics.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from pydantic import ValidationError

from socius_engine.domain import (
    AgentDecision,
    AgentTurnReport,
    ErrorCode,
    MoveTo,
    PayGold,
    SpeakTo,
    TickReport,
    TurnDiagnostics,
    WaitAction,
    WriteOutcome,
)
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode, LockToken
from socius_engine.inference import MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    EventQueue,
    TickEngine,
    TransactionGatekeeper,
)
from socius_engine.orchestrator.gatekeeper import to_validated_actions
from socius_engine.orchestrator.turn import TurnRunner
from socius_engine.orchestrator.turn_envelope import (
    normalise_action_envelope,
    repair_residual_shapes,
)
from socius_engine.orchestrator.validators import SemanticValidator
from socius_engine.simulation import NullAdapter, derive_seed
from socius_engine.telemetry import TraceWriter

CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")
DECISION_ID = UUID("00000000-0000-4000-8000-000000000001")


def _agent(key: str, name: str, **extra: Any) -> GraphNode:
    return GraphNode(key=key, label="Agent", props={"name": name, "visibility": "PUBLIC", **extra})


def _loc(key: str = "karczma") -> GraphNode:
    return GraphNode(key=key, label="Location", props={"name": key.title(), "visibility": "PUBLIC"})


def _edge(kind: str, source: str, target: str, **props: Any) -> GraphEdge:
    return GraphEdge(type=kind, source=source, target=target, props=props)


def _ctx(
    *,
    nodes: tuple[GraphNode, ...] | None = None,
    edges: tuple[GraphEdge, ...] | None = None,
    tick: int = 5,
) -> GraphContext:
    default_nodes = (
        _agent("kael", "Kael", gold=5),
        _agent("barris", "Barris", gold=0),
        _agent("marta", "Marta", gold=0),
        _loc("karczma"),
        _loc("rynek"),
    )
    default_edges = (
        _edge("LOCATED_IN", "kael", "karczma"),
        _edge("LOCATED_IN", "barris", "karczma"),
        _edge("LOCATED_IN", "marta", "karczma"),
        _edge("CONNECTS", "karczma", "rynek", travel_ticks=2),
    )
    return GraphContext(
        root_key="kael",
        tick=tick,
        depth=2,
        graph_version=1,
        nodes=default_nodes if nodes is None else nodes,
        edges=default_edges if edges is None else edges,
        lock_tokens={"Agent:kael": LockToken(version=1, updated_tick=0)},
    )


def _decision(action: Any, *, dialogue: str | None = None, agent: str = "kael") -> AgentDecision:
    return AgentDecision(
        decision_id=DECISION_ID,
        session_id="d95",
        tick_id=5,
        agent_id=agent,
        context_id=CONTEXT_ID,
        action=action,
        dialogue=dialogue,
        rationale="test",
    )


def _raw(
    action: dict[str, Any],
    *,
    dialogue: str | None = None,
    rationale: str = "test",
) -> str:
    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "decision_id": str(DECISION_ID),
        "session_id": "d95",
        "tick_id": 5,
        "agent_id": "kael",
        "context_id": str(CONTEXT_ID),
        "action": action,
        "rationale": rationale,
    }
    if dialogue is not None:
        payload["dialogue"] = dialogue
    return json.dumps(payload, ensure_ascii=False)


class _Repo:
    def __init__(self, ctx: GraphContext) -> None:
        self._ctx = ctx

    async def open_tasks(self, *_a: Any, **_k: Any) -> list[Any]:
        return []

    async def recent_events(self, *_a: Any, **_k: Any) -> list[Any]:
        return []

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return []

    async def world_state(self) -> dict[str, Any]:
        return {"graph_version": 0}


class _Retriever:
    def __init__(self, ctx: GraphContext) -> None:
        self.repository = _Repo(ctx)
        self._ctx = ctx

    async def retrieve(self, *_a: Any, **_k: Any) -> GraphContext:
        return self._ctx


class _Writer:
    def __init__(self) -> None:
        self.turns: list[Any] = []

    async def commit_turn(self, turn: Any, **_kw: Any) -> WriteOutcome:
        self.turns.append(turn)
        return WriteOutcome(
            turn_id=turn.turn_id,
            replayed=False,
            graph_version_after=turn.graph_version + 1,
        )


def _runner(
    ctx: GraphContext, responses: list[str], *, writer: _Writer | None = None
) -> TurnRunner:
    w = writer or _Writer()
    return TurnRunner(
        retriever=_Retriever(ctx),
        inference=MockInference(responses),
        gatekeeper=TransactionGatekeeper(_Repo(ctx), w),  # type: ignore[arg-type]
        executor=ActionExecutor(),
        session_id="d95",
        max_attempts=3,
    )


# -- D95-D2.1: schema ----------------------------------------------------------


def test_decision_schema_allows_dialogue_on_any_action_and_keeps_speak_to_fields_only() -> None:
    for action in (
        PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=1, rationale="płacę"),
        MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę"),
        WaitAction(type="WAIT", duration_ticks=1, rationale="czekam"),
    ):
        decision = _decision(action, dialogue="Mówię przy okazji.")
        assert decision.dialogue == "Mówię przy okazji."
        assert decision.action.type == action.type

    # SPEAK_TO keeps its required action.dialogue canonical.
    with pytest.raises(ValidationError):
        AgentDecision.model_validate(
            {
                "schema_version": "1.0",
                "decision_id": str(DECISION_ID),
                "session_id": "d95",
                "tick_id": 5,
                "agent_id": "kael",
                "context_id": str(CONTEXT_ID),
                "action": {"type": "SPEAK_TO", "target_agent_id": "a:barris", "rationale": "x"},
                "dialogue": "Cześć.",
                "rationale": "x",
            }
        )
    # tone / introduces_as stay SPEAK_TO-only action fields (typed schema errors elsewhere).
    for extra in ({"tone": "warm"}, {"introduces_as": "Kael"}):
        with pytest.raises(ValidationError):
            AgentDecision.model_validate(
                {
                    "schema_version": "1.0",
                    "decision_id": str(DECISION_ID),
                    "session_id": "d95",
                    "tick_id": 5,
                    "agent_id": "kael",
                    "context_id": str(CONTEXT_ID),
                    "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "x", **extra},
                    "dialogue": "Cześć.",
                    "rationale": "x",
                }
            )


# -- D95-D2.1 / D3.1: envelope hoist, SPEAK_TO override and repair table -------


def test_envelope_hoists_action_dialogue_for_any_action_and_speak_to_action_wins() -> None:
    hoisted: dict[str, int] = {}
    cleaned, histogram = normalise_action_envelope(
        {
            "action": {
                "type": "PAY_GOLD",
                "target_agent_id": "a:barris",
                "amount": 1,
                "rationale": "płacę",
                "dialogue": "Zapłacone.",
            },
            "rationale": "płacę",
        },
        hoisted=hoisted,
    )
    assert cleaned["dialogue"] == "Zapłacone."
    assert hoisted == {"dialogue": 1}
    assert "action.dialogue" not in histogram

    counters: dict[str, int] = {}
    speak_cleaned, _ = normalise_action_envelope(
        {
            "action": {
                "type": "SPEAK_TO",
                "target_agent_id": "a:barris",
                "dialogue": "Wersja akcji.",
                "rationale": "mówię",
            },
            "dialogue": "Wersja decyzji.",
            "rationale": "mówię",
        },
        counters=counters,
    )
    assert speak_cleaned["dialogue"] == "Wersja akcji."
    assert speak_cleaned["action"]["dialogue"] == "Wersja akcji."
    assert counters == {"dialogue_overridden": 1}


def test_repair_residual_shapes_rule_table() -> None:
    # R3: a present blank SPEAK_TO dialogue repairs deterministically to WAIT and is recorded.
    repairs: dict[str, int] = {}
    repaired = repair_residual_shapes(
        {
            "action": {
                "type": "SPEAK_TO",
                "target_agent_id": "a:barris",
                "dialogue": "   ",
                "rationale": "mówię",
            },
            "rationale": "mówię",
        },
        repairs=repairs,
    )
    assert repaired["action"] == {"type": "WAIT", "duration_ticks": 1, "rationale": "mówię"}
    assert "dialogue" not in repaired
    assert repairs == {"empty_speak_to": 1}

    # A missing SPEAK_TO dialogue stays a schema error (E_SCHEMA_MISSING_FIELD).
    repairs = {}
    missing = repair_residual_shapes(
        {"action": {"type": "SPEAK_TO", "target_agent_id": "a:barris", "rationale": "x"}},
        repairs=repairs,
    )
    assert missing["action"]["type"] == "SPEAK_TO"
    assert repairs == {}

    # R5: a blank decision-level dialogue on a non-SPEAK_TO action is dropped, action untouched.
    repairs = {}
    blank = repair_residual_shapes(
        {
            "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"},
            "dialogue": "  ",
            "rationale": "czekam",
        },
        repairs=repairs,
    )
    assert "dialogue" not in blank
    assert blank["action"]["type"] == "WAIT"
    assert repairs == {"blank_dialogue_dropped": 1}

    # R1: SPEAK_TO-only fields on a non-SPEAK_TO action are dropped and recorded (D16 filter).
    _, histogram = normalise_action_envelope(
        {
            "action": {
                "type": "WAIT",
                "duration_ticks": 1,
                "rationale": "czekam",
                "tone": "warm",
                "introduces_as": "Kael",
            },
            "rationale": "czekam",
        }
    )
    assert histogram == {"action.introduces_as": 1, "action.tone": 1}


# -- D95-D2.2: gatekeeper mapping and appended speak write ---------------------


def test_gatekeeper_appends_public_neutral_speak_with_listener_or_broadcast() -> None:
    ctx = _ctx()
    pay = _decision(
        PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=2, rationale="płacę"),
        dialogue="Masz, oddaj wieczorem.",
    )
    pay_actions = to_validated_actions(pay, ctx=ctx)
    assert [a.kind for a in pay_actions] == ["transfer_gold", "relation_note", "speak"]
    speak = pay_actions[2]
    assert speak.params == {
        "targets": ["barris"],
        "summary": "Masz, oddaj wieczorem.",
        "location_key": "karczma",
        "private": False,
        "visibility": "PUBLIC",
        "owner_id": None,
    }
    # The only relation_note is the payment's own; the speech adds none.
    assert pay_actions[1].params["reason"] == "pay_gold"

    # Broadcast (no addressee) for WAIT and MOVE_TO.
    wait = _decision(
        WaitAction(type="WAIT", duration_ticks=1, rationale="czekam"), dialogue="Czekam."
    )
    wait_actions = to_validated_actions(wait, ctx=ctx)
    assert [a.kind for a in wait_actions] == ["idle", "speak"]
    assert wait_actions[1].params["targets"] == []
    assert wait_actions[1].params["summary"] == "Czekam."

    move = _decision(
        MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę"),
        dialogue="Wychodzę.",
    )
    move_actions = to_validated_actions(move, ctx=ctx)
    # D95-D2.2/D2.3: the appended speak precedes the move so T2_speak sees the pre-move origin
    # stay (T18_move closes it at the same tick).
    assert [a.kind for a in move_actions] == ["speak", "move"]
    assert move_actions[0].params["targets"] == []
    assert move_actions[0].params["location_key"] == "karczma"

    # No dialogue → unchanged baseline mapping; SPEAK_TO unchanged (no duplicate speak).
    plain_pay = _decision(
        PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=2, rationale="płacę")
    )
    assert [a.kind for a in to_validated_actions(plain_pay, ctx=ctx)] == [
        "transfer_gold",
        "relation_note",
    ]
    speak_to = _decision(
        SpeakTo(type="SPEAK_TO", target_agent_id="a:barris", dialogue="Cześć.", rationale="mówię"),
        dialogue="Cześć.",
    )
    assert [a.kind for a in to_validated_actions(speak_to, ctx=ctx)] == ["speak", "relation_note"]


@pytest.mark.parametrize(
    ("action", "dialogue", "expected_kinds", "expected_key_idx"),
    [
        (
            {"type": "PAY_GOLD", "target_agent_id": "a:barris", "amount": 1, "rationale": "płacę"},
            "Zapłacone.",
            ["transfer_gold", "relation_note", "speak"],
            2,
        ),
        (
            {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"},
            "Czekam.",
            ["idle", "speak"],
            1,
        ),
        (
            {"type": "MOVE_TO", "target_location_id": "l:rynek", "rationale": "idę"},
            "Wychodzę.",
            ["speak", "move"],
            0,
        ),
    ],
)
async def test_turn_runner_commits_action_plus_dialogue_in_one_attempt(
    action: dict[str, Any],
    dialogue: str,
    expected_kinds: list[str],
    expected_key_idx: int,
) -> None:
    ctx = _ctx()
    writer = _Writer()
    runner = _runner(ctx, [_raw(action, dialogue=dialogue)], writer=writer)
    result = await runner.run("kael", 5)

    assert result.report.degraded is False
    assert result.report.attempts == 1
    assert result.report.rejected_attempts == ()
    assert result.decision is not None
    assert result.decision.dialogue == dialogue
    assert result.report.action_type == action["type"]
    assert len(writer.turns) == 1
    turn = writer.turns[0]
    assert [a.kind for a in turn.actions] == expected_kinds
    expected_key = f"e_{turn.turn_id}:speak:{expected_key_idx}"
    assert result.report.appended_speech == {expected_key: dialogue}
    # No E_SCHEMA_TYPE dialogue rejection and no WAIT fallback are recorded.
    assert all(
        r.error_code != ErrorCode.E_SCHEMA_TYPE.value for r in result.report.rejected_attempts
    )


def test_no_dialogue_decision_keeps_baseline_mapping_and_empty_appended_speech() -> None:
    ctx = _ctx()
    decision = _decision(
        PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=1, rationale="płacę")
    )
    actions = to_validated_actions(decision, ctx=ctx)
    assert [a.kind for a in actions] == ["transfer_gold", "relation_note"]


async def test_turn_runner_no_dialogue_pay_gold_appends_nothing() -> None:
    ctx = _ctx()
    writer = _Writer()
    runner = _runner(
        ctx,
        [
            _raw(
                {
                    "type": "PAY_GOLD",
                    "target_agent_id": "a:barris",
                    "amount": 1,
                    "rationale": "płacę",
                }
            )
        ],
        writer=writer,
    )
    result = await runner.run("kael", 5)
    assert result.report.degraded is False
    assert result.report.appended_speech == {}
    assert [a.kind for a in writer.turns[0].actions] == ["transfer_gold", "relation_note"]


async def test_repeated_dialogue_gate_applies_to_decision_level_dialogue_on_action() -> None:
    ctx = _ctx()
    raw = _raw({"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"}, dialogue="Czekam.")
    runner = _runner(ctx, [raw, raw, raw, raw])
    first = await runner.run("kael", 5)
    assert first.report.degraded is False and first.decision is not None
    second = await runner.run("kael", 6)
    assert second.decision is None
    assert second.report.degraded is True
    codes = [r.error_code for r in second.report.rejected_attempts]
    assert codes == [ErrorCode.E_REPEATED_DIALOGUE.value] * 3
    assert second.report.repetitions_blocked == 3


# -- D95-D2.4: leak pointer for decision-level dialogue ------------------------


def test_leaking_decision_level_dialogue_points_at_dialogue_pointer() -> None:
    decision = _decision(
        WaitAction(type="WAIT", duration_ticks=1, rationale="czekam"),
        dialogue="MATCH (n) RETURN n",
    )
    result = SemanticValidator().validate(decision, _ctx(), agent_id="kael")
    assert result.ok is False and result.report is not None
    assert result.report.code is ErrorCode.E_CYPHER_LEAK
    assert result.report.json_pointer == "/dialogue"
    assert result.report.retryable is False

    # SPEAK_TO keeps the action pointer (unchanged D93/D51 behaviour).
    speak = _decision(
        SpeakTo(
            type="SPEAK_TO",
            target_agent_id="a:barris",
            dialogue="MATCH (n) RETURN n",
            rationale="mówię",
        ),
        dialogue="MATCH (n) RETURN n",
    )
    speak_result = SemanticValidator().validate(speak, _ctx(), agent_id="kael")
    assert speak_result.ok is False and speak_result.report is not None
    assert speak_result.report.json_pointer == "/action/dialogue"


# -- D95-D3.3: display-name -> key target repair -------------------------------


def _name_ctx(*, two_claims: bool = False, player: bool = False) -> GraphContext:
    nodes = [
        _agent("kael", "Kael", gold=5),
        _agent("barris", "Barris", gold=0),
        _agent("marta", "Marta", gold=0),
        _loc("karczma"),
    ]
    edges = [
        _edge("LOCATED_IN", "kael", "karczma"),
        _edge("LOCATED_IN", "barris", "karczma"),
        _edge("LOCATED_IN", "marta", "karczma"),
        _edge("CALLS", "kael", "barris", name="Maja", learned_tick=1),
    ]
    if two_claims:
        edges.append(_edge("CALLS", "kael", "marta", name="Maja", learned_tick=1))
    if player:
        nodes.append(
            GraphNode(
                key="player:alice",
                label="Player",
                props={"visibility": "PUBLIC", "bound_agent_key": "barris"},
            )
        )
        edges.append(_edge("CALLS", "kael", "player:alice", name="alice", learned_tick=1))
    return _ctx(nodes=tuple(nodes), edges=tuple(edges))


async def test_target_display_name_repair_resolves_unambiguous_agent_and_player() -> None:
    raw = _raw(
        {
            "type": "SPEAK_TO",
            "target_agent_id": "Maja",
            "dialogue": "Cześć, Majo.",
            "rationale": "witam",
        }
    )
    runner = _runner(_name_ctx(), [raw])
    result = await runner.run("kael", 5)
    assert result.report.degraded is False
    assert result.report.target_name_repairs == 1
    assert result.decision is not None
    assert result.decision.action.target_agent_id == "a:barris"

    player_raw = _raw(
        {
            "type": "SPEAK_TO",
            "target_agent_id": "alice",
            "dialogue": "Cześć, alice.",
            "rationale": "witam",
        }
    )
    player_runner = _runner(_name_ctx(player=True), [player_raw])
    player_result = await player_runner.run("kael", 5)
    assert player_result.report.degraded is False
    assert player_result.report.target_name_repairs == 1
    assert player_result.decision is not None
    assert player_result.decision.action.target_agent_id == "player:alice"


async def test_target_display_name_repair_ambiguous_and_unknown_stay_typed_refusals() -> None:
    ambiguous_raw = _raw(
        {
            "type": "SPEAK_TO",
            "target_agent_id": "Maja",
            "dialogue": "Cześć.",
            "rationale": "witam",
        }
    )
    ambiguous = _runner(_name_ctx(two_claims=True), [ambiguous_raw] * 3)
    result = await ambiguous.run("kael", 5)
    assert result.decision is None and result.report.degraded is True
    assert result.report.target_name_repairs == 0
    assert result.report.rejected_attempts[0].error_code == ErrorCode.E_REF_UNKNOWN_NODE.value
    hint = (
        SemanticValidator()
        .validate(
            _decision(
                SpeakTo(
                    type="SPEAK_TO", target_agent_id="Maja", dialogue="Cześć.", rationale="witam"
                )
            ),
            _name_ctx(two_claims=True),
            agent_id="kael",
        )
        .report
    )
    assert hint is not None
    assert "visible targets: a:barris, a:kael, a:marta" in hint.repair_hint

    unknown_raw = _raw(
        {
            "type": "SPEAK_TO",
            "target_agent_id": "Zdzisław",
            "dialogue": "Cześć.",
            "rationale": "witam",
        }
    )
    unknown = _runner(_name_ctx(), [unknown_raw] * 3)
    unknown_result = await unknown.run("kael", 5)
    assert unknown_result.decision is None and unknown_result.report.degraded is True
    assert unknown_result.report.target_name_repairs == 0
    assert (
        unknown_result.report.rejected_attempts[0].error_code == ErrorCode.E_REF_UNKNOWN_NODE.value
    )


# -- D95-D2.3: stimulus for appended speech ------------------------------------


class _StimulusRunner:
    def __init__(self, dialogue: str) -> None:
        self.dialogue = dialogue

    async def run(self, agent_id: str, tick_id: int, *, observations: Any = ()) -> Any:
        report = AgentTurnReport(
            agent_id=agent_id,
            attempts=1,
            degraded=False,
            action_type="WAIT",
            appended_speech={"e_d95:5:kael:speak:1": self.dialogue},
        )
        return SimpleNamespace(report=report, command=None)


class _StimulusRepo:
    def __init__(self, participants: list[str] | None = None, *, error: Exception | None = None):
        self.participants = participants or []
        self.error = error
        self.calls: list[tuple[str, str]] = []

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return []

    async def world_state(self) -> dict[str, Any]:
        return {"graph_version": 0}

    async def event_participants(self, event_key: str, *, speaker_key: str) -> list[str]:
        self.calls.append((event_key, speaker_key))
        if self.error is not None:
            raise self.error
        return list(self.participants)


async def test_appended_speech_enqueues_next_tick_stimulus_for_listener_and_witnesses(
    tmp_path: Path,
) -> None:
    dialogue = "Zapłacone, dziękuję. " + ("x" * 240)
    repo = _StimulusRepo(["barris", "marta", "kael"])
    queue = EventQueue()
    trace = TraceWriter(tmp_path / "trace.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=["kael"],
        session_id="d95:stimulus",
        repository=repo,  # type: ignore[arg-type]
        turn_runner=_StimulusRunner(dialogue),  # type: ignore[arg-type]
        ambient_beats=[],
    )
    try:
        await engine.run_tick(0)
    finally:
        trace.close()
    assert engine.stimulus_errors == []
    assert repo.calls == [("e_d95:5:kael:speak:1", "kael")]
    events = await queue.freeze(1)
    assert len(events) == 1
    event = events[0]
    assert event.kind == "AGENT_SPEECH"
    assert event.actor_id == "kael"
    assert event.target_ids == ("barris", "marta")
    assert event.payload == {"summary": dialogue[:200]}
    seed = derive_seed(42, 0, "stimulus:e_d95:5:kael:speak:1")
    assert event.event_id == UUID(int=(seed << 64) | seed, version=4)


async def test_appended_speech_stimulus_read_failure_records_error_with_no_targets(
    tmp_path: Path,
) -> None:
    repo = _StimulusRepo(error=RuntimeError("participants boom"))
    queue = EventQueue()
    trace = TraceWriter(tmp_path / "trace-fail.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=["kael"],
        session_id="d95:stimulus-fail",
        repository=repo,  # type: ignore[arg-type]
        turn_runner=_StimulusRunner("Cześć."),  # type: ignore[arg-type]
        ambient_beats=[],
    )
    try:
        await engine.run_tick(0)
    finally:
        trace.close()
    assert len(engine.stimulus_errors) == 1
    assert "participants boom" in engine.stimulus_errors[0]
    events = await queue.freeze(1)
    assert len(events) == 1
    assert events[0].target_ids == ()


# -- D95 diagnostics are digest-excluded ---------------------------------------


def _tick_report(report: AgentTurnReport) -> TickReport:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return TickReport(
        session_id="d95",
        tick_id=5,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=(report,),
        trace_id="d95:tick:5",
        started_at=now,
        finished_at=now,
    )


def test_new_d95_diagnostics_are_digest_excluded() -> None:
    plain = AgentTurnReport(agent_id="kael", action_type="WAIT", attempts=1)
    changed = AgentTurnReport(
        agent_id="kael",
        action_type="WAIT",
        attempts=1,
        diagnostics=TurnDiagnostics(
            repair_applications={"empty_speak_to": 1, "dialogue_overridden": 1},
            target_name_repairs=2,
            appended_speech={"e_d95:5:kael:speak:1": "Cześć."},
        ),
    )
    assert (
        _tick_report(plain).deterministic_digest() == _tick_report(changed).deterministic_digest()
    )
    assert changed.model_dump(mode="json")["target_name_repairs"] == 2

"""D51 unit tests: IMPROVISE action/validation/counters/stimulus and declarative conditions."""

from __future__ import annotations

import copy
import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from benchmarks.harness.metrics import evaluation_from_reports, metrics_from_reports
from pydantic import ValidationError

from socius_engine.domain import (
    AgentDecision,
    AgentTurnReport,
    CompleteTask,
    DispatchCommand,
    ErrorCode,
    EventKind,
    Improvise,
    MoveTo,
    RejectedAttempt,
    TaskCondition,
    TickReport,
    TurnRejected,
    WorldFixture,
    condition_from_props,
    evaluate_condition,
    format_condition,
)
from socius_engine.graph.queries import READ_QUERIES, WRITE_QUERIES, read_query, write_query
from socius_engine.graph.seed import _task_row
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode, LockToken
from socius_engine.graph.writer import (
    _GUARD_BY_KIND,
    _LEASE_GUARDED,
    _VERSION_GUARDED,
    CONDITION_TEMPLATE_BY_KIND,
    TEMPLATE_BY_KIND,
)
from socius_engine.inference import InferenceCapabilities, MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    EventQueue,
    GrammarValidator,
    SemanticValidator,
    TickEngine,
    TurnRunner,
)
from socius_engine.orchestrator.gatekeeper import to_validated_actions
from socius_engine.orchestrator.turn import SYSTEM_PROMPT, action_field_names
from socius_engine.simulation import NullAdapter, derive_seed
from socius_engine.telemetry import TraceWriter

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "world" / "demo_v1.json"
CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")
SESSION = "d51:unit"


def _ctx(*, transit: bool = False) -> GraphContext:
    agent_props: dict[str, Any] = {"name": "Kael", "visibility": "PUBLIC"}
    if transit:
        agent_props.update({"moving_to": "rynek", "arrival_tick": 2, "moving_from": "karczma"})
    nodes = (
        GraphNode(key="kael", label="Agent", props=agent_props),
        GraphNode(key="barris", label="Agent", props={"name": "Barris"}),
        GraphNode(key="marta", label="Agent", props={"name": "Marta"}),
        GraphNode(key="karczma", label="Location", props={"name": "Karczma"}),
        GraphNode(key="rynek", label="Location", props={"name": "Rynek"}),
        GraphNode(key="i_ziola", label="Item", props={"name": "zioła"}),
        GraphNode(key="i_noz", label="Item", props={"name": "nóż"}),
        GraphNode(key="f_seed_debt", label="Fact", props={"predicate": "MA_DŁUG", "amount": 20}),
        GraphNode(
            key="t_seed_herbs",
            label="Task",
            props={
                "title": "Dostarczyć zioła na Rynek",
                "status": "in_progress",
                "condition_kind": "item_at",
                "condition_item": "i_ziola",
                "condition_location": "rynek",
                "deliver_item": "i_ziola",
                "location_key": "rynek",
            },
        ),
    )
    edges: tuple[GraphEdge, ...] = ()
    if not transit:
        edges = (
            GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
            GraphEdge(type="LOCATED_IN", source="barris", target="karczma", props={}),
            GraphEdge(type="LOCATED_IN", source="marta", target="rynek", props={}),
            GraphEdge(type="OWNS", source="marta", target="i_ziola", props={}),
            GraphEdge(type="OWNS", source="barris", target="i_noz", props={}),
        )
    return GraphContext(
        root_key="kael",
        tick=1,
        depth=2,
        graph_version=1,
        nodes=nodes,
        edges=edges,
        lock_tokens={"Agent:kael": LockToken(version=1, updated_tick=0)},
    )


def _decision(action: Any, *, agent: str = "kael", task_ref: Any = None) -> AgentDecision:
    return AgentDecision(
        decision_id=UUID("00000000-0000-4000-8000-000000000001"),
        session_id=SESSION,
        tick_id=1,
        agent_id=agent,
        context_id=CONTEXT_ID,
        action=action,
        task_ref=task_ref,
        rationale="działanie",
    )


def _improv(what: str = "tańczy w środku bójki", *, agent: str = "kael") -> AgentDecision:
    return _decision(
        Improvise(type="IMPROVISE", what=what, rationale="robię coś własnego"),
        agent=agent,
    )


class _JsonObjectOnly(MockInference):
    async def probe(self) -> InferenceCapabilities:
        return InferenceCapabilities(
            provider="openai_compatible", supports_json_object=True, supports_json_schema=False
        )


class _StaticRepo:
    async def open_tasks(self, *_args: Any, **_kwargs: Any) -> list[Any]:
        return []

    async def recent_events(self, *_args: Any, **_kwargs: Any) -> list[Any]:
        return []


class _StaticRetriever:
    def __init__(self, ctx: GraphContext) -> None:
        self.repository = _StaticRepo()
        self._ctx = ctx

    async def retrieve(self, *_args: Any, **_kwargs: Any) -> GraphContext:
        return self._ctx


class _RecordingGate:
    def __init__(self, *, error: Exception | None = None) -> None:
        self.calls: list[tuple[Any, Any, dict[str, Any]]] = []
        self.error = error

    async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
        self.calls.append((ctx, decision, kwargs))
        if self.error is not None:
            raise self.error
        return SimpleNamespace(
            outcome=SimpleNamespace(
                replayed=False,
                turn_id=f"{decision.session_id}:{decision.tick_id}:{decision.agent_id}",
                graph_version_after=2,
            ),
            dropped_proposals=(),
        )


class _StubExecutor:
    def __init__(self) -> None:
        self.real = ActionExecutor()

    def to_command(self, decision: Any, *, commit_tx_id: str, graph_version: int) -> Any:
        return self.real.to_command(
            decision, commit_tx_id=commit_tx_id, graph_version=graph_version
        )


# -- A1: action schema, prompt/hint and template ---------------------------------


def test_improvise_schema_bounds_and_no_new_fields() -> None:
    assert Improvise.model_fields.keys() == {"rationale", "type", "what"}
    assert action_field_names("IMPROVISE") == ("rationale", "type", "what")
    ok = Improvise(type="IMPROVISE", what="x" * 200, rationale="r")
    assert ok.what == "x" * 200
    for bad in ("", "   ", "x" * 201):
        with pytest.raises(ValidationError):
            Improvise(type="IMPROVISE", what=bad, rationale="r")
    for extra in ({"target_agent_id": "a:barris"}, {"target_location_id": "l:rynek"}):
        with pytest.raises(ValidationError):
            Improvise(type="IMPROVISE", what="ok", rationale="r", **extra)  # type: ignore[call-arg]


def test_event_kind_action_is_the_only_new_event_kind() -> None:
    assert EventKind.ACTION.value == "action"
    assert [kind.value for kind in EventKind].count("action") == 1


async def test_prompt_and_hint_open_the_improvise_door_explicitly() -> None:
    assert "IMPROVISE" in SYSTEM_PROMPT
    assert "what" in SYSTEM_PROMPT and "200" in SYSTEM_PROMPT
    runner = TurnRunner(
        retriever=object(),  # type: ignore[arg-type]
        inference=_JsonObjectOnly(),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id=SESSION,
    )
    hint = await runner._structured_hint()
    assert 'IMPROVISE: {"type":"IMPROVISE","what":"..."}' in hint
    assert "nie zmienia" in hint or "niczego nie zmienia" in hint
    # The D48 prompt surface still advertises only the supported effects.
    for token in ("OPEN", "READ", "DESTROY"):
        assert token not in SYSTEM_PROMPT
        assert token not in hint


def test_t17_template_is_an_event_only_write_with_version_guard_and_witnesses() -> None:
    assert TEMPLATE_BY_KIND["improv"] == "T17_improv_event"
    assert "T17_improv_event" in WRITE_QUERIES
    assert "T17_improv_event" not in READ_QUERIES
    assert "improv" in _VERSION_GUARDED and "improv" in _LEASE_GUARDED
    assert _GUARD_BY_KIND["improv"] == ("Agent", "agent")
    text = write_query("T17_improv_event")
    assert "e_' + $turn_id + ':improv" in text
    assert "e.kind = 'action'" in text
    assert "e.visibility = 'PUBLIC'" in text
    assert "WHERE a.version = $expected_version + 1" in text
    assert "PARTICIPATED_IN {role: 'actor'}" in text
    assert "PARTICIPATED_IN {role: 'witness'}" in text
    assert "OCCURRED_AT" in text
    assert "LOCATED_IN" in text and "collect(DISTINCT w)" in text
    # No write beyond the Event and its participation/location edges.
    for forbidden in (":Fact", ":Item", ":Task", "KNOWS_ABOUT", "MA_DŁUG", "gold", "owner"):
        assert forbidden not in text
    assert "datetime" not in text.lower() and "now()" not in text.lower()


def test_improvise_maps_to_one_event_only_write_and_executor_command() -> None:
    decision = _improv("śpiewa balladę o długu")
    actions = to_validated_actions(decision, ctx=_ctx())
    assert [action.kind for action in actions] == ["improv"]
    assert actions[0].params["what"] == "śpiewa balladę o długu"
    assert actions[0].params["summary"] == "Kael: śpiewa balladę o długu"
    assert actions[0].params["location_key"] == "karczma"

    command = ActionExecutor().to_command(decision, commit_tx_id="turn-1", graph_version=3)
    world = ActionExecutor().to_world_command(command)
    assert world.action_type == "OBSERVE"
    assert world.target_id is None
    assert world.payload == {"what": "śpiewa balladę o długu", "rationale": "robię coś własnego"}


# -- A2: validation, leak scan, in-transit, counters ----------------------------


def test_grammar_and_semantic_accept_valid_improvise_and_reject_bad_shape() -> None:
    grammar = GrammarValidator()
    payload = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": 1,
        "agent_id": "kael",
        "context_id": str(CONTEXT_ID),
        "action": {
            "type": "IMPROVISE",
            "what": "wspina się na dach",
            "rationale": "chcę zobaczyć okolicę",
        },
        "rationale": "chcę zobaczyć okolicę",
    }
    parsed = grammar.validate(
        json.dumps(payload, ensure_ascii=False), context_id=CONTEXT_ID, agent_id="kael"
    )
    assert parsed.ok and parsed.decision is not None
    semantic = SemanticValidator().validate(parsed.decision, _ctx(), agent_id="kael")
    assert semantic.ok

    # Missing / overlong what are schema rejections.
    for bad_action in (
        {"type": "IMPROVISE", "rationale": "x"},
        {"type": "IMPROVISE", "what": "x" * 201, "rationale": "x"},
        {"type": "IMPROVISE", "what": "   ", "rationale": "x"},
    ):
        bad = dict(payload)
        bad["action"] = bad_action
        result = grammar.validate(
            json.dumps(bad, ensure_ascii=False), context_id=CONTEXT_ID, agent_id="kael"
        )
        assert result.ok is False
        assert result.report is not None
        assert result.report.code in {
            ErrorCode.E_SCHEMA_MISSING_FIELD,
            ErrorCode.E_SCHEMA_TYPE,
        }


def test_cypher_leak_scan_covers_improvise_what_and_points_at_it() -> None:
    validator = SemanticValidator()
    leaked_what = validator.validate(
        _improv("MATCH (n) DETACH DELETE n"),
        _ctx(),
        agent_id="kael",
    )
    assert leaked_what.ok is False and leaked_what.report is not None
    assert leaked_what.report.code is ErrorCode.E_CYPHER_LEAK
    assert leaked_what.report.json_pointer == "/action/what"
    assert leaked_what.report.retryable is False

    leaked_rationale = _decision(Improvise(type="IMPROVISE", what="tańczy", rationale="RETURN n"))
    result = validator.validate(leaked_rationale, _ctx(), agent_id="kael")
    assert result.report is not None
    assert result.report.code is ErrorCode.E_CYPHER_LEAK
    assert result.report.json_pointer in {"/rationale", "/action/rationale"}


def test_in_transit_improvise_is_refused_with_existing_code_in_both_layers() -> None:
    decision = _improv()
    transit_ctx = _ctx(transit=True)
    result = SemanticValidator().validate(decision, transit_ctx, agent_id="kael")
    assert result.ok is False and result.report is not None
    assert result.report.code is ErrorCode.E_IN_TRANSIT
    assert result.report.retryable is True
    with pytest.raises(TurnRejected) as exc:
        to_validated_actions(decision, ctx=transit_ctx)
    assert exc.value.code is ErrorCode.E_IN_TRANSIT


async def test_turn_runner_records_improvise_commit_and_failed_attempt_diagnostic() -> None:
    gate = _RecordingGate()
    runner = TurnRunner(
        retriever=_StaticRetriever(_ctx()),  # type: ignore[arg-type]
        inference=MockInference(
            [
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "decision_id": "00000000-0000-4000-8000-000000000001",
                        "session_id": SESSION,
                        "tick_id": 1,
                        "agent_id": "kael",
                        "context_id": str(CONTEXT_ID),
                        "action": {
                            "type": "IMPROVISE",
                            "what": "tańczy",
                            "rationale": "rada",
                        },
                        "rationale": "rada",
                    },
                    ensure_ascii=False,
                )
            ]
        ),
        gatekeeper=gate,  # type: ignore[arg-type]
        executor=_StubExecutor(),  # type: ignore[arg-type]
        session_id=SESSION,
    )
    ok = await runner.run("kael", 1)
    assert ok.report.degraded is False
    assert ok.report.action_type == "IMPROVISE"
    assert ok.report.attempted_action_type == "IMPROVISE"
    # The gatekeeper was invoked with a real decision whose action is IMPROVISE.
    assert gate.calls[0][1].action.type == "IMPROVISE"

    too_long = json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": SESSION,
            "tick_id": 1,
            "agent_id": "kael",
            "context_id": str(CONTEXT_ID),
            "action": {"type": "IMPROVISE", "what": "x" * 201, "rationale": "x"},
            "rationale": "x",
        }
    )
    failed_runner = TurnRunner(
        retriever=_StaticRetriever(_ctx()),  # type: ignore[arg-type]
        inference=MockInference([too_long, too_long, too_long]),
        gatekeeper=_RecordingGate(),  # type: ignore[arg-type]
        executor=_StubExecutor(),  # type: ignore[arg-type]
        session_id=SESSION,
    )
    failed = await failed_runner.run("kael", 1)
    assert failed.report.degraded is True
    assert failed.report.action_type == "WAIT"
    assert failed.report.attempted_action_type == "IMPROVISE"


def _improv_command(
    tick: int = 0, *, what: str = "tańczy w bójce", turn: str = "turn-1"
) -> DispatchCommand:
    return DispatchCommand(
        command_id=UUID("00000000-0000-4000-8000-000000000001"),
        tick_id=tick,
        session_id=SESSION,
        agent_id="kael",
        decision_id=UUID("00000000-0000-4000-8000-000000000002"),
        action=Improvise(type="IMPROVISE", what=what, rationale="rada"),
        commit_tx_id=turn,
        graph_version=1,
        issued_at=datetime(2026, 1, 1, tzinfo=UTC),
        idempotency_key="0" * 64,
    )


def test_metrics_count_improv_commits_degraded_and_cypher_leak_on_what() -> None:
    reports = [
        TickReport(
            session_id=SESSION,
            tick_id=0,
            status="COMMIT",
            rng_seed=1,
            graph_version_before=0,
            graph_version_after=1,
            agents=(
                AgentTurnReport(
                    agent_id="kael",
                    action_type="IMPROVISE",
                    attempted_action_type="IMPROVISE",
                ),
                AgentTurnReport(
                    agent_id="barris",
                    action_type="WAIT",
                    attempted_action_type="IMPROVISE",
                    degraded=True,
                    fallback_reason="E_CYPHER_LEAK",
                    rejected_attempts=(
                        RejectedAttempt(
                            attempt=1,
                            error_code="E_CYPHER_LEAK",
                            error_detail="E_CYPHER_LEAK [ /action/what ]",
                        ),
                    ),
                ),
            ),
            commands=(_improv_command(0),),
            trace_id="t",
            started_at=datetime.now(UTC),
            finished_at=datetime.now(UTC),
        )
    ]
    metrics = metrics_from_reports(reports)
    assert metrics["improv_commits"] == 1
    assert metrics["improv_degraded"] == 1
    assert metrics["cypher_leak_on_what"] == 1
    evaluation = evaluation_from_reports(reports)
    assert evaluation["improv_commits"] == 1
    assert evaluation["improv_degraded"] == 1
    assert evaluation["cypher_leak_on_what"] == 1


# -- A3: stimulus construction ------------------------------------------------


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


class _CommandRunner:
    def __init__(self, action: Any, *, turn_id: str = "turn-1") -> None:
        self.action = action
        self.turn_id = turn_id

    async def run(self, agent_id: str, tick_id: int, *, observations: Any = ()) -> Any:
        report = AgentTurnReport(
            agent_id=agent_id,
            attempts=1,
            degraded=False,
            action_type=self.action.type,
            attempted_action_type=self.action.type,
        )
        command = DispatchCommand(
            command_id=UUID("00000000-0000-4000-8000-000000000001"),
            tick_id=tick_id,
            session_id=SESSION,
            agent_id=agent_id,
            decision_id=UUID("00000000-0000-4000-8000-000000000002"),
            action=self.action,
            commit_tx_id=self.turn_id,
            graph_version=1,
            issued_at=datetime(2026, 1, 1, tzinfo=UTC),
            idempotency_key="0" * 64,
        )
        return SimpleNamespace(report=report, command=command)


def _stim_engine(tmp_path: Path, repo: _StimulusRepo, runner: _CommandRunner, *, seed: int = 42):
    queue = EventQueue()
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=TraceWriter(tmp_path / "trace.jsonl"),
        session_seed=seed,
        agents=["kael"],
        session_id=SESSION,
        repository=repo,
        turn_runner=runner,
        ambient_beats=[],
        enable_planner=False,
    )
    return engine, queue


def _expected_improv_id(seed: int, tick: int, event_key: str) -> UUID:
    value = derive_seed(seed, tick, f"improv:{event_key}")
    return UUID(int=(value << 64) | value, version=4)


async def test_improvise_enqueues_one_next_tick_witness_stimulus_actor_excluded(tmp_path):
    long_what = "ś" * 200
    repo = _StimulusRepo(["marta", "kael", "barris"])
    engine, queue = _stim_engine(
        tmp_path,
        repo,
        _CommandRunner(Improvise(type="IMPROVISE", what=long_what, rationale="r")),
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert report.status == "COMMIT"
    assert engine.stimulus_errors == []
    assert repo.calls == [("e_turn-1:improv", "kael")]
    events = await queue.freeze(1)
    assert len(events) == 1
    event = events[0]
    assert event.tick_id == 1
    assert event.kind == "OBJECT_INTERACTION"
    assert event.actor_id == "kael"
    assert event.target_ids == ("barris", "marta")
    assert event.payload == {"summary": ("kael: " + long_what)[:200]}
    assert event.event_id == _expected_improv_id(42, 0, "e_turn-1:improv")


async def test_improvise_stimulus_id_is_event_key_derived_and_replay_once(tmp_path):
    repo_a = _StimulusRepo(["barris"])
    engine_a, queue_a = _stim_engine(
        tmp_path,
        repo_a,
        _CommandRunner(Improvise(type="IMPROVISE", what="tańczy", rationale="r"), turn_id="a"),
    )
    try:
        first = await engine_a.run_tick(0)
        second = await engine_a.run_tick(0)
    finally:
        engine_a.trace.close()
    assert first.status == "COMMIT" and second.status == "COMMIT"
    assert queue_a.depth == 1
    events = await queue_a.freeze(1)
    assert len(events) == 1
    assert events[0].event_id == _expected_improv_id(42, 0, "e_a:improv")

    repo_b = _StimulusRepo(["barris"])
    engine_b, queue_b = _stim_engine(
        tmp_path,
        repo_b,
        _CommandRunner(Improvise(type="IMPROVISE", what="tańczy", rationale="r"), turn_id="b"),
    )
    try:
        await engine_b.run_tick(0)
    finally:
        engine_b.trace.close()
    other = (await queue_b.freeze(1))[0]
    assert other.event_id == _expected_improv_id(42, 0, "e_b:improv")
    assert other.event_id != events[0].event_id


async def test_improvise_participant_read_failure_records_error_and_still_stimulates_nobody(
    tmp_path,
):
    repo = _StimulusRepo(error=RuntimeError("participants boom"))
    engine, queue = _stim_engine(
        tmp_path, repo, _CommandRunner(Improvise(type="IMPROVISE", what="tańczy", rationale="r"))
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert report.status == "COMMIT"
    assert len(engine.stimulus_errors) == 1 and "participants boom" in engine.stimulus_errors[0]
    events = await queue.freeze(1)
    assert len(events) == 1
    assert events[0].target_ids == ()
    assert events[0].actor_id == "kael"


async def test_non_speech_typed_effect_enqueues_no_stimulus(tmp_path):
    repo = _StimulusRepo(["barris"])
    engine, queue = _stim_engine(
        tmp_path,
        repo,
        _CommandRunner(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę")),
    )
    try:
        await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert repo.calls == []
    assert await queue.freeze(1) == []


# -- A4/A5: declarative task conditions --------------------------------------


def _raw_fixture() -> dict[str, Any]:
    return copy.deepcopy(json.loads(WORLD.read_text(encoding="utf-8")))


def test_demo_legacy_deliver_item_compiles_to_item_at() -> None:
    fixture = WorldFixture.model_validate(_raw_fixture())
    herbs = next(task for task in fixture.tasks if task.key == "t_seed_herbs")
    cond = herbs.effective_condition()
    assert cond == TaskCondition(kind="item_at", item="i_ziola", location="rynek")
    assert format_condition(cond) == "item_at(i_ziola, rynek)"
    row = _task_row(herbs)
    assert row["condition_kind"] == "item_at"
    assert row["condition_item"] == "i_ziola" and row["condition_location"] == "rynek"
    # Legacy props also compile without stored condition_* fields.
    compiled = condition_from_props({"deliver_item": "i_ziola", "location_key": "rynek"})
    assert compiled == cond


@pytest.mark.parametrize(
    "condition",
    [
        {"kind": "at", "agent": "kael", "location": "karczma"},
        {"kind": "item_at", "item": "i_ziola", "location": "rynek"},
        {"kind": "item_owned", "item": "i_noz", "agent": "barris"},
        {"kind": "debt_amount", "fact": "f_seed_debt", "amount": 0},
    ],
)
def test_four_condition_predicates_validate_and_format(condition: dict[str, Any]) -> None:
    parsed = TaskCondition.model_validate(condition)
    assert condition["kind"] in format_condition(parsed)


@pytest.mark.parametrize(
    "condition",
    [
        {"kind": "because", "agent": "kael"},
        {"kind": "at", "agent": "kael"},
        {"kind": "at", "agent": "kael", "location": "rynek", "extra": "x"},
        {"kind": "at", "agent": "kael", "location": "rynek", "item": "i_noz"},
        {"kind": "item_at", "item": 7, "location": "rynek"},
        {"kind": "item_owned", "item": "i_noz", "agent": True},
        {"kind": "debt_amount", "fact": "f_seed_debt", "amount": True},
        {"kind": "debt_amount", "fact": "f_seed_debt", "amount": -1},
    ],
)
def test_condition_schema_rejects_unknown_kind_param_or_type(condition: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        TaskCondition.model_validate(condition)


@pytest.mark.parametrize(
    "condition",
    [
        {"kind": "at", "agent": "ghost", "location": "rynek"},
        {"kind": "at", "agent": "kael", "location": "nowhere"},
        {"kind": "item_at", "item": "i_missing", "location": "rynek"},
        {"kind": "item_at", "item": "i_ziola", "location": "nowhere"},
        {"kind": "item_owned", "item": "i_missing", "agent": "kael"},
        {"kind": "item_owned", "item": "i_ziola", "agent": "ghost"},
        {"kind": "debt_amount", "fact": "f_missing", "amount": 0},
    ],
)
def test_world_fixture_rejects_dangling_condition_references(condition: dict[str, Any]) -> None:
    raw = _raw_fixture()
    raw["tasks"][2]["condition"] = condition
    with pytest.raises(ValueError):
        WorldFixture.model_validate(raw)


def test_condition_templates_are_four_read_only_guards_not_specializations() -> None:
    assert set(CONDITION_TEMPLATE_BY_KIND) == {"at", "item_at", "item_owned", "debt_amount"}
    for kind, name in CONDITION_TEMPLATE_BY_KIND.items():
        assert name in READ_QUERIES
        assert name not in WRITE_QUERIES
        text = read_query(name)
        assert f"condition_kind = '{kind}'" in text
        assert "RETURN t.key AS key LIMIT 1" in text
        assert "datetime" not in text.lower() and "now()" not in text.lower()
    # Existing specializations stay.
    assert "T12_task_settled_guard" in WRITE_QUERIES
    assert "T21_delivery_guard" in READ_QUERIES


def test_pure_condition_evaluator_covers_all_four_predicates_and_unknown() -> None:
    ctx = _ctx()
    cases = [
        (TaskCondition(kind="at", agent="kael", location="karczma"), True),
        (TaskCondition(kind="at", agent="kael", location="rynek"), False),
        (TaskCondition(kind="item_at", item="i_ziola", location="rynek"), False),
        (TaskCondition(kind="item_owned", item="i_noz", agent="barris"), True),
        (TaskCondition(kind="item_owned", item="i_noz", agent="kael"), False),
        (TaskCondition(kind="debt_amount", fact="f_seed_debt", amount=0), False),
        (TaskCondition(kind="debt_amount", fact="f_seed_debt", amount=20), True),
        (TaskCondition(kind="debt_amount", fact="f_missing", amount=0), None),
    ]
    for cond, expected in cases:
        assert (
            evaluate_condition(cond, nodes=ctx.nodes, edges=ctx.edges, tick=ctx.tick) is expected
        ), cond


def _task_ctx(
    condition: dict[str, Any], *, edges: tuple[GraphEdge, ...] | None = None
) -> GraphContext:
    base = _ctx()
    task = GraphNode(
        key="t_cond",
        label="Task",
        props={"title": "Zadanie", "status": "in_progress", **condition},
    )
    nodes = tuple(n for n in base.nodes if n.label != "Task") + (task,)
    return base.model_copy(update={"nodes": nodes, "edges": edges or base.edges})


def test_semantic_validator_prechecks_unmet_condition_repairably_and_skips_non_success() -> None:
    validator = SemanticValidator()
    ctx = _task_ctx(
        {
            "condition_kind": "item_at",
            "condition_item": "i_ziola",
            "condition_location": "rynek",
        }
    )
    task_ref = {"task_id": "t_cond", "title": "Zadanie", "status": "in_progress"}
    unmet = validator.validate(
        _decision(
            CompleteTask(
                type="COMPLETE_TASK", task_id="t_cond", outcome="SUCCESS", rationale="kończę"
            ),
            task_ref=task_ref,
        ),
        ctx,
        agent_id="kael",
    )
    assert unmet.ok is False and unmet.report is not None
    assert unmet.report.code is ErrorCode.E_TASK_REQUIREMENT_UNMET
    assert unmet.report.json_pointer == "/action/task_id"
    assert unmet.report.retryable is True
    assert "item_at(i_ziola, rynek)" in unmet.report.repair_hint

    for outcome in ("PARTIAL", "FAILED"):
        result = validator.validate(
            _decision(
                CompleteTask(
                    type="COMPLETE_TASK",
                    task_id="t_cond",
                    outcome=outcome,  # type: ignore[arg-type]
                    rationale="kończę",
                ),
                task_ref=task_ref,
            ),
            ctx,
            agent_id="kael",
        )
        assert result.ok is True, outcome

    # Not snapshot-derivable (target location node absent) is left to the commit backstop.
    not_derivable = _task_ctx(
        {
            "condition_kind": "item_at",
            "condition_item": "i_ziola",
            "condition_location": "somewhere_else",
        }
    )
    passed = validator.validate(
        _decision(
            CompleteTask(
                type="COMPLETE_TASK", task_id="t_cond", outcome="SUCCESS", rationale="kończę"
            ),
            task_ref=task_ref,
        ),
        not_derivable,
        agent_id="kael",
    )
    assert passed.ok is True


def test_context_task_line_renders_condition_status_and_keeps_plain_tasks_unchanged() -> None:
    ctx = _ctx()
    tasks = [
        {
            "key": "t_seed_herbs",
            "title": "Dostarczyć zioła na Rynek",
            "status": "in_progress",
            "location_key": "rynek",
            "deliver_item": "i_ziola",
            "condition_kind": "item_at",
            "condition_item": "i_ziola",
            "condition_location": "rynek",
        },
        {"key": "t_plain", "title": "Zwykłe zadanie", "status": "open"},
    ]
    built = ContextBuilder(budget_tokens=2000).build(ctx, agent_key="kael", tasks=tasks)
    herbs_line = next(
        line for line in built.text.splitlines() if line.startswith("ZADANIE t_seed_herbs")
    )
    assert "warunek: item_at(i_ziola, rynek) — NIESPEŁNIONY" in herbs_line
    plain_line = next(
        line for line in built.text.splitlines() if line.startswith("ZADANIE t_plain")
    )
    assert "warunek" not in plain_line

    met_ctx = ctx.model_copy(
        update={
            "edges": (
                *ctx.edges,
                GraphEdge(type="LOCATED_IN", source="i_ziola", target="rynek", props={}),
            )
        }
    )
    met_built = ContextBuilder(budget_tokens=2000).build(met_ctx, agent_key="kael", tasks=tasks)
    met_line = next(
        line for line in met_built.text.splitlines() if line.startswith("ZADANIE t_seed_herbs")
    )
    assert "warunek: item_at(i_ziola, rynek) — SPEŁNIONY" in met_line


def test_condition_refusal_split_counts_repairable_recovered_degraded_and_backstop() -> None:
    unmet_precheck = RejectedAttempt(
        attempt=1,
        error_code="E_TASK_REQUIREMENT_UNMET",
        error_detail="E_TASK_REQUIREMENT_UNMET [ /action/task_id ]",
    )
    guard_backstop = RejectedAttempt(
        attempt=1,
        error_code="E_TASK_REQUIREMENT_UNMET",
        error_detail="guard=condition_item_at node=t_cond expected=none actual=unknown",
    )
    reports = [
        TickReport(
            session_id=SESSION,
            tick_id=0,
            status="COMMIT",
            rng_seed=1,
            graph_version_before=0,
            graph_version_after=1,
            agents=(
                AgentTurnReport(
                    agent_id="kael",
                    action_type="WAIT",
                    attempts=2,
                    degraded=False,
                    rejected_attempts=(unmet_precheck,),
                ),
                AgentTurnReport(
                    agent_id="barris",
                    action_type="COMPLETE_TASK",
                    attempted_action_type="COMPLETE_TASK",
                    degraded=True,
                    fallback_reason="E_TASK_REQUIREMENT_UNMET",
                    errors=("E_TASK_REQUIREMENT_UNMET",),
                    rejected_attempts=(unmet_precheck,),  # type: ignore[arg-type]
                ),
                AgentTurnReport(
                    agent_id="marta",
                    action_type="COMPLETE_TASK",
                    attempted_action_type="COMPLETE_TASK",
                    degraded=True,
                    fallback_reason="E_TASK_REQUIREMENT_UNMET",
                    errors=("E_TASK_REQUIREMENT_UNMET",),
                    rejected_attempts=(guard_backstop,),
                ),
            ),
            trace_id="t",
            started_at=datetime.now(UTC),
            finished_at=datetime.now(UTC),
        )
    ]
    split = evaluation_from_reports(reports)["condition_refusal"]
    assert split == {
        "repairable": 2,
        "recovered": 1,
        "degraded": 2,
        "commit_guard_degraded": 1,
    }

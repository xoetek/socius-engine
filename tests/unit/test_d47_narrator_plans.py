"""D47-T1/T2 unit contract: narrator TASK_CREATION validation/cap and barrier staging."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.domain import (
    CognitiveState,
    ErrorCode,
    System2Proposal,
    TurnRejected,
    ValidatedAction,
)
from socius_engine.domain.day_clock import (
    NARRATOR_CREATED_BY,
    NARRATOR_MAX_OPEN,
    is_open_narrator_task,
    is_open_planner_task,
)
from socius_engine.graph.queries import read_query
from socius_engine.graph.snapshot import GraphContext, GraphNode, LockToken
from socius_engine.inference import MockInference
from socius_engine.orchestrator import EventQueue, MemorySynthesizer, TickEngine
from socius_engine.orchestrator.activation import ActivationScheduler
from socius_engine.orchestrator.gatekeeper import (
    S2_LEASE_OWNER,
    S2_TURN_NAMESPACE,
    TurnResult,
)
from socius_engine.orchestrator.synthesizer import S2_CONTRACT_HINT, validated_actions_for
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

TICK = 10


def _ctx(
    *, tick: int = TICK, agents: tuple[str, ...] = ("kael", "barris", "marta")
) -> GraphContext:
    nodes = [
        GraphNode(key=key, label="Agent", props={"name": key, "visibility": "PUBLIC"})
        for key in agents
    ]
    nodes.append(
        GraphNode(
            key="f_1",
            label="Fact",
            props={"subject_key": "kael", "predicate": "LUBI", "visibility": "PUBLIC"},
        )
    )
    return GraphContext(
        root_key="kael",
        tick=tick,
        depth=2,
        graph_version=7,
        nodes=tuple(nodes),
        edges=(),
        lock_tokens={"Agent:kael": LockToken(version=3, updated_tick=tick)},
    )


def _proposal(payload: dict[str, Any], *, kind: str = "TASK_CREATION") -> System2Proposal:
    return System2Proposal(
        proposal_id=uuid4(),
        session_id="s",
        produced_at_tick=TICK,
        model_id="narrator",
        kind=kind,  # type: ignore[arg-type]
        scope="AGENT",
        agent_id=None,
        confidence=0.5,
        summary="Narrator planuje zadanie.",
        payload=payload,
    )


def _task_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "title": "Przygotuj wieczerzę w karczmie",
        "assignee": "kael",
        "priority": 5,
        "due_tick": TICK + 5,
    }
    payload.update(overrides)
    return payload


# --------------------------------------------------------------------------- T1 mapping


def test_task_creation_maps_to_create_task_with_exact_params() -> None:
    actions = validated_actions_for(
        _proposal(_task_payload()), ctx=_ctx(), agent_key="kael", open_tasks=()
    )
    assert actions == (
        ValidatedAction(
            kind="create_task",
            params={
                "task_key": f"narrator:{TICK}:kael",
                "assignee": "kael",
                "title": "Przygotuj wieczerzę w karczmie",
                "priority": 5,
                "due_tick": TICK + 5,
                "created_by": NARRATOR_CREATED_BY,
                "source": "system",
            },
        ),
    )
    assert actions[0].params["created_by"] == "narrator"


def test_task_creation_accepts_agent_handle_and_normalises_to_key() -> None:
    actions = validated_actions_for(
        _proposal(_task_payload(assignee="a:barris")), ctx=_ctx(), agent_key="kael"
    )
    params = actions[0].params
    assert params["assignee"] == "barris"
    assert params["task_key"] == f"narrator:{TICK}:barris"


@pytest.mark.parametrize("field", ["title", "assignee", "priority", "due_tick"])
def test_missing_or_none_task_creation_field_is_refused(field: str) -> None:
    for bad in ("__missing__", None):
        payload = _task_payload()
        if bad == "__missing__":
            del payload[field]
        else:
            payload[field] = bad
        with pytest.raises(TurnRejected) as exc:
            validated_actions_for(_proposal(payload), ctx=_ctx(), agent_key="kael")
        assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize("bad_title", ["", "   ", 123, ["x"], "x" * 81])
def test_invalid_task_title_is_refused_typed(bad_title: Any) -> None:
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal(_task_payload(title=bad_title)), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


def test_max_length_title_is_accepted() -> None:
    actions = validated_actions_for(
        _proposal(_task_payload(title="x" * 80)), ctx=_ctx(), agent_key="kael"
    )
    assert actions[0].params["title"] == "x" * 80


@pytest.mark.parametrize("bad_assignee", ["", 123, ["kael"], True])
def test_invalid_assignee_type_is_refused_typed(bad_assignee: Any) -> None:
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal(_task_payload(assignee=bad_assignee)), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize("unknown_assignee", ["ghost", "f_1"])
def test_unknown_or_non_agent_assignee_is_refused_typed(unknown_assignee: str) -> None:
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal(_task_payload(assignee=unknown_assignee)), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_REF_UNKNOWN_AGENT


def test_missing_context_treats_assignee_as_unknown() -> None:
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(_proposal(_task_payload()), ctx=None, agent_key="kael")
    assert exc.value.code is ErrorCode.E_REF_UNKNOWN_AGENT


@pytest.mark.parametrize("bad_priority", [-1, 11, True, False, 1.5, "5", None])
def test_invalid_priority_is_refused_typed(bad_priority: Any) -> None:
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal(_task_payload(priority=bad_priority)), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code in {ErrorCode.E_SCHEMA_TYPE, ErrorCode.E_SCHEMA_MISSING_FIELD}


@pytest.mark.parametrize("priority", [0, 10])
def test_priority_bounds_are_inclusive(priority: int) -> None:
    actions = validated_actions_for(
        _proposal(_task_payload(priority=priority)), ctx=_ctx(), agent_key="kael"
    )
    assert actions[0].params["priority"] == priority


@pytest.mark.parametrize(
    "bad_due",
    [TICK, TICK - 1, TICK + 21, True, "10", 10.5, None],
)
def test_due_tick_must_be_in_bounded_horizon(bad_due: Any) -> None:
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal(_task_payload(due_tick=bad_due)), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code in {ErrorCode.E_SCHEMA_TYPE, ErrorCode.E_SCHEMA_MISSING_FIELD}


@pytest.mark.parametrize("due", [TICK + 1, TICK + 20])
def test_due_tick_horizon_bounds_are_inclusive(due: int) -> None:
    actions = validated_actions_for(
        _proposal(_task_payload(due_tick=due)), ctx=_ctx(), agent_key="kael"
    )
    assert actions[0].params["due_tick"] == due


def test_global_event_stays_refused_and_hint_is_truthful() -> None:
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(_proposal({}, kind="GLOBAL_EVENT"), ctx=_ctx(), agent_key="kael")
    assert exc.value.code is ErrorCode.E_UNSUPPORTED_KIND
    assert '"kind":"REFLECTION|RELATIONSHIP_DELTA|TASK_CREATION"' in S2_CONTRACT_HINT
    assert "GLOBAL_EVENT" not in S2_CONTRACT_HINT


# --------------------------------------------------------------------------- T1 cap + query


def test_open_narrator_task_counts_against_the_cap() -> None:
    open_tasks = [
        {"key": "narrator:9:kael", "status": "open", "created_by": "narrator"},
    ]
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal(_task_payload()), ctx=_ctx(), agent_key="kael", open_tasks=open_tasks
        )
    assert exc.value.code is ErrorCode.E_TASK_CAP_EXCEEDED
    assert NARRATOR_MAX_OPEN == 1


@pytest.mark.parametrize(
    "row",
    [
        {"key": "daily:1:kael:0", "status": "open", "created_by": "planner"},
        {"key": "t_seed_debt", "status": "open", "created_by": "world_init"},
        {"key": "narrator:8:kael", "status": "done", "created_by": "narrator"},
        {"key": "narrator:8:kael", "status": "failed", "created_by": "narrator"},
    ],
)
def test_non_open_planner_seeded_or_terminal_tasks_do_not_count(
    row: dict[str, Any],
) -> None:
    actions = validated_actions_for(
        _proposal(_task_payload()), ctx=_ctx(), agent_key="kael", open_tasks=[row]
    )
    assert actions[0].kind == "create_task"


def test_cap_uses_stored_created_by_not_the_key_prefix() -> None:
    assert is_open_narrator_task(
        {"key": "daily:1:kael:0", "status": "open", "created_by": "narrator"}
    )
    assert not is_open_planner_task(
        {"key": "daily:1:kael:0", "status": "open", "created_by": "narrator"}
    )
    assert is_open_planner_task({"key": "custom:1:kael", "status": "open", "created_by": "planner"})


def test_tasks_cypher_returns_created_by() -> None:
    query = read_query("tasks")
    assert ".created_by" in query


# --------------------------------------------------------------------------- T1 run / stage


class _Repo:
    def __init__(self, *, rows: list[dict[str, Any]] | None = None, fail: bool = False) -> None:
        self.rows = list(rows or [])
        self.fail = fail
        self.open_tasks_calls: list[tuple[str, dict[str, Any]]] = []

    async def ego_subgraph(self, *a: Any, **k: Any) -> GraphContext:
        return _ctx()

    async def open_tasks(self, agent_key: str, **kwargs: Any) -> list[dict[str, Any]]:
        self.open_tasks_calls.append((agent_key, dict(kwargs)))
        if self.fail:
            raise RuntimeError("task read failed")
        return [dict(row) for row in self.rows]


class _RecordingGate:
    def __init__(self, *, replayed: bool = False) -> None:
        self.replayed = replayed
        self.calls: list[dict[str, Any]] = []

    async def commit_turn(self, ctx: Any, decision: Any, **kw: Any) -> TurnResult:
        self.calls.append({"ctx": ctx, "decision": decision, **kw})
        return TurnResult(
            outcome=SimpleNamespace(
                replayed=self.replayed,
                turn_id="s2-turn",
                graph_version_after=8,
                events_created=0 if self.replayed else 1,
            ),
            attempts=1,
        )


def _synth(
    repo: _Repo, gate: Any, responses: list[str], *, every_n_ticks: int = 1
) -> MemorySynthesizer:
    return MemorySynthesizer(
        repository=repo,  # type: ignore[arg-type]
        gatekeeper=gate,
        inference=MockInference(responses),
        session_id="s",
        every_n_ticks=every_n_ticks,
    )


async def test_run_stages_task_creation_and_commit_staged_writes_it() -> None:
    repo = _Repo()
    gate = _RecordingGate()
    raw = json.dumps({"kind": "TASK_CREATION", "summary": "Plan", "payload": _task_payload()})
    synth = _synth(repo, gate, [raw])
    staged = await synth.run(TICK, agent_key="kael")
    assert staged is not None and staged.kind == "TASK_CREATION"
    assert gate.calls == []
    assert repo.open_tasks_calls == [
        ("kael", {"statuses": ("open", "in_progress", "blocked"), "limit": 200})
    ]
    committed = await synth.commit_staged()
    assert committed is not None
    assert len(gate.calls) == 1
    call = gate.calls[0]
    assert call["strict_graph_version"] is False
    assert call["turn_namespace"] == S2_TURN_NAMESPACE
    assert call["lease_owner"] == S2_LEASE_OWNER
    assert call["actions"][0].kind == "create_task"
    assert call["actions"][0].params["task_key"] == f"narrator:{TICK}:kael"
    assert call["actions"][0].params["created_by"] == "narrator"


async def test_run_refuses_task_creation_when_assignee_has_open_narrator_task() -> None:
    repo = _Repo(rows=[{"key": "narrator:1:kael", "status": "open", "created_by": "narrator"}])
    gate = _RecordingGate()
    raw = json.dumps({"kind": "TASK_CREATION", "summary": "Plan", "payload": _task_payload()})
    synth = _synth(repo, gate, [raw])
    assert await synth.run(TICK, agent_key="kael") is None
    assert synth.rejected == ["E_TASK_CAP_EXCEEDED"]
    assert gate.calls == []
    assert not synth.has_staged


async def test_task_read_failure_is_a_typed_refusal_not_a_cap_bypass() -> None:
    repo = _Repo(fail=True)
    gate = _RecordingGate()
    raw = json.dumps({"kind": "TASK_CREATION", "summary": "Plan", "payload": _task_payload()})
    synth = _synth(repo, gate, [raw])
    assert await synth.run(TICK, agent_key="kael") is None
    assert synth.rejected == ["E_COMMIT_REJECTED"]
    assert gate.calls == []
    assert not synth.has_staged


# --------------------------------------------------------------------------- T2 barrier unit


class _FakeTurnRunner:
    def __init__(self, order: list[str]) -> None:
        self.order = order
        self.gatekeeper: Any = None

    async def run(self, agent_id: str, tick_id: int, *, observations: Any = ()) -> Any:
        self.order.append(f"turn:{agent_id}")
        report = SimpleNamespace(agent_id=agent_id, degraded=False, errors=())
        return SimpleNamespace(report=report, command=None)


class _FakeWriter:
    async def seal_tick(self, tick: int) -> None:
        return None


async def test_barrier_commits_before_the_turn_and_counts_skips(tmp_path: Path) -> None:
    repo = _Repo()
    gate = _RecordingGate()
    raw = json.dumps(
        {
            "kind": "TASK_CREATION",
            "summary": "Plan",
            "payload": _task_payload(),
        }
    )
    synth = _synth(repo, gate, [raw], every_n_ticks=100)
    order: list[str] = []
    runner = _FakeTurnRunner(order)
    trace = TraceWriter(tmp_path / "d47-barrier.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=["kael"],
        scheduler=ActivationScheduler(default_state=CognitiveState.ASLEEP),
        session_id="s",
        repository=None,
        writer=_FakeWriter(),
        turn_runner=runner,
        synthesizer=synth,
    )
    try:
        # No stage at tick 1's barrier: counted as a barrier skip (+ cadence skip at tick 1).
        report1 = await engine.run_tick(1)
        assert report1.system2_committed == 0
        assert synth.barrier_skipped == 1
        assert report1.system2_skipped == synth.skipped + 1

        # Stage at tick 1; tick 2's barrier commits it before the (empty) turn loop.
        staged = await synth.run(1, agent_key="kael")
        assert staged is not None
        assert gate.calls == []
        report2 = await engine.run_tick(2)
    finally:
        trace.close()

    assert gate.calls and len(gate.calls) == 1
    assert report2.system2_committed == 1
    assert report2.system2_last_committed is not None
    assert "kind=TASK_CREATION" in report2.system2_last_committed
    # The barrier commit did not wait for, or interleave with, the turn loop.
    assert order == []
    assert synth.committed[0].kind == "TASK_CREATION"


async def test_unfinished_s2_is_skipped_at_the_barrier_and_committed_later(tmp_path: Path) -> None:
    import asyncio

    from socius_engine.inference import InferenceOutcome

    class _Held:
        def __init__(self, content: str) -> None:
            self.content = content
            self.started = asyncio.Event()
            self.release = asyncio.Event()

        async def generate(self, *a: Any, **k: Any) -> InferenceOutcome:
            self.started.set()
            await self.release.wait()
            return InferenceOutcome(content=self.content, attempts=1)

    repo = _Repo()
    gate = _RecordingGate()
    held = _Held(json.dumps({"kind": "REFLECTION", "summary": "refleksja", "scope": "AGENT"}))
    synth = MemorySynthesizer(
        repository=repo,  # type: ignore[arg-type]
        gatekeeper=gate,
        inference=held,  # type: ignore[arg-type]
        session_id="s",
        every_n_ticks=1,
    )
    trace = TraceWriter(tmp_path / "d47-held.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=["kael"],
        scheduler=ActivationScheduler(default_state=CognitiveState.ASLEEP),
        session_id="s",
        repository=None,
        writer=_FakeWriter(),
        synthesizer=synth,
    )
    try:
        await engine.run_tick(0)
        for _ in range(100):
            if held.started.is_set():
                break
            await asyncio.sleep(0.001)
        assert held.started.is_set()
        report1 = await engine.run_tick(1)
        assert report1.system2_committed == 0
        assert gate.calls == []
        held.release.set()
        for _ in range(100):
            if synth.has_staged:
                break
            await asyncio.sleep(0.001)
        assert synth.has_staged
        report2 = await engine.run_tick(2)
    finally:
        trace.close()

    assert report2.system2_committed == 1
    assert len(gate.calls) == 1

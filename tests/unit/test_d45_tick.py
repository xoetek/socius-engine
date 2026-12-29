"""D45 unit tests: needs flow through tick_engine commands, defaults and activation signals."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.domain import (
    ActivationPlan,
    AgentTurnReport,
    BeginTask,
    CognitiveState,
    CompleteTask,
    DispatchCommand,
    SpeakTo,
)
from socius_engine.domain.character import character_needs_tick
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.orchestrator.activation import ActivationScheduler, AgentSignals
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

AGENTS = ("marta", "kael", "barris")


class _FakeRepo:
    def __init__(self, agents: Mapping[str, Mapping[str, Any]], *, graph_version: int = 7) -> None:
        self.agents = {key: dict(props) for key, props in agents.items()}
        self.graph_version = graph_version

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return [
            {
                "agent": key,
                "last_think_tick": 0,
                "next_think_tick": 0,
                "task_due_in": None,
                "mood_delta": 0.0,
                "co_located": 0,
                "social": self.agents[key].get("social"),
                "purpose": self.agents[key].get("purpose"),
            }
            for key in sorted(self.agents)
        ]

    async def world_state(self) -> dict[str, Any]:
        return {"tick": 0, "graph_version": self.graph_version, "seed": 1337}

    async def agent_core(self, agent_key: str, *, neighbour_cap: int = 16) -> dict[str, Any]:
        props = self.agents.get(agent_key)
        return {
            "agent": dict(props) if props is not None else None,
            "location": None,
            "neighbours": [],
        }


class _RowsRepo:
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self.rows = rows

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return self.rows


class _PlanScheduler(ActivationScheduler):
    def __init__(self, active: Sequence[str], deferred: Sequence[str]) -> None:
        super().__init__()
        self._active = tuple(active)
        self._deferred = tuple(deferred)

    def activate(
        self,
        agents: Sequence[str],
        states: Mapping[str, CognitiveState] | None,
        events: Sequence[Any],
        tick: int,
        signals: Mapping[str, AgentSignals] | None = None,
    ) -> ActivationPlan:
        state = {
            agent: (CognitiveState.ACTIVE if agent in self._active else CognitiveState.ASLEEP)
            for agent in agents
        }
        return ActivationPlan(
            state=state,
            active=self._active,
            deferred=self._deferred,
            stats={},
            reasons={},
        )


@dataclass
class _CharCall:
    ctx: Any
    decision: Any
    kwargs: dict[str, Any]


class _SpyGatekeeper:
    def __init__(self) -> None:
        self.calls: list[_CharCall] = []

    async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
        self.calls.append(_CharCall(ctx=ctx, decision=decision, kwargs=dict(kwargs)))
        return SimpleNamespace(
            outcome=SimpleNamespace(
                replayed=False,
                turn_id="char-turn",
                graph_version_after=int(ctx.graph_version) + 1,
            )
        )


class _FakeWriter:
    async def seal_tick(self, tick: int) -> None:
        return None


class _FakeTurnRunner:
    def __init__(
        self,
        gatekeeper: Any,
        commands: Mapping[str, DispatchCommand] | None = None,
    ) -> None:
        self.gatekeeper = gatekeeper
        self.commands = dict(commands or {})

    async def run(
        self,
        agent_id: str,
        tick_id: int,
        *,
        observations: Sequence[Any] = (),
    ) -> Any:
        report = AgentTurnReport(agent_id=agent_id, attempts=1, degraded=False, action_type="WAIT")
        return SimpleNamespace(report=report, command=self.commands.get(agent_id))


def _command(agent_id: str, action: Any, *, tick: int = 0) -> DispatchCommand:
    decision_id = uuid4()
    return DispatchCommand(
        command_id=uuid4(),
        tick_id=tick,
        session_id="session",
        agent_id=agent_id,
        decision_id=decision_id,
        action=action,
        commit_tx_id="tx",
        graph_version=0,
        issued_at=datetime.now(UTC),
        idempotency_key=hashlib.sha256(str(decision_id).encode()).hexdigest(),
    )


def _engine(
    tmp_path: Any,
    *,
    repo: Any,
    gatekeeper: _SpyGatekeeper,
    scheduler: ActivationScheduler,
    writer: Any,
    commands: Mapping[str, DispatchCommand] | None = None,
) -> TickEngine:
    runner = _FakeTurnRunner(gatekeeper, commands)
    return TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "trace.jsonl"),
        session_seed=42,
        agents=list(AGENTS),
        scheduler=scheduler,
        repository=repo,
        writer=writer,
        session_id="session",
        turn_runner=runner,
    )


def _params_by_agent(gatekeeper: _SpyGatekeeper) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for call in gatekeeper.calls:
        actions = call.kwargs["actions"]
        assert len(actions) == 1
        assert actions[0].kind == "character_tick"
        out[call.decision.agent_id] = dict(actions[0].params)
    return out


def _initial_agents() -> dict[str, dict[str, Any]]:
    return {
        "kael": {
            "mood": 0.6,
            "energy": 0.8,
            "social": 0.6,
            "purpose": 0.4,
            "version": 3,
            "updated_tick": 2,
        },
        "barris": {
            "mood": -0.2,
            "energy": 0.55,
            "social": 0.5,
            "purpose": 0.5,
            "version": 5,
            "updated_tick": 4,
        },
        "marta": {
            "mood": 0.4,
            "energy": 0.9,
            "social": 0.8,
            "purpose": 0.2,
            "version": 2,
            "updated_tick": 1,
        },
    }


async def test_speak_to_updates_social_once_and_keeps_d39_mood_flags(tmp_path: Any) -> None:
    initial = _initial_agents()
    gatekeeper = _SpyGatekeeper()
    engine = _engine(
        tmp_path,
        repo=_FakeRepo(initial),
        gatekeeper=gatekeeper,
        scheduler=_PlanScheduler(active=("kael",), deferred=("barris", "marta")),
        writer=_FakeWriter(),
        commands={
            "kael": _command(
                "kael",
                SpeakTo(
                    type="SPEAK_TO",
                    target_agent_id="a:marta",
                    dialogue="hej",
                    rationale="test",
                ),
            )
        },
    )
    try:
        await engine.run_tick(0)
    finally:
        engine.trace.close()

    params = _params_by_agent(gatekeeper)
    assert [c.decision.agent_id for c in gatekeeper.calls] == ["barris", "kael", "marta"]
    assert engine.character_errors == []

    expected = {
        "kael": character_needs_tick(
            0.6,
            0.8,
            0.6,
            0.4,
            was_active=True,
            spoke_target_of_agent=False,
            completed_task_by_agent=False,
            spoke_involved=True,
            began_task=False,
            completed_task=False,
            is_night=True,
        ),
        "barris": character_needs_tick(
            -0.2,
            0.55,
            0.5,
            0.5,
            was_active=False,
            spoke_target_of_agent=False,
            completed_task_by_agent=False,
            spoke_involved=False,
            began_task=False,
            completed_task=False,
            is_night=True,
        ),
        "marta": character_needs_tick(
            0.4,
            0.9,
            0.8,
            0.2,
            was_active=False,
            spoke_target_of_agent=True,
            completed_task_by_agent=False,
            spoke_involved=True,
            began_task=False,
            completed_task=False,
            is_night=True,
        ),
    }
    for agent, (mood, energy, delta, social, purpose) in expected.items():
        assert params[agent] == {
            "mood": mood,
            "energy": energy,
            "mood_delta": delta,
            "social": social,
            "purpose": purpose,
        }

    # Speaker and named target both gain +0.20 social (once); non-participants only decay.
    assert params["kael"]["social"] == pytest.approx(0.77)
    assert params["marta"]["social"] == pytest.approx(0.97)
    assert params["barris"]["social"] == pytest.approx(0.47)
    assert params["kael"]["purpose"] == pytest.approx(0.38)
    assert params["marta"]["purpose"] == pytest.approx(0.18)
    assert params["barris"]["purpose"] == pytest.approx(0.48)
    # D39 mood flags: speaker without being target gets no mood bonus; target gets both.
    assert params["kael"]["mood"] == pytest.approx(0.57)
    assert params["kael"]["mood_delta"] == pytest.approx(-0.03)
    assert params["marta"]["mood"] == pytest.approx(0.53)
    assert params["marta"]["mood_delta"] == pytest.approx(0.13)


async def test_self_speak_grants_social_bonus_only_once(tmp_path: Any) -> None:
    initial = _initial_agents()
    gatekeeper = _SpyGatekeeper()
    engine = _engine(
        tmp_path,
        repo=_FakeRepo(initial),
        gatekeeper=gatekeeper,
        scheduler=_PlanScheduler(active=("kael",), deferred=("barris", "marta")),
        writer=_FakeWriter(),
        commands={
            "kael": _command(
                "kael",
                SpeakTo(
                    type="SPEAK_TO",
                    target_agent_id="a:kael",
                    dialogue="do siebie",
                    rationale="test",
                ),
            )
        },
    )
    try:
        await engine.run_tick(0)
    finally:
        engine.trace.close()

    params = _params_by_agent(gatekeeper)
    # 0.6 - 0.03 + 0.20 = 0.77, never +0.40.
    assert params["kael"]["social"] == pytest.approx(0.77)
    assert params["kael"]["purpose"] == pytest.approx(0.38)


async def test_begin_and_complete_tasks_update_purpose(tmp_path: Any) -> None:
    initial = {
        key: {"mood": props["mood"], "energy": props["energy"], "version": 2, "updated_tick": 0}
        for key, props in _initial_agents().items()
    }
    gatekeeper = _SpyGatekeeper()
    engine = _engine(
        tmp_path,
        repo=_FakeRepo(initial),
        gatekeeper=gatekeeper,
        scheduler=_PlanScheduler(active=("kael", "barris"), deferred=("marta",)),
        writer=_FakeWriter(),
        commands={
            "kael": _command(
                "kael", BeginTask(type="BEGIN_TASK", task_id="t:x", rationale="start")
            ),
            "barris": _command(
                "barris",
                CompleteTask(
                    type="COMPLETE_TASK", task_id="t:x", outcome="SUCCESS", rationale="end"
                ),
            ),
        },
    )
    try:
        await engine.run_tick(0)
    finally:
        engine.trace.close()

    params = _params_by_agent(gatekeeper)
    # Missing social/purpose default to 0.5; BEGIN_TASK +0.15, COMPLETE_TASK +0.30.
    assert params["kael"]["purpose"] == pytest.approx(0.63)
    assert params["barris"]["purpose"] == pytest.approx(0.78)
    assert params["marta"]["purpose"] == pytest.approx(0.48)
    for agent in AGENTS:
        assert params[agent]["social"] == pytest.approx(0.47)
        assert set(params[agent]) == {"mood", "energy", "mood_delta", "social", "purpose"}
    # D39 mood flag stays: BEGIN_TASK has no mood bonus, COMPLETE_TASK does.
    assert params["kael"]["mood"] == pytest.approx(0.57)
    assert params["barris"]["mood"] == pytest.approx(-0.04)
    assert params["barris"]["mood_delta"] == pytest.approx(0.16)


async def test_begin_and_complete_same_tick_combine_to_045_purpose(tmp_path: Any) -> None:
    initial = {
        key: {"mood": props["mood"], "energy": props["energy"], "version": 2, "updated_tick": 0}
        for key, props in _initial_agents().items()
    }
    gatekeeper = _SpyGatekeeper()
    engine = _engine(
        tmp_path,
        repo=_FakeRepo(initial),
        gatekeeper=gatekeeper,
        scheduler=_PlanScheduler(active=("kael",), deferred=("barris", "marta")),
        writer=_FakeWriter(),
    )
    plan = _PlanScheduler(active=("kael",), deferred=("barris", "marta")).activate(
        list(AGENTS), None, (), 0, signals={}
    )
    commands = [
        _command("kael", BeginTask(type="BEGIN_TASK", task_id="t:x", rationale="start")),
        _command(
            "kael",
            CompleteTask(type="COMPLETE_TASK", task_id="t:x", outcome="SUCCESS", rationale="end"),
        ),
    ]
    try:
        await engine._character_updates(0, plan, commands)
    finally:
        engine.trace.close()

    params = _params_by_agent(gatekeeper)
    # 0.5 - 0.02 + 0.15 + 0.30 = 0.93.
    assert params["kael"]["purpose"] == pytest.approx(0.93)
    assert params["kael"]["social"] == pytest.approx(0.47)
    assert len(gatekeeper.calls) == 3


async def test_missing_needs_default_to_050_and_are_written(tmp_path: Any) -> None:
    initial = {
        "kael": {"mood": 0.6, "energy": 0.8, "version": 3, "updated_tick": 2},
        "barris": {"mood": -0.2, "energy": 0.55, "version": 5, "updated_tick": 4},
        "marta": {"mood": 0.4, "energy": 0.9, "version": 2, "updated_tick": 1},
    }
    assert all("social" not in props and "purpose" not in props for props in initial.values())
    gatekeeper = _SpyGatekeeper()
    engine = _engine(
        tmp_path,
        repo=_FakeRepo(initial),
        gatekeeper=gatekeeper,
        scheduler=_PlanScheduler(active=("kael",), deferred=("barris", "marta")),
        writer=_FakeWriter(),
        commands={
            "kael": _command(
                "kael",
                SpeakTo(
                    type="SPEAK_TO",
                    target_agent_id="a:barris",
                    dialogue="hej",
                    rationale="test",
                ),
            )
        },
    )
    try:
        await engine.run_tick(0)
    finally:
        engine.trace.close()

    params = _params_by_agent(gatekeeper)
    assert params["kael"]["social"] == pytest.approx(0.67)
    assert params["barris"]["social"] == pytest.approx(0.67)
    assert params["marta"]["social"] == pytest.approx(0.47)
    for agent in AGENTS:
        assert params[agent]["purpose"] == pytest.approx(0.48)
        assert "social" in params[agent] and "purpose" in params[agent]


async def test_zero_needs_are_preserved_not_defaulted(tmp_path: Any) -> None:
    initial = {
        "kael": {
            "mood": 0.6,
            "energy": 0.8,
            "social": 0.0,
            "purpose": 0.0,
            "version": 3,
            "updated_tick": 2,
        },
        "barris": {"mood": -0.2, "energy": 0.55, "version": 5, "updated_tick": 4},
        "marta": {"mood": 0.4, "energy": 0.9, "version": 2, "updated_tick": 1},
    }
    gatekeeper = _SpyGatekeeper()
    engine = _engine(
        tmp_path,
        repo=_FakeRepo(initial),
        gatekeeper=gatekeeper,
        scheduler=_PlanScheduler(active=("kael",), deferred=("barris", "marta")),
        writer=_FakeWriter(),
    )
    try:
        await engine.run_tick(0)
    finally:
        engine.trace.close()

    params = _params_by_agent(gatekeeper)
    assert params["kael"]["social"] == 0.0
    assert params["kael"]["purpose"] == 0.0


async def test_signals_map_needs_default_and_preserve_zero(tmp_path: Any) -> None:
    rows = [
        {
            "agent": "a1",
            "last_think_tick": 0,
            "next_think_tick": 0,
            "task_due_in": None,
            "mood_delta": 0.0,
            "co_located": 0,
        },
        {
            "agent": "a2",
            "last_think_tick": 0,
            "next_think_tick": 0,
            "task_due_in": None,
            "mood_delta": 0.0,
            "co_located": 0,
            "social": None,
            "purpose": None,
        },
        {
            "agent": "a3",
            "last_think_tick": 0,
            "next_think_tick": 0,
            "task_due_in": None,
            "mood_delta": 0.0,
            "co_located": 0,
            "social": 0.0,
            "purpose": 0.0,
        },
        {
            "agent": "a4",
            "last_think_tick": 0,
            "next_think_tick": 0,
            "task_due_in": None,
            "mood_delta": 0.0,
            "co_located": 0,
            "social": 0.27,
            "purpose": 0.81,
        },
    ]
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "trace.jsonl"),
        session_seed=42,
        agents=["a1", "a2", "a3", "a4"],
        repository=_RowsRepo(rows),
    )
    try:
        signals = await engine._signals(0)
    finally:
        engine.trace.close()

    assert signals is not None
    assert engine.signal_errors == []
    assert signals["a1"].social == 0.5 and signals["a1"].purpose == 0.5
    assert signals["a2"].social == 0.5 and signals["a2"].purpose == 0.5
    assert signals["a3"].social == 0.0 and signals["a3"].purpose == 0.0
    assert signals["a4"].social == 0.27 and signals["a4"].purpose == 0.81

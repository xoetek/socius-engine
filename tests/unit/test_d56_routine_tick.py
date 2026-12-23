"""D56-T1/D56-D2: deterministic off-stage routine records from TickEngine + D56-D5 wiring.

Pure unit tests (no Neo4j): NullAdapter, a tmp trace, controlled schedulers and lightweight
repository/gatekeeper fakes.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import socius_engine.api.engine as api_engine
from socius_engine.config import Settings
from socius_engine.domain import (
    ROUTINE_KINDS,
    ActivationPlan,
    AgentTurnReport,
    CognitiveState,
    RoutineRecord,
    routine_kind_for,
)
from socius_engine.orchestrator import ActivationScheduler, EventQueue, TickEngine
from socius_engine.orchestrator.activation import AgentSignals
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

AGENTS = ("marta", "kael", "barris")
SORTED_AGENTS = ("barris", "kael", "marta")


class _PlanScheduler(ActivationScheduler):
    """Fixed active/deferred split; deferred agents are recorded ASLEEP in the plan state."""

    def __init__(self, *, active: Sequence[str], deferred: Sequence[str]) -> None:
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
        del states, events, tick, signals
        active_set = set(self._active)
        state = {
            agent: (CognitiveState.ACTIVE if agent in active_set else CognitiveState.ASLEEP)
            for agent in agents
        }
        return ActivationPlan(
            state=state,
            active=self._active,
            deferred=self._deferred,
            stats={},
            reasons={},
        )


class _RaisingSignalsRepo:
    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        raise RuntimeError("signal boom")

    async def world_state(self) -> dict[str, Any]:
        return {"graph_version": 0}


class _SignalsRepo:
    def __init__(self, agents: Sequence[str]) -> None:
        self._agents = tuple(agents)

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return [
            {
                "agent": agent,
                "last_think_tick": 0,
                "next_think_tick": 0,
                "task_due_in": None,
                "mood_delta": 0.0,
                "co_located": 0,
                "social": 0.5,
                "purpose": 0.5,
            }
            for agent in self._agents
        ]

    async def world_state(self) -> dict[str, Any]:
        return {"graph_version": 0}


class _CharacterRepo:
    def __init__(self, agents: Mapping[str, Mapping[str, Any]], *, graph_version: int = 3):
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
        del neighbour_cap
        props = self.agents.get(agent_key)
        return {
            "agent": dict(props) if props is not None else None,
            "location": None,
            "neighbours": [],
        }


@dataclass
class _CommitCall:
    ctx: Any
    decision: Any
    kwargs: dict[str, Any]


class _SpyGatekeeper:
    def __init__(self) -> None:
        self.calls: list[_CommitCall] = []

    async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
        self.calls.append(_CommitCall(ctx=ctx, decision=decision, kwargs=dict(kwargs)))
        return SimpleNamespace(
            outcome=SimpleNamespace(
                replayed=False,
                turn_id="turn",
                graph_version_after=int(ctx.graph_version) + 1,
            )
        )


class _FakeTurnRunner:
    def __init__(self, gatekeeper: Any) -> None:
        self.gatekeeper = gatekeeper

    async def run(
        self,
        agent_id: str,
        tick_id: int,
        *,
        observations: Sequence[Any] = (),
    ) -> Any:
        del tick_id, observations
        report = AgentTurnReport(agent_id=agent_id, attempts=1, degraded=False, action_type="WAIT")
        return SimpleNamespace(report=report, command=None)


class _FakeWriter:
    async def seal_tick(self, tick: int) -> None:
        del tick


@pytest.fixture
def make_engine(tmp_path: Path) -> Iterator[Callable[..., TickEngine]]:
    created: list[TickEngine] = []
    counter = itertools.count()

    def make(**kwargs: Any) -> TickEngine:
        defaults: dict[str, Any] = {
            "adapter": NullAdapter(),
            "event_queue": EventQueue(),
            "trace": TraceWriter(tmp_path / f"trace-{next(counter)}.jsonl"),
            "session_seed": 42,
            "agents": list(AGENTS),
            "session_id": "d56",
            "enable_planner": False,
        }
        defaults.update(kwargs)
        engine = TickEngine(**defaults)
        created.append(engine)
        return engine

    yield make
    for engine in created:
        engine.trace.close()


def _expected_routine(seed: int, tick: int, agents: Sequence[str]) -> tuple[RoutineRecord, ...]:
    return tuple(
        RoutineRecord(
            tick_id=tick,
            agent_id=agent,
            routine_kind=routine_kind_for(seed, tick, agent),
        )
        for agent in sorted(agents)
    )


async def test_deferred_agents_emit_one_sorted_routine_record_each(
    make_engine: Callable[..., TickEngine],
) -> None:
    engine = make_engine(scheduler=ActivationScheduler(default_state=CognitiveState.ASLEEP))
    report = await engine.run_tick(0)

    assert report.agents == ()
    assert report.cognitive_active == 0
    assert report.deferred_turns == len(AGENTS)
    assert len(report.routine) == report.deferred_turns
    assert report.routine == _expected_routine(42, 0, AGENTS)
    assert [record.agent_id for record in report.routine] == list(SORTED_AGENTS)
    assert {record.tick_id for record in report.routine} == {0}
    assert all(record.routine_kind in ROUTINE_KINDS for record in report.routine)


async def test_active_agent_emits_no_routine_record(
    make_engine: Callable[..., TickEngine],
) -> None:
    scheduler = _PlanScheduler(active=("kael",), deferred=("marta", "barris"))
    engine = make_engine(scheduler=scheduler)
    report = await engine.run_tick(1)

    assert [agent.agent_id for agent in report.agents] == ["kael"]
    assert report.deferred_turns == 2
    assert [record.agent_id for record in report.routine] == ["barris", "marta"]
    assert "kael" not in {record.agent_id for record in report.routine}
    assert report.routine == _expected_routine(42, 1, ("barris", "marta"))


async def test_fail_closed_signal_read_error_emits_routine_for_all_deferred(
    make_engine: Callable[..., TickEngine],
) -> None:
    engine = make_engine(repository=_RaisingSignalsRepo())
    report = await engine.run_tick(0)

    assert report.agents == ()
    assert report.cognitive_active == 0
    assert report.deferred_turns == len(AGENTS)
    assert report.routine == _expected_routine(42, 0, AGENTS)
    assert engine.signal_errors
    assert any("signal boom" in err for err in engine.signal_errors)


async def test_same_seed_tick_and_agents_produce_identical_routine_and_digest(
    make_engine: Callable[..., TickEngine],
) -> None:
    scheduler = ActivationScheduler(default_state=CognitiveState.ASLEEP)
    first = make_engine(scheduler=scheduler, session_seed=42)
    second = make_engine(
        scheduler=ActivationScheduler(default_state=CognitiveState.ASLEEP), session_seed=42
    )
    report_a = await first.run_tick(4)
    report_b = await second.run_tick(4)

    assert report_a.routine == report_b.routine
    assert report_a.deterministic_digest() == report_b.deterministic_digest()


async def test_different_session_seed_changes_routine_kinds(
    make_engine: Callable[..., TickEngine],
) -> None:
    samples: dict[int, list[tuple[int, str, str]]] = {}
    for seed in (42, 43):
        engine = make_engine(
            scheduler=ActivationScheduler(default_state=CognitiveState.ASLEEP),
            session_seed=seed,
        )
        rows: list[tuple[int, str, str]] = []
        for tick in range(10):
            report = await engine.run_tick(tick)
            assert report.routine == _expected_routine(seed, tick, AGENTS)
            rows.extend(
                (record.tick_id, record.agent_id, record.routine_kind) for record in report.routine
            )
        samples[seed] = rows

    assert samples[42] != samples[43]
    assert {kind for _, _, kind in samples[42]} <= set(ROUTINE_KINDS)
    assert {kind for _, _, kind in samples[43]} <= set(ROUTINE_KINDS)


async def test_tampering_routine_record_changes_the_digest(
    make_engine: Callable[..., TickEngine],
) -> None:
    engine = make_engine(scheduler=ActivationScheduler(default_state=CognitiveState.ASLEEP))
    report = await engine.run_tick(0)
    baseline = report.deterministic_digest()

    record = report.routine[0]
    other_kind = next(kind for kind in ROUTINE_KINDS if kind != record.routine_kind)
    tampered = record.model_copy(update={"routine_kind": other_kind})
    with_tampered_kind = report.model_copy(update={"routine": (tampered, *report.routine[1:])})
    dropped = report.model_copy(update={"routine": ()})

    assert with_tampered_kind.deterministic_digest() != baseline
    assert dropped.deterministic_digest() != baseline
    assert with_tampered_kind.deterministic_digest() != dropped.deterministic_digest()


async def test_replay_reproduces_routine_records_and_digest(
    make_engine: Callable[..., TickEngine],
) -> None:
    live = make_engine(scheduler=ActivationScheduler(default_state=CognitiveState.ASLEEP))
    report_live = await live.run_tick(3)

    replayed = make_engine(scheduler=ActivationScheduler(default_state=CognitiveState.ASLEEP))
    report_replay = await replayed.run_tick(
        3,
        replay=True,
        recorded_external=(),
        recorded_decisions={},
    )

    assert report_replay.routine == report_live.routine
    assert report_replay.deterministic_digest() == report_live.deterministic_digest()


async def test_character_pass_commits_only_character_tick_actions(
    make_engine: Callable[..., TickEngine],
) -> None:
    initial = {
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
    gatekeeper = _SpyGatekeeper()
    engine = make_engine(
        scheduler=_PlanScheduler(active=("kael",), deferred=("barris", "marta")),
        repository=_CharacterRepo(initial),
        writer=_FakeWriter(),
        turn_runner=_FakeTurnRunner(gatekeeper),
    )
    report = await engine.run_tick(0)

    assert [record.agent_id for record in report.routine] == ["barris", "marta"]
    assert all(record.routine_kind in ROUTINE_KINDS for record in report.routine)
    assert engine.character_errors == []
    assert [call.decision.agent_id for call in gatekeeper.calls] == list(SORTED_AGENTS)
    kinds: set[str] = set()
    for call in gatekeeper.calls:
        actions = call.kwargs["actions"]
        assert len(actions) == 1
        kinds.add(actions[0].kind)
    # The only commits are the existing D39/D45 character_tick actions (one per agent); the
    # routine pass issues no graph write of its own.
    assert kinds == {"character_tick"}


async def test_character_writes_identical_with_and_without_routine_pass(
    make_engine: Callable[..., TickEngine],
) -> None:
    initial = {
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

    async def _writes_for(*, with_routine: bool) -> tuple[Any, list[dict[str, Any]]]:
        gatekeeper = _SpyGatekeeper()
        engine = make_engine(
            scheduler=_PlanScheduler(active=("kael",), deferred=("barris", "marta")),
            repository=_CharacterRepo(initial),
            writer=_FakeWriter(),
            turn_runner=_FakeTurnRunner(gatekeeper),
        )
        if not with_routine:
            engine._routine_records = lambda tick_id, plan: ()  # type: ignore[method-assign]
        report = await engine.run_tick(0)
        assert engine.character_errors == []
        writes = [
            {
                "agent_id": call.decision.agent_id,
                "actions": [action.model_dump(mode="json") for action in call.kwargs["actions"]],
            }
            for call in gatekeeper.calls
        ]
        return report, sorted(writes, key=lambda item: item["agent_id"])

    with_routine_report, with_routine_writes = await _writes_for(with_routine=True)
    without_routine_report, without_routine_writes = await _writes_for(with_routine=False)

    assert [record.agent_id for record in with_routine_report.routine] == ["barris", "marta"]
    assert without_routine_report.routine == ()
    assert with_routine_writes == without_routine_writes
    assert [item["agent_id"] for item in with_routine_writes] == list(SORTED_AGENTS)


async def test_routine_pass_needs_no_turn_runner_repository_or_writer(
    make_engine: Callable[..., TickEngine],
) -> None:
    engine = make_engine(
        scheduler=ActivationScheduler(default_state=CognitiveState.ASLEEP),
        repository=None,
        writer=None,
        turn_runner=None,
        inference=None,
    )
    report = await engine.run_tick(0)

    assert report.agents == ()
    assert report.commands == ()
    assert report.cognitive_active == 0
    assert report.routine == _expected_routine(42, 0, AGENTS)


async def test_cognitive_budget_caps_active_and_emits_routine_for_the_rest(
    make_engine: Callable[..., TickEngine],
) -> None:
    agents = tuple(f"agent-{index:02d}" for index in range(10))
    scheduler = ActivationScheduler(cognitive_budget=5)
    engine = make_engine(agents=agents, scheduler=scheduler, repository=_SignalsRepo(agents))
    report = await engine.run_tick(50)

    active_ids = [agent.agent_id for agent in report.agents]
    routine_ids = [record.agent_id for record in report.routine]
    assert len(active_ids) == 5
    assert report.cognitive_active == 5
    assert len(routine_ids) == 5
    assert report.deferred_turns == 5
    assert set(active_ids).isdisjoint(routine_ids)
    assert set(active_ids) | set(routine_ids) == set(agents)
    assert routine_ids == sorted(routine_ids)


class _FakeRoles:
    def __init__(self) -> None:
        self.reader = SimpleNamespace(driver=object())
        self.writer = SimpleNamespace(driver=object())

    async def __aenter__(self) -> _FakeRoles:
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None

    async def close(self) -> None:
        return None


async def test_create_engine_wires_settings_cognitive_budget_into_scheduler(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(api_engine, "open_role_connections", lambda *a, **k: _FakeRoles())
    monkeypatch.setattr(api_engine, "GraphRepository", lambda *a, **k: SimpleNamespace())
    monkeypatch.setattr(api_engine, "Writer", lambda *a, **k: SimpleNamespace())

    engine = await api_engine.create_engine(
        settings=Settings(cognitive_budget=7, batch_size=1),
        adapter="null",
        mock=True,
        trace_path=tmp_path / "api-trace.jsonl",
    )
    try:
        assert engine._tick_engine.scheduler.cognitive_budget == 7
    finally:
        await engine.close()


def test_cognitive_budget_default_is_8() -> None:
    # D75-D1: the per-tick active cap moved 160 -> 8 (160 never bit at 20 agents).
    assert Settings.model_fields["cognitive_budget"].default == 8

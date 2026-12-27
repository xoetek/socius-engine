"""D36-T5/T6: fail-closed signals, real activation state, and stimulus reaching the prompt."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

from socius_engine.domain import (
    ActivationPlan,
    AgentTurnReport,
    CognitiveState,
    ObservationEvent,
)
from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.inference import MockInference
from socius_engine.orchestrator import (
    ActivationScheduler,
    ContextBuilder,
    EventQueue,
    TickEngine,
    TurnRunner,
)
from socius_engine.orchestrator.activation import AgentSignals
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter


class _RowAdapter(NullAdapter):
    def __init__(self, rows: Sequence[Any]) -> None:
        super().__init__()
        self._rows = tuple(rows)

    async def drain_external_events(self, tick: int) -> Sequence[Mapping[str, Any]]:
        return self._rows  # type: ignore[return-value]


class _RaisingSignalsRepo:
    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        raise RuntimeError("signal boom")

    async def world_state(self) -> dict[str, Any]:
        return {"graph_version": 0}


class _SignalsRepo:
    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return [
            {
                "agent": "kael",
                "last_think_tick": 0,
                "next_think_tick": 0,
                "task_due_in": None,
                "mood_delta": 0.0,
                "co_located": 0,
            }
        ]

    async def world_state(self) -> dict[str, Any]:
        return {"graph_version": 0}


class _RecordingScheduler(ActivationScheduler):
    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.seen_states: list[dict[str, CognitiveState]] = []
        self.seen_events: list[tuple[ObservationEvent, ...]] = []

    def activate(
        self,
        agents: Sequence[str],
        states: Mapping[str, CognitiveState] | None,
        events: Sequence[ObservationEvent],
        tick: int,
        signals: Mapping[str, AgentSignals] | None = None,
    ) -> ActivationPlan:
        self.seen_states.append(dict(states or {}))
        self.seen_events.append(tuple(events))
        return super().activate(agents, states, events, tick, signals=signals)


class _RoutineScheduler(ActivationScheduler):
    def activate(
        self,
        agents: Sequence[str],
        states: Mapping[str, CognitiveState] | None,
        events: Sequence[ObservationEvent],
        tick: int,
        signals: Mapping[str, AgentSignals] | None = None,
    ) -> ActivationPlan:
        return ActivationPlan(
            state={"a": CognitiveState.ROUTINE},
            active=("a",),
            deferred=(),
            stats={"active": 1, "deferred": 0, "total": 1, "ratio_ppm": 1_000_000},
            reasons={"a": "routine_test"},
        )


def _engine(
    tmp_path: Any,
    *,
    agents: Sequence[str] = ("kael", "barris"),
    scheduler: ActivationScheduler | None = None,
    repository: object | None = None,
    adapter: NullAdapter | None = None,
    turn_runner: object | None = None,
) -> TickEngine:
    return TickEngine(
        adapter=adapter or NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "trace.jsonl"),
        session_seed=42,
        agents=list(agents),
        scheduler=scheduler,
        repository=repository,
        turn_runner=turn_runner,
        session_id="s",
    )


async def test_repository_none_keeps_harness_default_all_active(tmp_path):
    """D36-T5: no repository is the documented harness path -> default plan wakes all."""
    engine = _engine(tmp_path, agents=["kael", "barris"], repository=None)
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert report.cognitive_active == 2
    assert report.deferred_turns == 0
    assert {r.agent_id for r in report.agents} == {"kael", "barris"}
    assert all(r.cognitive_state is CognitiveState.ACTIVE for r in report.agents)


async def test_signal_read_error_fails_closed_to_zero_turns(tmp_path):
    """D36-T5: a raising activation_signals read produces an empty plan and records the error."""
    engine = _engine(tmp_path, repository=_RaisingSignalsRepo())
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert report.agents == ()
    assert report.cognitive_active == 0
    assert report.deferred_turns == 2
    assert engine.signal_errors
    assert any("signal boom" in err for err in engine.signal_errors)
    assert engine._states == {
        "kael": CognitiveState.ASLEEP,
        "barris": CognitiveState.ASLEEP,
    }


async def test_deferred_agent_is_asleep_and_wakes_at_silence_deadline(tmp_path):
    """D36-T6: deferred state is recorded ASLEEP and the anti-starvation deadline still wakes it."""
    scheduler = _RecordingScheduler(max_silence_ticks=3)
    engine = _engine(
        tmp_path,
        agents=["kael"],
        scheduler=scheduler,
        repository=_SignalsRepo(),
    )
    try:
        first = await engine.run_tick(0)
        assert first.cognitive_active == 0
        assert engine._states["kael"] is CognitiveState.ASLEEP

        deadline = scheduler.max_silence_ticks + scheduler._stagger("kael")
        for tick in range(1, deadline + 1):
            report = await engine.run_tick(tick)
            if tick == 1:
                # The scheduler sees the ASLEEP state persisted at tick 0.
                assert scheduler.seen_states[tick]["kael"] is CognitiveState.ASLEEP
            if tick < deadline:
                assert report.cognitive_active == 0
            else:
                assert report.cognitive_active == 1
        assert engine._states["kael"] is CognitiveState.ACTIVE
    finally:
        engine.trace.close()


async def test_routine_branch_is_reachable_through_run_tick(tmp_path):
    """D36-T6: an active agent carrying ROUTINE state reaches the _turn ROUTINE branch."""
    engine = _engine(
        tmp_path,
        agents=["a"],
        scheduler=_RoutineScheduler(),
        repository=None,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert len(report.agents) == 1
    assert report.agents[0].action_type == "ROUTINE"
    assert report.agents[0].cognitive_state is CognitiveState.ROUTINE


async def test_adapter_ingestion_carries_stimulus_and_targets_and_skips_malformed(tmp_path):
    """D36-T6: summary/targets/location reach the event; malformed rows do not abort the tick."""
    rows = [
        {
            "agent_id": "kael",
            "target_ids": "marta",
            "summary": "Sekretny sygnał dla Kaela",
            "location_id": "karczma",
        },
        {"agent_id": "kael", "target_ids": ["ghost", ""], "summary": "drugi"},
        {"agent_id": "", "summary": "brak aktora"},
        {"summary": "brak pola aktora"},
        None,
    ]
    scheduler = _RecordingScheduler(default_state=CognitiveState.ROUTINE)
    engine = _engine(
        tmp_path,
        agents=["kael", "marta", "barris"],
        scheduler=scheduler,
        repository=None,
        adapter=_RowAdapter(rows),
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    # actor kael and its target marta wake; uninvolved barris stays deferred.
    assert {r.agent_id for r in report.agents} == {"kael", "marta"}

    events = scheduler.seen_events[0]
    assert len(events) == 4  # None row skipped inside the per-row guard
    by_summary = {str(e.payload.get("summary")): e for e in events}
    first = by_summary["Sekretny sygnał dla Kaela"]
    assert first.actor_id == "kael"
    assert first.target_ids == ("marta",)
    assert first.location_id == "karczma"
    assert by_summary["drugi"].target_ids == ("ghost",)
    assert by_summary["brak aktora"].actor_id is None
    assert by_summary["brak pola aktora"].actor_id is None


async def test_tick_engine_passes_frozen_observations_to_serial_run(tmp_path):
    """D36-T6: TickEngine hands the tick's frozen events to TurnRunner.run."""

    class _SpyRunner:
        def __init__(self) -> None:
            self.calls: list[tuple[str, int, tuple[ObservationEvent, ...]]] = []

        async def run(
            self,
            agent_id: str,
            tick_id: int,
            *,
            observations: Sequence[ObservationEvent] = (),
        ) -> Any:
            self.calls.append((agent_id, tick_id, tuple(observations)))
            return SimpleNamespace(
                report=AgentTurnReport(
                    agent_id=agent_id, attempts=1, degraded=False, action_type="WAIT"
                ),
                command=None,
            )

    spy = _SpyRunner()
    adapter = _RowAdapter([{"agent_id": "kael", "summary": "Sekretny sygnał dla Kaela"}])
    engine = _engine(
        tmp_path,
        agents=["kael"],
        repository=None,
        adapter=adapter,
        turn_runner=spy,
    )
    try:
        await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert len(spy.calls) == 1
    agent_id, tick_id, observations = spy.calls[0]
    assert (agent_id, tick_id) == ("kael", 0)
    assert len(observations) == 1
    assert observations[0].payload.get("summary") == "Sekretny sygnał dla Kaela"


class _PrepRepo:
    async def open_tasks(self, agent_key: str) -> list[dict[str, Any]]:
        return []

    async def recent_events(self, agent_key: str, tick: int) -> list[dict[str, Any]]:
        return [
            {
                "key": "e_recent",
                "kind": "dialogue",
                "tick": tick,
                "actor_key": "kael",
                "target_key": "marta",
                "summary": "stara wiadomość",
            }
        ]


class _PrepRetriever:
    def __init__(self) -> None:
        self.repository = _PrepRepo()

    async def retrieve(self, agent_id: str, tick: int, **_kw: Any) -> GraphContext:
        return GraphContext(
            root_key=agent_id,
            tick=tick,
            depth=2,
            graph_version=0,
            nodes=(
                GraphNode(
                    key=agent_id,
                    label="Agent",
                    props={"name": agent_id, "visibility": "PUBLIC"},
                ),
            ),
            edges=(),
        )


async def test_observation_reaches_involved_agent_prompt_only():
    """D36-T6: a frozen observation summary reaches ZDARZENIA for involved agents only."""
    runner = TurnRunner(
        retriever=_PrepRetriever(),  # type: ignore[arg-type]
        inference=MockInference([]),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id="s",
    )
    obs = ObservationEvent(
        event_id=uuid4(),
        session_id="s",
        tick_id=0,
        occurred_at=datetime.now(UTC),
        kind="SYSTEM",
        source="adapter",
        actor_id="kael",
        payload={"summary": "Sekretny sygnał dla Kaela"},
    )
    kael = await runner.prepare("kael", 0, observations=[obs])
    kael_text = str(kael.messages[-1]["content"])
    assert "Sekretny sygnał dla Kaela" in kael_text
    assert "stara wiadomość" in kael_text
    assert 'ZDARZ t=0 a:kael (do wszystkich): "Sekretny sygnał dla Kaela"' in kael_text

    marta = await runner.prepare("marta", 0, observations=[obs])
    marta_text = str(marta.messages[-1]["content"])
    assert "Sekretny sygnał dla Kaela" not in marta_text
    assert "stara wiadomość" in marta_text

    targeted = ObservationEvent(
        event_id=uuid4(),
        session_id="s",
        tick_id=0,
        occurred_at=datetime.now(UTC),
        kind="SYSTEM",
        source="adapter",
        actor_id="kael",
        target_ids=("marta",),
        payload={"summary": "Sygnał do Marty"},
    )
    targeted_marta = await runner.prepare("marta", 0, observations=[targeted])
    assert "Sygnał do Marty" in str(targeted_marta.messages[-1]["content"])
    uninvolved = await runner.prepare("barris", 0, observations=[targeted])
    assert "Sygnał do Marty" not in str(uninvolved.messages[-1]["content"])


class _PromptRepo:
    async def open_tasks(self, agent_key: str) -> list[dict[str, Any]]:
        return []

    async def recent_events(self, agent_key: str, tick: int) -> list[dict[str, Any]]:
        return []

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return [
            {
                "agent": agent,
                "last_think_tick": 0,
                "next_think_tick": 0,
                "task_due_in": None,
                "mood_delta": 0.0,
                "co_located": 0,
            }
            for agent in ("kael", "marta", "barris")
        ]

    async def world_state(self) -> dict[str, Any]:
        return {"graph_version": 0}


class _PromptRetriever:
    def __init__(self, repo: _PromptRepo) -> None:
        self.repository = repo

    async def retrieve(self, agent_id: str, tick: int, **_kw: Any) -> GraphContext:
        return GraphContext(
            root_key=agent_id,
            tick=tick,
            depth=2,
            graph_version=0,
            nodes=(
                GraphNode(
                    key=agent_id,
                    label="Agent",
                    props={"name": agent_id, "visibility": "PUBLIC"},
                ),
            ),
            edges=(),
        )


class _PromptInference:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    async def generate(self, messages: Any, **_kw: Any) -> Any:
        from socius_engine.inference import InferenceOutcome

        self.prompts.append(str(messages[-1]["content"]))
        payload = {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": "s",
            "tick_id": 0,
            "agent_id": "kael",
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
            "rationale": "obserwuje",
        }
        return InferenceOutcome(content=__import__("json").dumps(payload), attempts=1)


class _PromptGate:
    async def commit_turn(self, ctx: Any, decision: Any, **_kw: Any) -> Any:
        return SimpleNamespace(
            outcome=SimpleNamespace(replayed=True, turn_id="t", graph_version_after=1)
        )


async def test_adapter_row_summary_reaches_woken_agent_prompt_not_uninvolved(tmp_path):
    """D36-T6: an adapter row with summary wakes its actor and reaches only that prompt."""
    from socius_engine.orchestrator import ActionExecutor

    repo = _PromptRepo()
    inference = _PromptInference()
    runner = TurnRunner(
        retriever=_PromptRetriever(repo),  # type: ignore[arg-type]
        inference=inference,  # type: ignore[arg-type]
        gatekeeper=_PromptGate(),  # type: ignore[arg-type]
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id="s",
    )
    adapter = _RowAdapter(
        [
            {"agent_id": "kael", "summary": "Sekretny sygnał dla Kaela"},
            {"agent_id": "marta", "summary": "Wiadomość dla Marty"},
            {"agent_id": "", "summary": "brak aktora"},
        ]
    )
    engine = _engine(
        tmp_path,
        agents=["kael", "marta", "barris"],
        repository=repo,
        adapter=adapter,
        turn_runner=runner,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert {r.agent_id for r in report.agents} == {"kael", "marta"}
    assert len(inference.prompts) == 2
    kael_prompt = next(p for p in inference.prompts if "AGENT a:kael" in p)
    marta_prompt = next(p for p in inference.prompts if "AGENT a:marta" in p)
    assert "Sekretny sygnał dla Kaela" in kael_prompt
    assert "Wiadomość dla Marty" not in kael_prompt
    assert "brak aktora" not in kael_prompt and "brak aktora" not in marta_prompt
    assert "Wiadomość dla Marty" in marta_prompt
    assert "Sekretny sygnał dla Kaela" not in marta_prompt

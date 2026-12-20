"""D46-T1 unit tests: committed SPEAK_TO stimulus construction (S1)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

from socius_engine.domain import (
    AgentTurnReport,
    DispatchCommand,
    SpeakTo,
    WaitAction,
)
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.simulation import NullAdapter, derive_seed
from socius_engine.telemetry import TraceWriter

SESSION = "d46:stimulus"
SPEAKER = "kael"
TARGET = "barris"
DIALOGUE = "Barris, oddaj dług przed zmrokiem. " + ("x" * 240)


class _Repo:
    def __init__(
        self,
        participants: list[str] | None = None,
        *,
        error: Exception | None = None,
    ) -> None:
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


class _Runner:
    """One deterministic command for the single active agent."""

    def __init__(self, action: SpeakTo | WaitAction, *, turn_id: str = "turn-kael") -> None:
        self.action = action
        self.turn_id = turn_id

    async def run(self, agent_id: str, tick_id: int, *, observations: Any = ()) -> Any:
        report = AgentTurnReport(
            agent_id=agent_id,
            attempts=1,
            degraded=False,
            action_type=self.action.type,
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


def _speak(dialogue: str = DIALOGUE) -> SpeakTo:
    return SpeakTo(
        type="SPEAK_TO",
        target_agent_id=f"a:{TARGET}",
        dialogue=dialogue,
        rationale="mówię",
    )


def _engine(
    tmp_path: Path,
    repo: _Repo | None,
    runner: _Runner,
    *,
    seed: int = 42,
) -> tuple[TickEngine, EventQueue]:
    queue = EventQueue()
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=TraceWriter(tmp_path / "trace.jsonl"),
        session_seed=seed,
        agents=[SPEAKER],
        session_id=SESSION,
        repository=repo,
        turn_runner=runner,
        ambient_beats=[],
    )
    return engine, queue


def _expected_event_id(seed: int, tick: int, event_key: str) -> UUID:
    value = derive_seed(seed, tick, f"stimulus:{event_key}")
    return UUID(int=(value << 64) | value, version=4)


async def test_speak_enqueues_one_next_tick_stimulus_with_participants_and_truncated_summary(
    tmp_path: Path,
):
    repo = _Repo(["marta", SPEAKER, TARGET])
    engine, queue = _engine(tmp_path, repo, _Runner(_speak()))
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert engine.stimulus_errors == []
    # The participant read used the committed Event key and excluded the speaker from targets.
    assert repo.calls == [("e_turn-kael:speak:0", SPEAKER)]
    events = await queue.freeze(1)
    assert len(events) == 1
    event = events[0]
    assert event.tick_id == 1
    assert event.actor_id == SPEAKER
    assert event.target_ids == ("barris", "marta")
    assert event.kind == "AGENT_SPEECH"
    assert event.payload == {"summary": DIALOGUE[:200]}
    assert event.event_id == _expected_event_id(42, 0, "e_turn-kael:speak:0")


async def test_non_speak_command_enqueues_no_stimulus(tmp_path: Path):
    repo = _Repo([TARGET])
    wait = WaitAction(type="WAIT", duration_ticks=1, rationale="czekam")
    engine, queue = _engine(tmp_path, repo, _Runner(wait))
    try:
        await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert repo.calls == []
    assert await queue.freeze(1) == []


async def test_participant_read_failure_falls_back_to_named_target_and_records_error(
    tmp_path: Path,
):
    repo = _Repo(error=RuntimeError("participants boom"))
    engine, queue = _engine(tmp_path, repo, _Runner(_speak()))
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert report.degraded is False
    assert len(engine.stimulus_errors) == 1
    assert "participants boom" in engine.stimulus_errors[0]
    events = await queue.freeze(1)
    assert len(events) == 1
    assert events[0].target_ids == (TARGET,)
    assert events[0].actor_id == SPEAKER


async def test_replaying_the_same_tick_enqueues_only_one_stimulus(tmp_path: Path):
    repo = _Repo([TARGET])
    engine, queue = _engine(tmp_path, repo, _Runner(_speak()))
    try:
        first = await engine.run_tick(0)
        second = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert first.status == "COMMIT" and second.status == "COMMIT"
    # Same deterministic event_id -> EventQueue dedupe keeps one row for the next tick.
    assert queue.depth == 1
    events = await queue.freeze(1)
    assert len(events) == 1
    assert events[0].event_id == _expected_event_id(42, 0, "e_turn-kael:speak:0")


async def test_stimulus_id_is_event_key_content_derived(tmp_path: Path):
    repo_a = _Repo([TARGET])
    engine_a, queue_a = _engine(tmp_path, repo_a, _Runner(_speak(), turn_id="turn-a"))
    try:
        await engine_a.run_tick(0)
    finally:
        engine_a.trace.close()
    repo_b = _Repo([TARGET])
    engine_b, queue_b = _engine(tmp_path, repo_b, _Runner(_speak(), turn_id="turn-b"))
    try:
        await engine_b.run_tick(0)
    finally:
        engine_b.trace.close()

    first = (await queue_a.freeze(1))[0]
    second = (await queue_b.freeze(1))[0]
    assert first.event_id == _expected_event_id(42, 0, "e_turn-a:speak:0")
    assert second.event_id == _expected_event_id(42, 0, "e_turn-b:speak:0")
    assert first.event_id != second.event_id

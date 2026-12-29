"""Static typing surface shared by the cohesive ``TickEngine`` mixins."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any

from ..domain import (
    AdapterCallPhase,
    AdapterFailure,
    AgentDecision,
    AgentTurnReport,
    AmbientBeat,
    CognitiveState,
    PlayerTurn,
    TurnRejected,
)
from ..simulation import BaseEnvironmentAdapter
from ..telemetry import TraceWriter
from .activation import ActivationScheduler
from .event_queue import EventQueue

if TYPE_CHECKING:

    class _TickEngineBase:
        adapter: BaseEnvironmentAdapter
        event_queue: EventQueue
        trace: TraceWriter
        session_seed: int
        session_id: str
        agents: list[str]
        scheduler: ActivationScheduler
        inference: object | None
        repository: object | None
        writer: object | None
        turn_runner: object | None
        batcher: object | None
        synthesizer: object | None
        fixture_refs: object | None
        ambient_beats: tuple[AmbientBeat, ...]
        enable_planner: bool
        interactive: bool
        interactive_system2_every: int | None
        ticks_per_day: int
        days_per_year: int
        night_start_hour: int
        night_end_hour: int
        system2_calls: int
        system2_committed: int
        system2_replayed: int
        system2_rejected: int
        system2_errors: int
        system2_skipped: int
        _states: dict[str, CognitiveState]
        signal_errors: list[str]
        character_errors: list[str]
        planner_errors: list[str]
        stimulus_errors: list[str]
        ambient_errors: list[str]
        arrival_errors: list[str]
        death_errors: list[str]
        _dead_agents: set[str]
        _tick_conflicts: dict[str, int]
        tick_decisions: dict[int, dict[str, AgentDecision]]
        tick_degraded_reports: dict[int, dict[str, AgentTurnReport]]
        tick_player_turns: dict[int, tuple[PlayerTurn, ...]]
        last_fixture_refs: object | None
        _replay_turn_reports_override: Mapping[str, AgentTurnReport] | None
        _replay_batch_ids_override: Sequence[str] | None
        _replay_batch_partial_override: int

        def _note_conflict(self, exc: TurnRejected) -> None: ...

        def _system2_runs_on_tick(self, tick_id: int) -> bool: ...

        def _living_agents(self) -> list[str]: ...

        async def _adapter_call(
            self,
            phase: AdapterCallPhase,
            call: Callable[[], Awaitable[Any]],
            *,
            deadline_at: int,
            failures: list[AdapterFailure],
        ) -> tuple[bool, Any | None]: ...

        async def _graph_version(self) -> int: ...
else:

    class _TickEngineBase:
        pass

"""Tick lifecycle, conflict accounting and the System 2 tick-barrier commit."""

from __future__ import annotations

from ..domain import TurnRejected
from .event_queue import EventQueue
from .tick_base import _TickEngineBase

__all__ = ["TickLifecycleMixin"]


class TickLifecycleMixin(_TickEngineBase):
    def _note_conflict(self, exc: TurnRejected) -> None:
        """D62-D2: count one engine-initiated commit conflict by the guard that fired."""
        if exc.guard:
            self._tick_conflicts[exc.guard] = self._tick_conflicts.get(exc.guard, 0) + 1

    def _living_agents(self) -> list[str]:
        """D98-D5: static roster minus agents known to have died (never mutates ``agents``)."""
        return [agent for agent in self.agents if agent not in self._dead_agents]

    def _system2_runs_on_tick(self, tick_id: int) -> bool:
        """D55: interactive defaults S2 off the tick barrier; optional every-N throttle."""
        if not self.interactive:
            return True
        if self.interactive_system2_every is None:
            return False
        return tick_id % self.interactive_system2_every == 0

    def reset_for_replay(self, *, fixture_refs: object | None = None) -> None:
        """D55 session rewind: fresh queue/states/errors and cached fixture refs ready for replay."""
        self.event_queue = EventQueue()
        self._states = {}
        self.signal_errors.clear()
        self.character_errors.clear()
        self.planner_errors.clear()
        self.stimulus_errors.clear()
        self.ambient_errors.clear()
        self.arrival_errors.clear()
        self.death_errors.clear()
        self._dead_agents.clear()
        self._tick_conflicts = {}
        self.system2_calls = 0
        self.system2_committed = 0
        self.system2_replayed = 0
        self.system2_rejected = 0
        self.system2_errors = 0
        self.system2_skipped = 0
        self.tick_decisions.clear()
        self.tick_degraded_reports.clear()
        self.tick_player_turns.clear()
        self._replay_turn_reports_override = None
        self._replay_batch_ids_override = None
        self._replay_batch_partial_override = 0
        self.fixture_refs = fixture_refs
        self.last_fixture_refs = fixture_refs

    async def _commit_system2_barrier(self) -> None:
        """Commit the staged S2 action at this tick's barrier (D47-T2).

        Only synthesizers exposing ``commit_staged`` participate; a minimal test stub without it
        is left alone. Any unexpected error is recorded and never aborts the tick.
        """
        commit = getattr(self.synthesizer, "commit_staged", None)
        if not callable(commit):
            return
        try:
            await commit()
        except Exception as exc:
            self.system2_errors += 1
            errors = getattr(self.synthesizer, "errors", None)
            if isinstance(errors, list):
                errors.append(repr(exc))

"""S1 turn execution, speech/improv stimuli, activation signals and routine records."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from ..domain import (
    ActivationPlan,
    AgentDecision,
    AgentTurnReport,
    CognitiveState,
    DispatchCommand,
    Improvise,
    ObservationEvent,
    RoutineRecord,
    SpeakTo,
    routine_kind_for,
)
from ..simulation import derive_seed, utc_now
from .activation import AgentSignals
from .gatekeeper import strip_handle
from .tick_base import _TickEngineBase

__all__ = ["TickTurnMixin"]


class TickTurnMixin(_TickEngineBase):
    async def _turn(
        self,
        agent_id: str,
        tick_id: int,
        plan: ActivationPlan,
        observations: Sequence[ObservationEvent] = (),
        *,
        recorded_decision: AgentDecision | None = None,
    ) -> tuple[AgentTurnReport, DispatchCommand | None, AgentDecision | None]:
        state = plan.state.get(agent_id, CognitiveState.ACTIVE)
        if state is not CognitiveState.ACTIVE:
            return (
                AgentTurnReport(
                    agent_id=agent_id,
                    cognitive_state=state,
                    attempts=1,
                    degraded=False,
                    action_type="ROUTINE",
                ),
                None,
                None,
            )
        if self.turn_runner is None:
            # No inference pipeline attached → deterministic WAIT fallback (degraded).
            return (
                AgentTurnReport(
                    agent_id=agent_id,
                    decision_id=None,
                    cognitive_state=CognitiveState.ACTIVE,
                    attempts=1,
                    degraded=True,
                    fallback_reason="inference_unavailable",
                    action_type="WAIT",
                ),
                None,
                None,
            )

        if recorded_decision is not None:
            run_recorded = getattr(self.turn_runner, "run_recorded", None)
            if callable(run_recorded):
                result = await run_recorded(
                    agent_id,
                    tick_id,
                    decision=recorded_decision,
                    observations=observations,
                )
            else:
                prepared = await self.turn_runner.prepare(  # type: ignore[attr-defined]
                    agent_id, tick_id, observations=observations
                )
                result = await self.turn_runner.run_prepared(  # type: ignore[attr-defined]
                    prepared, recorded_decision=recorded_decision
                )
        else:
            result = await self.turn_runner.run(  # type: ignore[attr-defined]
                agent_id, tick_id, observations=observations
            )
        report: AgentTurnReport = result.report
        command: DispatchCommand | None = result.command
        decision_out: AgentDecision | None = getattr(result, "decision", None)
        if decision_out is None and recorded_decision is not None:
            decision_out = recorded_decision
        return report, command, decision_out

    async def _ingest_speech_stimuli(
        self,
        tick_id: int,
        commands: Sequence[DispatchCommand],
        reports: Sequence[AgentTurnReport] = (),
    ) -> None:
        """Enqueue next-tick stimuli for committed speech and improvised acts (D46-T1, D51 I4).

        ``SPEAK_TO`` (D46-T1): one ``AGENT_SPEECH`` stimulus per committed speak command; targets
        are the listeners + witnesses read from the committed Event's ``PARTICIPATED_IN`` edges
        (speaker excluded). A failed read falls back to the named target and records a
        diagnostic.

        ``dialogue`` on any action (D95-D2.3): each committed appended speech write recorded in
        ``report.diagnostics.appended_speech`` enqueues the same ``AGENT_SPEECH`` stimulus for its
        listener + co-located witnesses, read from the committed T2 Event (speaker excluded; a
        failed read falls back to no targets and records a diagnostic).

        ``IMPROVISE`` (D51 I4): one ``OBJECT_INTERACTION`` stimulus per committed ``action`` Event
        for its co-located witnesses (actor excluded, no named-target fallback). The deterministic
        ``event_id`` plus the queue's dedupe make replay of the same tick enqueue once. Any other
        command (MOVE/GIVE/PAY/...) enqueues nothing.
        """
        if self.repository is None:
            return
        for command in commands:
            action = command.action
            if isinstance(action, SpeakTo):
                speaker = strip_handle(command.agent_id)
                named_target = strip_handle(action.target_agent_id)
                event_key = f"e_{command.commit_tx_id}:speak:0"
                try:
                    reader = getattr(self.repository, "event_participants", None)
                    if not callable(reader):
                        raise AttributeError("repository.event_participants is unavailable")
                    participants = list(await reader(event_key, speaker_key=speaker))
                except Exception as exc:
                    self.stimulus_errors.append(f"{tick_id}: {speaker}: {exc!r}")
                    participants = (
                        [named_target] if named_target and named_target != speaker else []
                    )
                targets = tuple(
                    sorted(
                        {
                            strip_handle(str(participant))
                            for participant in participants
                            if str(participant)
                            and strip_handle(str(participant))
                            and strip_handle(str(participant)) != speaker
                        }
                    )
                )
                seed = derive_seed(self.session_seed, tick_id, f"stimulus:{event_key}")
                event_id = UUID(int=(seed << 64) | seed, version=4)
                self.event_queue.ingest(
                    ObservationEvent(
                        event_id=event_id,
                        session_id=self.session_id,
                        tick_id=tick_id + 1,
                        occurred_at=utc_now(),
                        kind="AGENT_SPEECH",
                        source="adapter",
                        actor_id=speaker,
                        target_ids=targets,
                        payload={"summary": str(action.dialogue or "")[:200]},
                    )
                )
            elif isinstance(action, Improvise):
                actor = strip_handle(command.agent_id)
                event_key = f"e_{command.commit_tx_id}:improv"
                try:
                    reader = getattr(self.repository, "event_participants", None)
                    if not callable(reader):
                        raise AttributeError("repository.event_participants is unavailable")
                    participants = list(await reader(event_key, speaker_key=actor))
                except Exception as exc:
                    self.stimulus_errors.append(f"{tick_id}: {actor}: {exc!r}")
                    participants = []
                targets = tuple(
                    sorted(
                        {
                            strip_handle(str(participant))
                            for participant in participants
                            if str(participant)
                            and strip_handle(str(participant))
                            and strip_handle(str(participant)) != actor
                        }
                    )
                )
                seed = derive_seed(self.session_seed, tick_id, f"improv:{event_key}")
                event_id = UUID(int=(seed << 64) | seed, version=4)
                self.event_queue.ingest(
                    ObservationEvent(
                        event_id=event_id,
                        session_id=self.session_id,
                        tick_id=tick_id + 1,
                        occurred_at=utc_now(),
                        kind="OBJECT_INTERACTION",
                        source="adapter",
                        actor_id=actor,
                        target_ids=targets,
                        payload={"summary": f"{actor}: {action.what}"[:200]},
                    )
                )
        # D95-D2.3: appended dialogue-on-action speech writes wake their listener + witnesses
        # like a SPEAK_TO; the committed T2 Event's PARTICIPATED_IN edges are the participant set.
        for report in reports:
            appended = getattr(report.diagnostics, "appended_speech", None) or {}
            if not appended:
                continue
            speaker = strip_handle(report.agent_id)
            for event_key in sorted(appended):
                spoken = str(appended[event_key] or "")
                try:
                    reader = getattr(self.repository, "event_participants", None)
                    if not callable(reader):
                        raise AttributeError("repository.event_participants is unavailable")
                    participants = list(await reader(event_key, speaker_key=speaker))
                except Exception as exc:
                    self.stimulus_errors.append(f"{tick_id}: {speaker}: {exc!r}")
                    participants = []
                targets = tuple(
                    sorted(
                        {
                            strip_handle(str(participant))
                            for participant in participants
                            if str(participant)
                            and strip_handle(str(participant))
                            and strip_handle(str(participant)) != speaker
                        }
                    )
                )
                seed = derive_seed(self.session_seed, tick_id, f"stimulus:{event_key}")
                event_id = UUID(int=(seed << 64) | seed, version=4)
                self.event_queue.ingest(
                    ObservationEvent(
                        event_id=event_id,
                        session_id=self.session_id,
                        tick_id=tick_id + 1,
                        occurred_at=utc_now(),
                        kind="AGENT_SPEECH",
                        source="adapter",
                        actor_id=speaker,
                        target_ids=targets,
                        payload={"summary": spoken[:200]},
                    )
                )

    def _routine_records(self, tick_id: int, plan: ActivationPlan) -> tuple[RoutineRecord, ...]:
        """D56-T1/D56-D2: deterministic off-stage routine records for deferred agents.

        Pure (no I/O, no LLM, no prompt): exactly one record per deferred agent in ``plan``
        (ASLEEP, transit- and cooldown-excluded, and every agent of the fail-closed plan),
        ordered by sorted agent key. Active agents emit no record. The kind comes from the
        closed ``ROUTINE_KINDS`` set via ``routine_kind_for(session_seed, tick_id, agent_key)``
        so replay is byte-identical.
        """
        active = set(plan.active)
        return tuple(
            RoutineRecord(
                tick_id=tick_id,
                agent_id=agent_key,
                routine_kind=routine_kind_for(self.session_seed, tick_id, agent_key),
            )
            for agent_key in sorted(set(plan.deferred))
            if agent_key not in active and agent_key not in self._dead_agents
        )

    async def _signals(self, tick: int) -> dict[str, AgentSignals] | None:
        """Per-agent activation inputs; ``None`` means a read error (T5 fail closed).

        ``repository is None`` is the documented harness path and returns ``{}`` so the scheduler
        applies its configured default plan (all ACTIVE by default).
        """
        if self.repository is None:
            return {}
        try:
            rows = await self.repository.activation_signals(tick)  # type: ignore[attr-defined]
        except Exception as exc:
            self.signal_errors.append(repr(exc))
            return None

        out: dict[str, AgentSignals] = {}
        for row in rows:
            key = str(row.get("agent"))
            raw_social = row.get("social")
            raw_purpose = row.get("purpose")
            raw_transit = row.get("in_transit")
            in_transit = raw_transit is True or str(raw_transit).strip().lower() in {"true", "1"}
            trusted_company = float(row.get("trusted_company") or 0.0)
            trusted_company = max(-1.0, min(1.0, trusted_company))
            out[key] = AgentSignals(
                last_think_tick=int(row.get("last_think_tick") or 0),
                next_think_tick=int(row.get("next_think_tick") or 0),
                task_due_in=row.get("task_due_in"),
                mood_delta=float(row.get("mood_delta") or 0.0),
                co_located=int(row.get("co_located") or 0),
                social=0.5 if raw_social is None else float(raw_social),
                purpose=0.5 if raw_purpose is None else float(raw_purpose),
                in_transit=in_transit,
                trusted_company=trusted_company,
            )
        return out

    async def _graph_version(self) -> int:
        if self.repository is None:
            return 0
        state = await self.repository.world_state()  # type: ignore[attr-defined]
        return int(state["graph_version"])

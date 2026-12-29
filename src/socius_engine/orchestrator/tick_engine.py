"""TickEngine — deterministic tick state machine (B §2.1, §2.2).

The tick loop stays in the ``TickEngine`` facade; cohesive phase groups live in mixins:
``tick_lifecycle`` (reset/conflict/S2 barrier), ``tick_player`` (participant turns),
``tick_ingress`` (adapter calls/recorded ingress), ``tick_deaths`` (old-age deaths),
``tick_arrivals`` (journey arrivals), ``tick_world`` (ambient/character/planner) and
``tick_turns`` (S1 turns/stimuli/signals).
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from typing import Any, TypeVar

from ..domain import (
    AdapterFailure,
    AgentDecision,
    AgentTurnReport,
    AmbientBeat,
    CognitiveState,
    DispatchCommand,
    ExternalEventReceipt,
    ExternalEventRecord,
    PlayerReceipt,
    PlayerTurn,
    TickReport,
)
from ..domain.day_clock import (
    DAYS_PER_YEAR,
    NIGHT_END_HOUR,
    NIGHT_START_HOUR,
    TICKS_PER_DAY,
    ClockConfig,
    clock_for,
    validate_days_per_year,
    validate_night_window,
    validate_ticks_per_day,
)
from ..domain.ontology import is_player_key
from ..graph.resources import demo_fixture_path
from ..simulation import (
    AdapterCommandFailures,
    BaseEnvironmentAdapter,
    WorldCommand,
    derive_seed,
    monotonic_ms,
    rand_key,
    utc_now,
)
from ..telemetry import TraceWriter
from .activation import ActivationScheduler, AgentSignals
from .event_queue import EventQueue
from .tick_arrivals import TickArrivalMixin
from .tick_constants import (
    AMBIENT_CADENCE,
    AMBIENT_LEASE_OWNER,
    AMBIENT_OFFSET,
    AMBIENT_TURN_NAMESPACE,
    CHARACTER_LEASE_OWNER,
    CHARACTER_TURN_NAMESPACE,
    DEATH_LEASE_OWNER,
    DEATH_TURN_NAMESPACE,
    EXTERNAL_EVENT_EPOCH,
    MOVE_LEASE_OWNER,
    MOVE_TURN_NAMESPACE,
    OPEN_TASK_STATUSES,
    PLANNER_LEASE_OWNER,
    PLANNER_TURN_NAMESPACE,
)
from .tick_deaths import TickDeathMixin
from .tick_helpers import (
    _adapter_failure,
    _coerce_ambient_beat_list,
    _default_ambient_beats,
    _fixture_ambient_beats,
    _timeout_failure,
)
from .tick_ingress import TickIngressMixin
from .tick_lifecycle import TickLifecycleMixin
from .tick_player import TickPlayerMixin
from .tick_turns import TickTurnMixin
from .tick_world import TickWorldMixin

__all__ = [
    "AMBIENT_CADENCE",
    "AMBIENT_LEASE_OWNER",
    "AMBIENT_OFFSET",
    "AMBIENT_TURN_NAMESPACE",
    "CHARACTER_LEASE_OWNER",
    "CHARACTER_TURN_NAMESPACE",
    "DEATH_LEASE_OWNER",
    "DEATH_TURN_NAMESPACE",
    "EXTERNAL_EVENT_EPOCH",
    "MOVE_LEASE_OWNER",
    "MOVE_TURN_NAMESPACE",
    "OPEN_TASK_STATUSES",
    "PLANNER_LEASE_OWNER",
    "PLANNER_TURN_NAMESPACE",
    "TickEngine",
]

_DEMO_FIXTURE_PATH = demo_fixture_path()
T = TypeVar("T")


def _s2_located_agents(
    agents: Sequence[str], signals: Mapping[str, AgentSignals] | None
) -> list[str] | None:
    """D91-D2: sorted located agents (``None`` on a failed signal read -> full sorted pool)."""
    if signals is None:
        return None
    return sorted(agent for agent in agents if not getattr(signals.get(agent), "in_transit", False))


class TickEngine(
    TickLifecycleMixin,
    TickPlayerMixin,
    TickIngressMixin,
    TickDeathMixin,
    TickArrivalMixin,
    TickTurnMixin,
    TickWorldMixin,
):
    def __init__(
        self,
        *,
        adapter: BaseEnvironmentAdapter,
        event_queue: EventQueue,
        trace: TraceWriter,
        session_seed: int,
        agents: Sequence[str] = (),
        scheduler: ActivationScheduler | None = None,
        inference: object | None = None,
        repository: object | None = None,
        writer: object | None = None,
        session_id: str | None = None,
        turn_runner: object | None = None,
        batcher: object | None = None,
        synthesizer: object | None = None,
        fixture_refs: object | None = None,
        ambient_beats: Sequence[AmbientBeat] | None = None,
        enable_planner: bool = True,
        interactive: bool = False,
        interactive_system2_every: int | None = None,
        ticks_per_day: int = TICKS_PER_DAY,
        days_per_year: int = DAYS_PER_YEAR,
        night_start_hour: int = NIGHT_START_HOUR,
        night_end_hour: int = NIGHT_END_HOUR,
    ) -> None:
        # D57: validate the configurable day clock fail-closed before any state is built.
        self.ticks_per_day = validate_ticks_per_day(ticks_per_day)
        # D96: validate the logical calendar + night window before any state is built.
        self.days_per_year = validate_days_per_year(days_per_year)
        self.night_start_hour, self.night_end_hour = validate_night_window(
            night_start_hour, night_end_hour
        )
        self.clock_config = ClockConfig(
            ticks_per_day=self.ticks_per_day,
            days_per_year=self.days_per_year,
            night_start_hour=self.night_start_hour,
            night_end_hour=self.night_end_hour,
        )
        if interactive_system2_every is not None and (
            isinstance(interactive_system2_every, bool)
            or not isinstance(interactive_system2_every, int)
            or interactive_system2_every < 1
        ):
            raise ValueError("interactive_system2_every must be a positive int or None")
        self.adapter = adapter
        self.event_queue = event_queue
        self.trace = trace
        self.session_seed = session_seed
        self.session_id = session_id or f"run:{session_seed}"
        self.agents = list(agents)
        self.scheduler = scheduler or ActivationScheduler()
        self.inference = inference
        self.repository = repository
        self.writer = writer
        self.turn_runner = turn_runner
        self.batcher = batcher  # BatchCoordinator; None = serial turns
        self.synthesizer = synthesizer  # MemorySynthesizer (System 2); never awaited by the tick
        self.fixture_refs = fixture_refs
        if ambient_beats is not None:
            self.ambient_beats = _coerce_ambient_beat_list(ambient_beats)
        else:
            declared = _fixture_ambient_beats(fixture_refs)
            self.ambient_beats = (
                declared
                if declared is not None
                else _default_ambient_beats(self.agents, fixture_path=_DEMO_FIXTURE_PATH)
            )
        self.enable_planner = enable_planner
        # D55 interactive driver profile (default off => non-interactive behaviour unchanged).
        self.interactive = bool(interactive)
        self.interactive_system2_every = interactive_system2_every
        self.system2_calls = 0
        self.system2_committed = 0
        self.system2_replayed = 0
        self.system2_rejected = 0
        self.system2_errors = 0
        self.system2_skipped = 0
        self._states: dict[str, CognitiveState] = {}
        self.signal_errors: list[str] = []
        self.character_errors: list[str] = []
        self.planner_errors: list[str] = []
        self.stimulus_errors: list[str] = []
        self.ambient_errors: list[str] = []
        self.arrival_errors: list[str] = []
        self.death_errors: list[str] = []
        # D98-D5: dead agents discovered by the death pass / status reads (never in ``agents``).
        self._dead_agents: set[str] = set()
        # D62-D2: guard-keyed commit-conflict counts for the current tick (reset per run_tick).
        self._tick_conflicts: dict[str, int] = {}
        # D55 session bundle state: per-tick decisions/degraded reports + cached fixture refs.
        self.tick_decisions: dict[int, dict[str, AgentDecision]] = {}
        self.tick_degraded_reports: dict[int, dict[str, AgentTurnReport]] = {}
        # D59: recorded human participant turns per tick (replayed by session rewind).
        self.tick_player_turns: dict[int, tuple[PlayerTurn, ...]] = {}
        self.last_fixture_refs: object | None = None
        # D55 session rewind: per-tick saved report/batch metadata consumed by the next replay
        # tick (set by SociusEngine.rewind; cleared after use).
        self._replay_turn_reports_override: Mapping[str, AgentTurnReport] | None = None
        self._replay_batch_ids_override: Sequence[str] | None = None
        self._replay_batch_partial_override: int = 0

    async def run(self, start_tick: int = 0, num_ticks: int = 1) -> list[TickReport]:
        return [await self.run_tick(tick) for tick in range(start_tick, start_tick + num_ticks)]

    async def _dispatch_actions(
        self,
        tick_id: int,
        world_commands: list[WorldCommand],
        *,
        deadline_at: int,
        failures: list[AdapterFailure],
    ) -> int:
        """D94-D7: dispatch ``apply_actions`` under the tick deadline (fault-isolated).

        Mirrors ``_adapter_call`` timeout/failure semantics and additionally unpacks
        ``AdapterCommandFailures`` into one typed failure per rejected command. Returns the
        number of failed dispatched commands (0 on success).
        """
        remaining_ms = deadline_at - monotonic_ms()
        if remaining_ms <= 0:
            failures.append(_timeout_failure("apply_actions"))
            return len(world_commands)
        try:
            await asyncio.wait_for(
                self.adapter.apply_actions(tick_id, world_commands),
                timeout=remaining_ms / 1000,
            )
        except TimeoutError:
            failures.append(_timeout_failure("apply_actions"))
            return len(world_commands)
        except AdapterCommandFailures as exc:
            for _command, failure in exc.failures:
                failures.append(_adapter_failure("apply_actions", failure))
            return len(exc.failures)
        except Exception as exc:
            failures.append(_adapter_failure("apply_actions", exc))
            return len(world_commands)
        return 0

    async def run_tick(
        self,
        tick_id: int,
        *,
        deadline_ms: int = 5000,
        recorded_decisions: Mapping[str, AgentDecision] | None = None,
        recorded_external: Sequence[ExternalEventRecord | Mapping[str, Any]] | None = None,
        recorded_turn_reports: Mapping[str, AgentTurnReport] | None = None,
        host_external: Sequence[Mapping[str, Any]] | None = None,
        host_ingress_outcomes: Sequence[ExternalEventReceipt] | None = None,
        host_ingress_outcomes_suppressed: int = 0,
        player_inputs: Sequence[PlayerTurn] | None = None,
        replay: bool = False,
    ) -> TickReport:
        if isinstance(deadline_ms, bool) or not isinstance(deadline_ms, int) or deadline_ms <= 0:
            raise ValueError("deadline_ms must be a positive int")
        if host_ingress_outcomes_suppressed < 0:
            raise ValueError("host_ingress_outcomes_suppressed must be >= 0")
        if replay and host_external:
            raise ValueError("host_external is not allowed in replay mode")
        if replay and (host_ingress_outcomes or host_ingress_outcomes_suppressed):
            raise ValueError("host ingress outcomes are not allowed in replay mode")
        if not replay and recorded_external is not None and host_external:
            raise ValueError("cannot combine recorded_external replay with host_external")
        # D62-D1/D2: per-tick conflict counts start empty; new values are folded in from the S2
        # barrier delta, engine-initiated catch paths and the assembled turn reports.
        self._tick_conflicts = {}
        started_at = utc_now()
        t0 = monotonic_ms()
        tick_deadline_at = t0 + deadline_ms
        failures: list[AdapterFailure] = []
        rng_seed = derive_seed(self.session_seed, tick_id)
        # D62-D1: stage boundaries disclosed for ``TickReport.stage_ms``. Every stage is always
        # present on a COMMIT report, with non-negative integer milliseconds:
        #   observe  - S2 barrier, arrival pass, adapter drain/ingest/freeze, player input
        #              collection and dialogue commits;
        #   activate - signals, scheduler plan, forced augmentation, turn order, graph_version_before;
        #   turns    - day-boundary planner, player-action turns, batch/serial S1 turns, stimulus ingest;
        #   commit   - character updates, ambient beat, writer.seal_tick;
        #   dispatch - adapter apply_actions, on_tick_end, graph_version_after.
        stage_ms: dict[str, int] = {
            "observe": 0,
            "activate": 0,
            "turns": 0,
            "commit": 0,
            "dispatch": 0,
        }
        stage_mark = t0

        def _mark_stage(name: str) -> None:
            nonlocal stage_mark
            now = monotonic_ms()
            stage_ms[name] = max(0, now - stage_mark)
            stage_mark = now

        # D47-T2 (D15 option 1): commit a staged System 2 action first, at the tick barrier,
        # before the day planner and the turn loop. No S2 commit can interleave with an S1
        # prepare→commit window or the planner's strict commit; an absent/unfinished stage is
        # skipped and counted (system2_skipped), and a failure never aborts the tick.
        # D55: interactive defaults S2 off the interactive tick barrier; replay never touches S2.
        system2_active = (
            self.synthesizer is not None and not replay and self._system2_runs_on_tick(tick_id)
        )
        # D62-D2: snapshot the cumulative S2 conflict counts before the barrier so only this
        # tick's delta is merged into the tick report.
        s2_conflicts_before: dict[str, int] = {}
        if self.synthesizer is not None:
            s2_conflicts_before = dict(getattr(self.synthesizer, "conflict_counts", {}) or {})
        if system2_active:
            await self._commit_system2_barrier()
            s2_conflict_counts = getattr(self.synthesizer, "conflict_counts", {}) or {}
            for guard, total in s2_conflict_counts.items():
                delta = int(total) - int(s2_conflicts_before.get(guard, 0))
                if delta > 0:
                    self._tick_conflicts[guard] = self._tick_conflicts.get(guard, 0) + delta

        # D98-D4: deterministic old-age death pass runs in the arrival-pass slot before OBSERVE
        # and before arrivals, so a dead traveller never arrives and the same tick sees the death.
        await self._death_pass(tick_id)
        living = self._living_agents()
        # D49-K4: deterministic arrival pass after the S2 barrier and before OBSERVE. Arriving
        # agents get their LOCATED_IN before activation, so they can act at their arrival tick.
        await self._arrival_pass(tick_id)

        # OBSERVE: adapter-emitted external events join the queue before the tick is frozen.
        # D54-R1/R3/R4/R5: the drain is bounded by the tick deadline, failures are typed and
        # recorded, and recorded ingress replays without calling the adapter.
        external_rows: Sequence[object] = ()
        ingest_recorded: Sequence[ExternalEventRecord | Mapping[str, Any]] | None
        if replay:
            # D55 replay: never call the adapter drain; recorded ingress is the only source.
            ingest_recorded = recorded_external if recorded_external is not None else ()
        elif recorded_external is None:
            drained_rows: list[object] = []
            ok, drained = await self._adapter_call(
                "drain_external_events",
                lambda: self.adapter.drain_external_events(tick_id),
                deadline_at=tick_deadline_at,
                failures=failures,
            )
            if ok and drained is not None:
                try:
                    drained_rows.extend(drained)
                except Exception as exc:
                    failures.append(_adapter_failure("drain_external_events", exc))
            # D55: host/player input goes through the same D54 recorded ingress after adapter rows.
            external_rows = [*drained_rows, *(host_external or ())]
            ingest_recorded = None
        else:
            ingest_recorded = recorded_external
        records, skipped = self._ingest_external_rows(
            tick_id,
            external_rows=external_rows,
            recorded_rows=ingest_recorded,
        )
        events = await self.event_queue.freeze(tick_id)

        # D59-D2/D3/D6: human participant inputs drained at this tick boundary. Dialogue is
        # committed through the normal validator -> gatekeeper -> Writer path before activation,
        # so the target sees it in this tick's prompt; possession actions replace the bound
        # agent's S1 turn below.
        player_inputs_tuple = tuple(player_inputs or ())
        dialogue_inputs = tuple(item for item in player_inputs_tuple if item.kind == "dialogue")
        action_by_agent: dict[str, PlayerTurn] = {}
        duplicate_actions: list[PlayerTurn] = []
        for player_input in player_inputs_tuple:
            if player_input.kind != "action":
                continue
            if player_input.agent_id in action_by_agent:
                duplicate_actions.append(player_input)
            else:
                action_by_agent[player_input.agent_id] = player_input
        talk_commands, player_outcomes, talk_targets = await self._process_player_dialogues(
            tick_id, dialogue_inputs
        )
        # D59-R2: every drained PlayerTurn yields one typed receipt; an extra action for the same
        # agent/tick is refused (the first action still runs) instead of being silently dropped.
        for duplicate in duplicate_actions:
            player_outcomes.append(
                PlayerReceipt(
                    kind="action",
                    player_id=duplicate.player_id,
                    agent_id=duplicate.agent_id,
                    status="rejected",
                    reason="pending_conflict",
                    detail="one player action per agent per tick",
                    target_tick=tick_id,
                    decision_id=duplicate.decision_id,
                    context_id=duplicate.context_id,
                )
            )

        _mark_stage("observe")

        # ACTIVATE (deterministic, no LLM)
        signals = await self._signals(tick_id)
        if signals is None:
            plan = self.scheduler.fail_closed_plan(living, self._states)
        else:
            plan = self.scheduler.activate(living, self._states, events, tick_id, signals=signals)
        forced_active: set[str] = set(talk_targets)
        forced_active.update(action_by_agent)
        forced_active = {
            agent
            for agent in forced_active
            if agent not in self._dead_agents
            and not (signals is not None and getattr(signals.get(agent), "in_transit", False))
        }
        if forced_active and signals is not None:
            plan = self._augment_plan_with_forced(plan, forced_active)
        self._states = dict(plan.state)
        turn_order = sorted(plan.active, key=lambda agent: rand_key(rng_seed, agent))

        graph_version_before = await self._graph_version()
        _mark_stage("activate")
        # D44-T4/A5: on a day boundary the deterministic planner commits the day's tasks before
        # batch preparation and the serial turn loop, so the new tasks are visible in prompts.
        if tick_id % self.ticks_per_day == 0:
            await self._daily_plans(
                tick_id, deadline_at=tick_deadline_at, failures=failures, replay=replay
            )

        tick_decisions: dict[str, AgentDecision] = {}
        tick_degraded: dict[str, AgentTurnReport] = {}
        replay_reports: Mapping[str, AgentTurnReport] = (
            recorded_turn_reports if replay and recorded_turn_reports is not None else {}
        )
        # D55 session rewind: saved live turns override the report fields a recorded-decision
        # commit cannot reconstruct (ttft/mode/inference_attempts), so the replayed digest matches
        # the persisted digest chain without changing the digest contract.
        if replay:
            replay_turn_reports = self._replay_turn_reports_override
            recorded_batch_ids = self._replay_batch_ids_override
            recorded_batch_partial_failures = self._replay_batch_partial_override
            self._replay_turn_reports_override = None
            self._replay_batch_ids_override = None
            self._replay_batch_partial_override = 0
        else:
            replay_turn_reports = None
            recorded_batch_ids = None
            recorded_batch_partial_failures = 0
        saved_turn_reports: Mapping[str, AgentTurnReport] = (
            replay_turn_reports if replay and replay_turn_reports is not None else {}
        )
        reports: list[AgentTurnReport] = []
        commands: list[DispatchCommand] = list(talk_commands)
        batch_ids: list[str] = []
        batch_partial = 0
        player_results: dict[
            str, tuple[AgentTurnReport, DispatchCommand | None, PlayerReceipt]
        ] = {}
        for agent_key, record in action_by_agent.items():
            player_results[agent_key] = await self._run_player_action_turn(
                record, tick_id, replay=replay
            )

        if self.batcher is not None and self.turn_runner is not None:
            # Round 1: retrieve + render for every ACTIVE agent, then one batched inference pass.
            prepared = []
            for agent_id in turn_order:
                if agent_id in player_results:
                    continue
                # D55 replay: recorded reports for degraded turns need no prepare/inference.
                if agent_id in replay_reports and (
                    recorded_decisions is None or agent_id not in recorded_decisions
                ):
                    continue
                if hasattr(self.turn_runner, "prepare"):
                    prepared.append(
                        await self.turn_runner.prepare(agent_id, tick_id, observations=events)
                    )
            if prepared or (replay and replay_reports):
                from .batching import BatchRequest

                unrecorded = [
                    p
                    for p in prepared
                    if (recorded_decisions is None or p.agent_id not in recorded_decisions)
                    and p.agent_id not in replay_reports
                ]
                if replay and unrecorded:
                    missing = ", ".join(sorted(p.agent_id for p in unrecorded))
                    raise ValueError(
                        "replay is missing a recorded decision or report for agent(s) "
                        f"{missing} at tick {tick_id}"
                    )
                outcome = None
                if unrecorded:
                    outcome = await self.batcher.run(  # type: ignore[attr-defined]
                        tick_id,
                        [
                            BatchRequest(
                                request_id=f"{p.agent_id}:{tick_id}",
                                agent_id=p.agent_id,
                                messages=p.messages,
                                # Same structured-output contract as the serial path: without this
                                # the batched request silently drops response_format (audit 15).
                                json_schema=AgentDecision.model_json_schema(mode="validation"),
                                seed=derive_seed(self.session_seed, tick_id, p.agent_id),
                            )
                            for p in unrecorded
                        ],
                    )
                    batch_ids.append(outcome.batch_id)
                    batch_partial = outcome.partial_failures
                batch_results: dict[
                    str, tuple[AgentTurnReport, DispatchCommand | None, AgentDecision | None]
                ] = {}
                for index, p in enumerate(prepared):
                    recorded = (
                        recorded_decisions.get(p.agent_id)
                        if recorded_decisions is not None
                        else None
                    )
                    if recorded is not None:
                        result = await self.turn_runner.run_prepared(  # type: ignore[attr-defined]
                            p, recorded_decision=recorded, strict_graph_version=(index == 0)
                        )
                    elif replay and p.agent_id in replay_reports:
                        saved = replay_reports[p.agent_id]
                        batch_results[p.agent_id] = (saved, None, None)
                        tick_degraded[p.agent_id] = saved
                        continue
                    else:
                        item = (
                            outcome.get(f"{p.agent_id}:{tick_id}") if outcome is not None else None
                        )
                        prefetched = item.content if item is not None and item.ok else None
                        result = await self.turn_runner.run_prepared(  # type: ignore[attr-defined]
                            p, prefetched=prefetched, strict_graph_version=(index == 0)
                        )
                    result_decision = getattr(result, "decision", None)
                    if result_decision is None and recorded is not None:
                        result_decision = recorded
                    batch_results[p.agent_id] = (
                        saved_turn_reports.get(p.agent_id, result.report),
                        result.command,
                        result_decision,
                    )
                if replay and replay_reports:
                    for agent_id in turn_order:
                        if agent_id in batch_results or agent_id in player_results:
                            continue
                        if recorded_decisions is not None and agent_id in recorded_decisions:
                            continue
                        saved_report = replay_reports.get(agent_id)
                        if saved_report is not None:
                            batch_results[agent_id] = (saved_report, None, None)
                            tick_degraded[agent_id] = saved_report
                for agent_id in turn_order:
                    if agent_id in player_results:
                        p_report, p_command, p_receipt = player_results[agent_id]
                        reports.append(p_report)
                        if p_command is not None:
                            commands.append(p_command)
                        player_outcomes.append(p_receipt)
                        continue
                    if agent_id not in batch_results:
                        continue
                    batch_report, batch_command, batch_decision = batch_results[agent_id]
                    reports.append(batch_report)
                    if batch_command is not None:
                        commands.append(batch_command)
                    if batch_decision is not None:
                        tick_decisions[agent_id] = batch_decision
                    elif batch_report.action_type != "ROUTINE":
                        tick_degraded[agent_id] = batch_report
            if replay:
                if recorded_batch_ids is not None:
                    batch_ids = list(recorded_batch_ids)
                    batch_partial = recorded_batch_partial_failures
                elif (
                    not batch_ids
                    and self.turn_runner is not None
                    and hasattr(self.turn_runner, "prepare")
                    and turn_order
                ):
                    # Reproduce the deterministic batch id a live batched pass would stamp;
                    # replay runs no inference; ``batch_ids`` are kept only as recorded/replay
                    # observability and are excluded from the deterministic digest (D81-D2).
                    batch_ids = [f"b{tick_id}-{len(turn_order)}"]
        else:
            for agent_id in turn_order:
                if agent_id in player_results:
                    p_report, p_command, p_receipt = player_results[agent_id]
                    reports.append(p_report)
                    if p_command is not None:
                        commands.append(p_command)
                    player_outcomes.append(p_receipt)
                    continue
                recorded = (
                    recorded_decisions.get(agent_id) if recorded_decisions is not None else None
                )
                if replay and recorded is None:
                    if agent_id in replay_reports:
                        saved = replay_reports[agent_id]
                        reports.append(saved)
                        tick_degraded[agent_id] = saved
                        continue
                    if self.turn_runner is not None:
                        raise ValueError(
                            "replay is missing a recorded decision or report for agent "
                            f"{agent_id} at tick {tick_id}"
                        )
                turn_report, command, decision_out = await self._turn(
                    agent_id, tick_id, plan, events, recorded_decision=recorded
                )
                turn_report = saved_turn_reports.get(agent_id, turn_report)
                reports.append(turn_report)
                if command is not None:
                    commands.append(command)
                if decision_out is not None:
                    tick_decisions[agent_id] = decision_out
                elif turn_report.action_type != "ROUTINE":
                    tick_degraded[agent_id] = turn_report
        assembled_players = {report.agent_id for report in reports}
        for agent_key, (p_report, p_command, p_receipt) in player_results.items():
            if agent_key in assembled_players or agent_key in turn_order:
                continue
            reports.append(p_report)
            if p_command is not None:
                commands.append(p_command)
            player_outcomes.append(p_receipt)
        # D62-D2: turn reports are the single home of turn-level conflict diagnostics; count
        # each structured RejectedAttempt once by guard (engine catch paths never re-count them).
        for turn_report in reports:
            for rejected in turn_report.rejected_attempts:
                if rejected.guard:
                    self._tick_conflicts[rejected.guard] = (
                        self._tick_conflicts.get(rejected.guard, 0) + 1
                    )
        self.tick_decisions[tick_id] = dict(tick_decisions)
        self.tick_degraded_reports[tick_id] = dict(tick_degraded)
        self.tick_player_turns[tick_id] = player_inputs_tuple

        # D46-T1: committed SPEAK_TO re-enters the event queue for the next tick (target +
        # witnesses read from the committed Event's PARTICIPATED_IN edges). D95-D2.3: the same
        # applies to appended dialogue-on-action speech writes recorded on the turn reports.
        await self._ingest_speech_stimuli(tick_id, commands, reports)
        _mark_stage("turns")

        # D39-T3: engine-initiated character dynamics for every agent (ACTIVE and ASLEEP) once
        # per tick, through the gatekeeper — never a direct write and never per-turn.
        await self._character_updates(tick_id, plan, commands)

        # D46-T2: deterministic ambient world beat on the fixed cadence (never wakes an agent).
        await self._ambient_beat(tick_id)

        # COMMIT: seal the tick cursor (the tick barrier) before anything leaves the core.
        if self.writer is not None:
            await self.writer.seal_tick(tick_id)  # type: ignore[attr-defined]
        _mark_stage("commit")

        # DISPATCH: hand validated commands to the environment adapter. A failing adapter must not
        # abort the tick (the graph is already committed); it is counted and the tick is degraded.
        dispatch_failures = 0
        world_commands: list[WorldCommand] = []
        # D94-D7 (TD-265): the player namespace is not an Agent-scoped adapter command; exclude it
        # from dispatch (the player SPEAK_TO stays in TickReport.commands for digest/replay).
        dispatch_commands = [c for c in commands if not is_player_key(c.agent_id)]
        if dispatch_commands:
            executor = getattr(self.turn_runner, "executor", None)
            if executor is not None:
                world_commands = [executor.to_world_command(c) for c in dispatch_commands]
                # D55 replay never dispatches to the adapter (dispatch_failures stays 0).
                if not replay:
                    dispatch_failures = await self._dispatch_actions(
                        tick_id,
                        world_commands,
                        deadline_at=tick_deadline_at,
                        failures=failures,
                    )

        # D54-R3/R4: the previously-uncalled tick-end callback runs after dispatch, bounded by the
        # tick deadline; a failure is recorded and never aborts the tick.
        # D55 replay skips the adapter callback entirely.
        if not replay:
            on_tick_end = getattr(self.adapter, "on_tick_end", None)
            if callable(on_tick_end):
                await self._adapter_call(
                    "on_tick_end",
                    lambda: on_tick_end(tick_id, committed=world_commands),
                    deadline_at=tick_deadline_at,
                    failures=failures,
                )

        graph_version_after = await self._graph_version()
        _mark_stage("dispatch")
        tick_duration_ms = monotonic_ms() - t0
        degraded = any(r.degraded for r in reports) or dispatch_failures > 0
        clock = clock_for(tick_id, self.clock_config)

        report = TickReport(
            session_id=self.session_id,
            tick_id=tick_id,
            status="COMMIT",
            degraded=degraded,
            ticks_per_day=self.ticks_per_day,
            day=clock.day,
            year=clock.year,
            day_of_year=clock.day_of_year,
            season=clock.season,
            holiday=clock.holiday,
            phase=clock.phase,
            hour_of_day=clock.hour_of_day,
            is_night=clock.is_night,
            rng_seed=rng_seed,
            graph_version_before=graph_version_before,
            graph_version_after=graph_version_after,
            agents=tuple(reports),
            stage_ms=stage_ms,
            conflicts=dict(sorted(self._tick_conflicts.items())),
            cognitive_active=len(turn_order),
            deferred_turns=len(plan.deferred),
            activation_ratio=round(len(turn_order) / max(1, len(self.agents)), 4),
            routine=self._routine_records(tick_id, plan),
            batch_partial_failures=batch_partial,
            batch_ids=tuple(batch_ids),
            dispatch_failures=dispatch_failures,
            arrival_errors=len(self.arrival_errors),
            external_events=records,
            external_events_skipped=skipped,
            player_outcomes=tuple(player_outcomes),
            ingress_outcomes=tuple(host_ingress_outcomes or ()),
            ingress_outcomes_suppressed=host_ingress_outcomes_suppressed,
            adapter_failures=tuple(failures),
            tick_duration_ms=tick_duration_ms,
            commands=tuple(commands),
            # D62-D1: deterministic tick commit-group identity (not a driver-assigned Neo4j tx id).
            commit_tx_id=f"{self.session_id}:tick:{tick_id}:commit",
            failure=None,
            trace_id=f"{self.session_id}:tick:{tick_id}",
            started_at=started_at,
            finished_at=utc_now(),
        )
        # System 2 (narrator): scheduled, never awaited — the tick wall clock must not depend on it.
        synthesizer = self.synthesizer
        if system2_active and living and synthesizer is not None:
            try:
                # D91-D2: rotate over located agents only (in-transit agents are skipped; a
                # signal read failure falls back to the sorted full agent list).
                # D98-D5: dead agents are excluded from the S2 pool and located rotation.
                synthesizer.maybe_spawn(  # type: ignore[attr-defined]
                    tick_id,
                    agents=living,
                    located=_s2_located_agents(living, signals),
                )
                self.system2_calls = int(getattr(synthesizer, "calls", 0))
                self.system2_skipped = int(getattr(synthesizer, "skipped", 0)) + int(
                    getattr(synthesizer, "barrier_skipped", 0)
                )
                self.system2_committed = len(getattr(synthesizer, "committed", []))
                self.system2_replayed = int(getattr(synthesizer, "replayed", 0))
                self.system2_rejected = len(getattr(synthesizer, "rejected", []))
                self.system2_errors = len(getattr(synthesizer, "errors", []))
            except Exception:
                self.system2_errors += 1

        # D34-T3 option (c): the ``system2_*`` counters are excluded from
        # ``TickReport.deterministic_digest()`` (domain/decision.py), so asynchronous S2 task
        # completion timing cannot move the digest. They remain report observability and are still
        # written into the record BEFORE the digest is stamped so the stored values are the ones
        # the tick observed.
        report = report.model_copy(
            update={
                "system2_calls": self.system2_calls,
                "system2_committed": self.system2_committed,
                "system2_replayed": self.system2_replayed,
                "system2_rejected": self.system2_rejected,
                "system2_errors": self.system2_errors,
                "system2_skipped": self.system2_skipped,
                "system2_last_error": getattr(self.synthesizer, "last_error", None),
                "system2_rejection_reasons": dict(
                    getattr(self.synthesizer, "rejection_reasons", {})
                ),
                "system2_last_rejection": getattr(self.synthesizer, "last_rejection", None),
                "system2_last_committed": getattr(self.synthesizer, "last_committed", None),
            }
        )
        report = report.model_copy(update={"recorded_digest": report.deterministic_digest()})
        self.trace.write(report)
        return report

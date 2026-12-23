"""TickEngine — deterministic tick state machine (B §2.1, §2.2).

M2 ships the OBSERVE → ACTIVATE → (turn loop) → seal skeleton with a ``WAIT`` fallback when no
inference port is wired. Retrieval/commit against the graph, System 2 and real dispatch land in
M3–M5; the loop structure, RNG and trace format are established and deterministic here.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, TypeVar
from uuid import UUID

from ..domain import (
    MAX_EXCERPT_CHARS,
    ActivationPlan,
    AdapterCallPhase,
    AdapterFailure,
    AgentDecision,
    AgentTurnReport,
    AmbientBeat,
    BeginTask,
    CognitiveState,
    CompleteTask,
    DispatchCommand,
    ErrorCode,
    ExternalEventReceipt,
    ExternalEventRecord,
    Improvise,
    MoveTo,
    ObservationEvent,
    PlayerReceipt,
    PlayerTurn,
    RejectedAttempt,
    RoutineRecord,
    SpeakTo,
    TickReport,
    TurnRejected,
    ValidatedAction,
    WaitAction,
    WorldFixture,
    payload_digest,
    player_key_for,
    redact,
    routine_kind_for,
)
from ..domain.character import character_needs_tick
from ..domain.day_clock import (
    TICKS_PER_DAY,
    day_for,
    is_open_planner_task,
    plan_daily_task,
    validate_ticks_per_day,
)
from ..domain.ontology import find_route
from ..graph.resources import demo_fixture_path
from ..graph.snapshot import GraphContext, GraphNode, LockToken
from ..simulation import (
    BaseEnvironmentAdapter,
    WorldCommand,
    derive_seed,
    deterministic_uuid,
    make_rng,
    monotonic_ms,
    rand_key,
    utc_now,
)
from ..telemetry import TraceWriter
from .activation import ActivationScheduler, AgentSignals
from .event_queue import EventQueue
from .gatekeeper import (
    PLAYER_LEASE_OWNER,
    PLAYER_TALK_TURN_NAMESPACE,
    PLAYER_TURN_NAMESPACE,
    TransactionGatekeeper,
    strip_handle,
)
from .validators import _location_of

__all__ = [
    "AMBIENT_LEASE_OWNER",
    "AMBIENT_TURN_NAMESPACE",
    "CHARACTER_LEASE_OWNER",
    "CHARACTER_TURN_NAMESPACE",
    "MOVE_LEASE_OWNER",
    "MOVE_TURN_NAMESPACE",
    "PLANNER_LEASE_OWNER",
    "PLANNER_TURN_NAMESPACE",
    "TickEngine",
]

# D39-T3: the engine-initiated character update owns its turn namespace (idempotency ledger) and
# lease owner so it can never collide with S1/S2 turns for the same agent and tick.
CHARACTER_TURN_NAMESPACE = "char"
CHARACTER_LEASE_OWNER = "char-worker"

# D44-T4: the day-boundary daily planner is its own engine-initiated turn namespace/lease owner.
PLANNER_TURN_NAMESPACE = "planner"
PLANNER_LEASE_OWNER = "planner-worker"

# D46-T2: deterministic ambient world beats commit through the world namespace/lease owner.
AMBIENT_TURN_NAMESPACE = "world"
AMBIENT_LEASE_OWNER = "world-worker"
AMBIENT_CADENCE = 5
AMBIENT_OFFSET = 2

# D49-K4: the deterministic arrival pass owns its own lease owner and per-agent namespace.
MOVE_LEASE_OWNER = "move-worker"
MOVE_TURN_NAMESPACE = "move"

_DEMO_FIXTURE_PATH = demo_fixture_path()
_OPEN_TASK_STATUSES = ("open", "in_progress", "blocked", "done", "failed", "cancelled")

# D54-R1: deterministic external-ingress timestamps derive from the tick, never the wall clock.
EXTERNAL_EVENT_EPOCH = datetime(2026, 1, 1, tzinfo=UTC)

T = TypeVar("T")


def _tick_occurred_at(tick_id: int) -> datetime:
    """D54-R1: deterministic ingress timestamp derived from the tick (no wall clock)."""
    return EXTERNAL_EVENT_EPOCH + timedelta(seconds=tick_id)


def _external_payload(summary: str) -> tuple[dict[str, Any], str | None, int, bool]:
    """D54-R1: bounded, redacted summary payload with the raw digest, size and truncation flag."""
    if not summary:
        return {"summary": ""}, None, 0, False
    digest, size = payload_digest(summary)
    excerpt = redact(summary[:MAX_EXCERPT_CHARS])
    return {"summary": excerpt}, digest, size, len(summary) > MAX_EXCERPT_CHARS


def _adapter_failure(phase: AdapterCallPhase, exc: BaseException) -> AdapterFailure:
    """D54-R3: a typed, bounded record for a non-timeout adapter call failure."""
    error_type = type(exc).__name__ or "Exception"
    reason = redact(str(exc))[:400] or error_type
    return AdapterFailure(
        phase=phase,
        error_type=error_type[:120],
        reason=reason,
        timeout=False,
    )


def _timeout_failure(phase: AdapterCallPhase) -> AdapterFailure:
    """D54-R4: a typed timeout record for an adapter call that exhausted the tick budget."""
    return AdapterFailure(phase=phase, error_type="TimeoutError", reason="timeout", timeout=True)


def _coerce_ambient_beat_list(raw: object | None) -> tuple[AmbientBeat, ...]:
    """Normalise an explicit ambient beat sequence (models or fixture-shaped mappings)."""
    if raw is None:
        return ()
    if isinstance(raw, (str, bytes, bytearray, Mapping)) or not isinstance(raw, Iterable):
        return ()
    beats: list[AmbientBeat] = []
    for item in raw:
        try:
            if isinstance(item, AmbientBeat):
                beats.append(item)
            elif isinstance(item, Mapping):
                beats.append(AmbientBeat.model_validate(dict(item)))
            else:
                beats.append(AmbientBeat.model_validate(item))
        except Exception:
            continue
    return tuple(beats)


def _fixture_ambient_beats(source: object | None) -> tuple[AmbientBeat, ...] | None:
    """Read ``ambient_beats`` from an explicit fixture/refs object.

    ``None`` means no explicit fixture was supplied (caller may use the tracked demo fallback);
    an explicit fixture without the field means an empty beat list, never demo leakage.
    """
    if source is None:
        return None
    if isinstance(source, Mapping):
        if "ambient_beats" not in source:
            return ()
        return _coerce_ambient_beat_list(source.get("ambient_beats"))
    try:
        raw = source.ambient_beats  # type: ignore[attr-defined]
    except AttributeError:
        return ()
    return _coerce_ambient_beat_list(raw)


def _default_ambient_beats(agents: Sequence[str] = ()) -> tuple[AmbientBeat, ...]:
    """Tracked demo-world beats for production callers that do not pass a fixture object.

    The CLI and the benchmark harness construct ``TickEngine`` without passing a fixture; reading
    the tracked demo fixture keeps ambient beats fixture-driven there too. The fallback applies
    only to the demo roster, so a generated/custom world never receives demo-location beats. A
    missing or invalid fixture is a clean empty list (no wall clock, no RNG).
    """
    try:
        fixture = WorldFixture.model_validate(
            json.loads(_DEMO_FIXTURE_PATH.read_text(encoding="utf-8"))
        )
    except Exception:
        return ()
    if set(agents) != {agent.key for agent in fixture.agents}:
        return ()
    return tuple(fixture.ambient_beats)


def _normalise_target_ids(value: Any) -> tuple[str, ...]:
    """Accept a string or a sequence of ids; drop empty entries (D36-T6)."""
    if value is None:
        return ()
    candidates: list[Any]
    if isinstance(value, str):
        candidates = [value]
    elif isinstance(value, Iterable) and not isinstance(value, (bytes, bytearray, Mapping)):
        candidates = list(value)
    else:
        candidates = [value]
    out: list[str] = []
    for candidate in candidates:
        if candidate is None:
            continue
        text = str(candidate).strip()
        if text:
            out.append(text)
    return tuple(out)


class TickEngine:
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
    ) -> None:
        # D57: validate the configurable day clock fail-closed before any state is built.
        self.ticks_per_day = validate_ticks_per_day(ticks_per_day)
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
                declared if declared is not None else _default_ambient_beats(self.agents)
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

    def _note_conflict(self, exc: TurnRejected) -> None:
        """D62-D2: count one engine-initiated commit conflict by the guard that fired."""
        if exc.guard:
            self._tick_conflicts[exc.guard] = self._tick_conflicts.get(exc.guard, 0) + 1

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

    async def run(self, start_tick: int = 0, num_ticks: int = 1) -> list[TickReport]:
        return [await self.run_tick(tick) for tick in range(start_tick, start_tick + num_ticks)]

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
            plan = self.scheduler.fail_closed_plan(self.agents, self._states)
        else:
            plan = self.scheduler.activate(
                self.agents, self._states, events, tick_id, signals=signals
            )
        forced_active: set[str] = set(talk_targets)
        forced_active.update(action_by_agent)
        forced_active = {
            agent
            for agent in forced_active
            if not (signals is not None and getattr(signals.get(agent), "in_transit", False))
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
                    # replay runs no inference, but the digest covers ``batch_ids``.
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
        # witnesses read from the committed Event's PARTICIPATED_IN edges).
        await self._ingest_speech_stimuli(tick_id, commands)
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
        if commands:
            executor = getattr(self.turn_runner, "executor", None)
            if executor is not None:
                world_commands = [executor.to_world_command(c) for c in commands]
                # D55 replay never dispatches to the adapter (dispatch_failures stays 0).
                if not replay:
                    ok, _ = await self._adapter_call(
                        "apply_actions",
                        lambda: self.adapter.apply_actions(tick_id, world_commands),
                        deadline_at=tick_deadline_at,
                        failures=failures,
                    )
                    if not ok:
                        dispatch_failures = len(world_commands)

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

        report = TickReport(
            session_id=self.session_id,
            tick_id=tick_id,
            status="COMMIT",
            degraded=degraded,
            ticks_per_day=self.ticks_per_day,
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
        if system2_active and self.agents and synthesizer is not None:
            try:
                synthesizer.maybe_spawn(  # type: ignore[attr-defined]
                    tick_id, agent_key=self.agents[0]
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

    def _augment_plan_with_forced(self, plan: Any, forced: set[str]) -> Any:
        """D59-D6: wake human-input targets/possessed agents at this tick (except in transit)."""
        active_new = list(plan.active)
        for agent_key in sorted(forced):
            if agent_key not in active_new:
                active_new.append(agent_key)
        active_set = set(active_new)
        deferred = tuple(agent for agent in plan.deferred if agent not in active_set)
        state = dict(plan.state)
        for agent_key in active_new:
            state[agent_key] = CognitiveState.ACTIVE
        stats = dict(plan.stats)
        total = int(stats.get("total", len(self.agents)) or len(self.agents))
        stats["active"] = len(active_new)
        stats["deferred"] = len(deferred)
        stats["total"] = max(total, len(active_new))
        stats["ratio_ppm"] = (len(active_new) * 1_000_000) // max(1, stats["total"])
        reasons = dict(plan.reasons)
        for agent_key in sorted(forced):
            reasons[agent_key] = "player_input"
        return plan.model_copy(
            update={
                "state": state,
                "active": tuple(active_new),
                "deferred": deferred,
                "stats": stats,
                "reasons": reasons,
            }
        )

    @staticmethod
    def _player_location(ctx: Any, agent_key: str, tick: int) -> str | None:
        for edge in ctx.edges:
            if edge.type != "LOCATED_IN" or edge.source != agent_key:
                continue
            props = edge.props or {}
            valid_from = int(props.get("valid_from_tick") or 0)
            raw_to = props.get("valid_to_tick")
            valid_to = int(raw_to) if raw_to is not None else None
            if valid_from <= tick and (valid_to is None or valid_to > tick):
                return str(edge.target)
        return None

    def _player_gatekeeper(self) -> Any:
        runner = self.turn_runner
        gatekeeper = getattr(runner, "gatekeeper", None)
        if gatekeeper is not None and hasattr(gatekeeper, "commit_turn"):
            return gatekeeper
        if self.repository is None or self.writer is None:
            return None
        return TransactionGatekeeper(
            self.repository,  # type: ignore[arg-type]
            self.writer,  # type: ignore[arg-type]
        )

    async def _process_player_dialogues(
        self,
        tick_id: int,
        inputs: Sequence[PlayerTurn],
    ) -> tuple[list[DispatchCommand], list[PlayerReceipt], set[str]]:
        """D59-D2: commit validated human dialogue dialogue turns through gatekeeper -> Writer."""
        commands: list[DispatchCommand] = []
        outcomes: list[PlayerReceipt] = []
        targets: set[str] = set()
        if not inputs:
            return commands, outcomes, targets
        runner = self.turn_runner
        gatekeeper = self._player_gatekeeper()
        executor = getattr(runner, "executor", None)
        for record in inputs:
            validator = getattr(runner, "validate_player_dialogue", None)
            if not callable(validator) or gatekeeper is None or executor is None:
                outcomes.append(
                    PlayerReceipt(
                        kind="dialogue",
                        player_id=record.player_id,
                        agent_id=record.agent_id,
                        status="rejected",
                        reason="validator_unavailable",
                        target_tick=tick_id,
                        decision_id=record.decision_id,
                        context_id=record.context_id,
                    )
                )
                continue
            validation = await validator(
                agent_id=record.agent_id,
                tick_id=tick_id,
                player_id=record.player_id,
                target_agent_id=record.action.target_agent_id,  # type: ignore[union-attr]
                message=record.action.dialogue,  # type: ignore[union-attr]
                decision_id=record.decision_id,
                context_id=record.context_id,
                private=record.private,
            )
            if validation.decision is None or validation.ctx is None:
                outcomes.append(
                    PlayerReceipt(
                        kind="dialogue",
                        player_id=record.player_id,
                        agent_id=record.agent_id,
                        status="rejected",
                        reason=validation.code or ErrorCode.E_SCHEMA_TYPE.value,
                        detail=validation.detail,
                        target_tick=tick_id,
                        decision_id=record.decision_id,
                        context_id=record.context_id,
                    )
                )
                continue
            decision = validation.decision
            action = decision.action
            target_key = strip_handle(action.target_agent_id)
            player_key = player_key_for(record.player_id)
            visibility = "PRIVATE" if record.private else "PUBLIC"
            params: dict[str, Any] = {
                "player_key": player_key,
                "player_name": record.player_id,
                "player_id": deterministic_uuid(self.session_id, "player", player_key),
                "target_key": target_key,
                "bound_agent_key": record.agent_id,
                "targets": [target_key],
                "summary": (validation.dialogue or action.dialogue)[:400],
                "location_key": self._player_location(validation.ctx, record.agent_id, tick_id),
                "private": record.private,
                "visibility": visibility,
                "owner_id": target_key if record.private else None,
                "source": "system",
            }
            namespace = f"{PLAYER_TALK_TURN_NAMESPACE}:{record.decision_id.hex[:8]}"
            try:
                committed = await gatekeeper.commit_turn(
                    validation.ctx,
                    decision,
                    actions=(ValidatedAction(kind="player_speak", params=params),),
                    strict_graph_version=True,
                    turn_namespace=namespace,
                    lease_owner=PLAYER_LEASE_OWNER,
                )
            except TurnRejected as exc:
                self._note_conflict(exc)
                detail = f"{exc.message} {exc.describe()}" if exc.guard else exc.message
                outcomes.append(
                    PlayerReceipt(
                        kind="dialogue",
                        player_id=record.player_id,
                        agent_id=record.agent_id,
                        status="rejected",
                        reason=exc.code.value,
                        detail=detail[:400],
                        target_tick=tick_id,
                        decision_id=record.decision_id,
                        context_id=record.context_id,
                    )
                )
                continue
            turn_id = committed.outcome.turn_id
            event_key = f"e_{turn_id}:speak:0"
            if not committed.outcome.replayed:
                command = executor.to_command(
                    decision,
                    commit_tx_id=turn_id,
                    graph_version=committed.outcome.graph_version_after,
                )
                commands.append(command)
            outcomes.append(
                PlayerReceipt(
                    kind="dialogue",
                    player_id=record.player_id,
                    agent_id=record.agent_id,
                    status="accepted",
                    queued=False,
                    target_tick=tick_id,
                    decision_id=record.decision_id,
                    context_id=record.context_id,
                    turn_id=turn_id,
                    event_key=event_key,
                )
            )
            if target_key in self.agents:
                targets.add(target_key)
        return commands, outcomes, targets

    async def _run_player_action_turn(
        self,
        record: PlayerTurn,
        tick_id: int,
        *,
        replay: bool,
    ) -> tuple[AgentTurnReport, DispatchCommand | None, PlayerReceipt]:
        """D59-D3: validate + commit one possession action as the bound agent's turn."""
        del replay  # live and replayed turns use the same deterministic validation/commit path
        runner = self.turn_runner
        gatekeeper = self._player_gatekeeper()
        validator = getattr(runner, "validate_player_action", None)
        if not callable(validator) or gatekeeper is None:
            code = "validator_unavailable"
            receipt = PlayerReceipt(
                kind="action",
                player_id=record.player_id,
                agent_id=record.agent_id,
                status="rejected",
                reason=code,
                target_tick=tick_id,
                decision_id=record.decision_id,
                context_id=record.context_id,
            )
            report = AgentTurnReport(
                agent_id=record.agent_id,
                decision_id=record.decision_id,
                cognitive_state=CognitiveState.ACTIVE,
                attempts=1,
                degraded=True,
                fallback_reason=code,
                errors=(code,),
                action_type=record.action.type,
                attempted_action_type=record.action.type,
                inference_attempts=0,
            )
            return report, None, receipt
        validation = await validator(
            agent_id=record.agent_id,
            tick_id=tick_id,
            action=record.action,
            decision_id=record.decision_id,
            context_id=record.context_id,
            private=record.private,
        )
        if validation.decision is None or validation.ctx is None:
            code = validation.code or ErrorCode.E_SCHEMA_TYPE.value
            detail = validation.detail or code
            receipt = PlayerReceipt(
                kind="action",
                player_id=record.player_id,
                agent_id=record.agent_id,
                status="rejected",
                reason=code,
                detail=detail[:400],
                target_tick=tick_id,
                decision_id=record.decision_id,
                context_id=record.context_id,
            )
            report = AgentTurnReport(
                agent_id=record.agent_id,
                decision_id=record.decision_id,
                cognitive_state=CognitiveState.ACTIVE,
                attempts=1,
                degraded=True,
                fallback_reason=code,
                errors=(f"{code}:{detail}",),
                action_type=record.action.type,
                attempted_action_type=record.action.type,
                inference_attempts=0,
            )
            return report, None, receipt
        decision = validation.decision
        if record.private and not isinstance(decision.action, SpeakTo):
            code = ErrorCode.E_SCHEMA_TYPE.value
            receipt = PlayerReceipt(
                kind="action",
                player_id=record.player_id,
                agent_id=record.agent_id,
                status="rejected",
                reason=code,
                detail="private scope requires SPEAK_TO",
                target_tick=tick_id,
                decision_id=record.decision_id,
                context_id=record.context_id,
            )
            report = AgentTurnReport(
                agent_id=record.agent_id,
                decision_id=record.decision_id,
                cognitive_state=CognitiveState.ACTIVE,
                attempts=1,
                degraded=True,
                fallback_reason=code,
                errors=(f"{code}: private scope requires SPEAK_TO",),
                action_type=record.action.type,
                attempted_action_type=record.action.type,
                inference_attempts=0,
            )
            return report, None, receipt
        try:
            committed = await gatekeeper.commit_turn(
                validation.ctx,
                decision,
                strict_graph_version=True,
                turn_namespace=PLAYER_TURN_NAMESPACE,
                lease_owner=PLAYER_LEASE_OWNER,
                routes=validation.routes,
                private=record.private,
            )
        except TurnRejected as exc:
            code = exc.code.value
            conflict_detail = exc.describe()
            receipt_detail = f"{exc.message} {conflict_detail}" if exc.guard else exc.message
            receipt = PlayerReceipt(
                kind="action",
                player_id=record.player_id,
                agent_id=record.agent_id,
                status="rejected",
                reason=code,
                detail=receipt_detail[:400],
                target_tick=tick_id,
                decision_id=record.decision_id,
                context_id=record.context_id,
            )
            report = AgentTurnReport(
                agent_id=record.agent_id,
                decision_id=decision.decision_id,
                cognitive_state=CognitiveState.ACTIVE,
                attempts=1,
                degraded=True,
                fallback_reason=code,
                errors=(f"{code}:{conflict_detail}",),
                action_type=decision.action.type,
                attempted_action_type=record.action.type,
                inference_attempts=0,
                # D62-D2: structured conflict diagnostics; the report scan counts it once.
                rejected_attempts=(
                    RejectedAttempt(
                        attempt=1,
                        error_code=code,
                        error_detail=conflict_detail[:400],
                        guard=exc.guard,
                        node=exc.node,
                        expected=exc.expected,
                        actual=exc.actual,
                        holder=exc.holder,
                    ),
                ),
            )
            return report, None, receipt
        turn_id = committed.outcome.turn_id
        command: DispatchCommand | None = None
        executor = getattr(runner, "executor", None)
        if not committed.outcome.replayed and executor is not None:
            if isinstance(decision.action, MoveTo):
                register = getattr(executor, "register_move_route", None)
                if callable(register):
                    destination = strip_handle(decision.action.target_location_id)
                    origin = _location_of(validation.ctx, record.agent_id)
                    route = (
                        find_route(validation.routes, origin, destination)
                        if origin is not None
                        else None
                    )
                    if route is not None:
                        register(
                            decision.decision_id,
                            travel_ticks=route.travel_ticks,
                            path=route.path,
                        )
            command = executor.to_command(
                decision,
                commit_tx_id=turn_id,
                graph_version=committed.outcome.graph_version_after,
            )
        event_key = f"e_{turn_id}:speak:0" if isinstance(decision.action, SpeakTo) else None
        receipt = PlayerReceipt(
            kind="action",
            player_id=record.player_id,
            agent_id=record.agent_id,
            status="accepted",
            queued=False,
            target_tick=tick_id,
            decision_id=decision.decision_id,
            context_id=decision.context_id,
            turn_id=turn_id,
            event_key=event_key,
        )
        report = AgentTurnReport(
            agent_id=record.agent_id,
            decision_id=decision.decision_id,
            cognitive_state=CognitiveState.ACTIVE,
            attempts=1,
            degraded=False,
            errors=(),
            action_type=decision.action.type,
            attempted_action_type=record.action.type,
            inference_attempts=0,
        )
        return report, command, receipt

    async def _adapter_call(
        self,
        phase: AdapterCallPhase,
        call: Callable[[], Awaitable[T]],
        *,
        deadline_at: int,
        failures: list[AdapterFailure],
    ) -> tuple[bool, T | None]:
        """D54-R3/R4: await one adapter call under the tick deadline; record typed failures.

        Never raises: a missing budget or a ``TimeoutError`` records a timeout entry, any other
        exception records a bounded typed entry, and the caller falls back to its graceful path.
        """
        remaining_ms = deadline_at - monotonic_ms()
        if remaining_ms <= 0:
            failures.append(_timeout_failure(phase))
            return False, None
        try:
            result = await asyncio.wait_for(call(), timeout=remaining_ms / 1000)
        except TimeoutError:
            failures.append(_timeout_failure(phase))
            return False, None
        except Exception as exc:
            failures.append(_adapter_failure(phase, exc))
            return False, None
        return True, result

    def _ingest_external_rows(
        self,
        tick_id: int,
        *,
        external_rows: Sequence[object],
        recorded_rows: Sequence[ExternalEventRecord | Mapping[str, Any]] | None,
    ) -> tuple[tuple[ExternalEventRecord, ...], int]:
        """D54-R1/R5: ingest external rows into the queue as deterministic recorded events."""
        replay = recorded_rows is not None
        source: Sequence[object] = recorded_rows if recorded_rows is not None else external_rows
        records: list[ExternalEventRecord] = []
        skipped = 0
        for ordinal, item in enumerate(source):
            try:
                record, event_payload = self._external_row(tick_id, ordinal, item, replay=replay)
                self.event_queue.ingest(
                    ObservationEvent(
                        event_id=record.event_id,
                        session_id=self.session_id,
                        tick_id=tick_id,
                        occurred_at=record.occurred_at,
                        kind="SYSTEM",
                        source="adapter",
                        actor_id=record.actor_id,
                        target_ids=record.target_ids,
                        location_id=record.location_id,
                        payload=event_payload,
                    )
                )
            except Exception:
                # A malformed row must never abort the tick; keep other valid rows and count it.
                skipped += 1
                continue
            records.append(record)
        return tuple(records), skipped

    def _external_row(
        self, tick_id: int, ordinal: int, item: object, *, replay: bool
    ) -> tuple[ExternalEventRecord, dict[str, Any]]:
        """Build the recorded event and its queued payload for one adapter row or replay item."""
        raw: Mapping[str, Any]
        if replay:
            if isinstance(item, ExternalEventRecord):
                return item, dict(item.payload)
            if not isinstance(item, Mapping):
                raise TypeError("recorded external event must be a record or mapping")
            if "event_id" in item or "occurred_at" in item:
                record = ExternalEventRecord.model_validate(dict(item))
                return record, dict(record.payload)
            raw = item
        else:
            if not isinstance(item, Mapping):
                raise TypeError("external event row must be a mapping")
            raw = item
        actor_raw = raw.get("agent_id")
        actor_text = str(actor_raw).strip() if actor_raw is not None else ""
        actor_id = actor_text or None
        summary = str(raw.get("summary") or "")
        target_ids = _normalise_target_ids(raw.get("target_ids"))
        location_raw = raw.get("location_id")
        location_text = str(location_raw).strip() if location_raw is not None else ""
        location_id = location_text or None
        # D58-D4: client ingress identity/idempotency. Adapter rows and legacy host callers have
        # neither, so their canonical payload (and deterministic event_id) is byte-identical.
        client_raw = raw.get("client_id")
        client_text = str(client_raw).strip() if client_raw is not None else ""
        client_id: str | None = client_text or None
        key_raw = raw.get("idempotency_key")
        key_text = str(key_raw).strip() if key_raw is not None else ""
        idempotency_key: str | None = key_text or None
        canonical_fields: dict[str, Any] = {
            "actor_id": actor_id,
            "location_id": location_id,
            "summary": summary,
            "target_ids": list(target_ids),
        }
        if client_id is not None:
            canonical_fields["client_id"] = client_id
        canonical_payload = json.dumps(
            canonical_fields,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        event_id = UUID(
            deterministic_uuid(self.session_id, str(tick_id), str(ordinal), canonical_payload)
        )
        payload, payload_sha256, payload_bytes, truncated = _external_payload(summary)
        record = ExternalEventRecord(
            ordinal=ordinal,
            event_id=event_id,
            tick_id=tick_id,
            occurred_at=_tick_occurred_at(tick_id),
            actor_id=actor_id,
            target_ids=target_ids,
            location_id=location_id,
            payload=payload,
            payload_sha256=payload_sha256,
            payload_bytes=payload_bytes,
            truncated=truncated,
            client_id=client_id,
            idempotency_key=idempotency_key,
        )
        return record, dict(payload)

    async def _arrival_pass(self, tick_id: int) -> None:
        """D49-K4: commit every due journey arrival through the gatekeeper (idempotent).

        Runs before OBSERVE/activation. Each arrival commit uses the ``move-worker`` lease owner
        and a per-agent ``move:<agent>:<arrival_tick>`` turn namespace; the Agent version guard
        (plus the fixed Event key in T19_arrive) makes replay a no-op. A failure is appended to
        ``arrival_errors`` and reported on the TickReport; it never aborts the tick and the
        travelling agent remains in transit for a retry on the next tick.
        """
        if self.repository is None or self.writer is None:
            return
        try:
            rows = await self._due_arrivals(tick_id)
        except Exception as exc:
            self.arrival_errors.append(f"{tick_id}: {exc!r}")
            return
        if not rows:
            return
        gatekeeper = self._move_gatekeeper()
        if gatekeeper is None:
            return
        for row in sorted(
            rows, key=lambda item: str(item.get("agent") or item.get("agent_key") or "")
        ):
            agent_key = str(row.get("agent") or row.get("agent_key") or "")
            to_key = str(row.get("to_key") or row.get("moving_to") or "")
            raw_arrival = row.get("arrival_tick")
            if not agent_key or not to_key or raw_arrival is None:
                continue
            try:
                scheduled = int(raw_arrival)
                if scheduled > tick_id:
                    continue
                version = max(1, int(row.get("version") or 1))
                updated_tick = max(0, int(row.get("updated_tick") or 0))
                raw_path = row.get("moving_path")
                path = (
                    [str(item) for item in raw_path] if isinstance(raw_path, (list, tuple)) else []
                )
                moving_from = row.get("from_key") or row.get("moving_from")
                raw_agent_name = row.get("agent_name")
                agent_label = (
                    raw_agent_name.strip()
                    if isinstance(raw_agent_name, str) and raw_agent_name.strip()
                    else agent_key
                )
                raw_to_name = row.get("to_name")
                to_label = (
                    raw_to_name.strip()
                    if isinstance(raw_to_name, str) and raw_to_name.strip()
                    else to_key
                )
                raw_from_name = row.get("from_name")
                from_label = (
                    raw_from_name.strip()
                    if isinstance(raw_from_name, str) and raw_from_name.strip()
                    else (str(moving_from) if moving_from else "")
                )
                raw_path_names = row.get("path_names")
                path_names = (
                    [str(item) for item in raw_path_names if item is not None and str(item).strip()]
                    if isinstance(raw_path_names, (list, tuple))
                    else []
                )
                if path_names:
                    route_text = " -> ".join(path_names)
                else:
                    legs = [leg for leg in (from_label, to_label) if leg]
                    route_text = " -> ".join(legs) if legs else to_key
                summary = f"{agent_label} przybywa do {to_label}: {route_text}"
                namespace = f"{MOVE_TURN_NAMESPACE}:{agent_key}:{scheduled}"
                graph_version = await self._graph_version()
                ctx = GraphContext(
                    root_key=agent_key,
                    tick=tick_id,
                    depth=1,
                    graph_version=graph_version,
                    nodes=(
                        GraphNode(
                            key=agent_key,
                            label="Agent",
                            props={
                                "key": agent_key,
                                "version": version,
                                "updated_tick": updated_tick,
                                "moving_to": to_key,
                                "arrival_tick": scheduled,
                            },
                        ),
                    ),
                    edges=(),
                    lock_tokens={
                        f"Agent:{agent_key}": LockToken(version=version, updated_tick=updated_tick)
                    },
                )
                decision = AgentDecision(
                    decision_id=deterministic_uuid(
                        self.session_id,
                        namespace,
                        str(tick_id),
                        agent_key,
                        "decision",
                    ),
                    session_id=self.session_id,
                    tick_id=tick_id,
                    agent_id=agent_key,
                    context_id=deterministic_uuid(
                        self.session_id,
                        namespace,
                        str(tick_id),
                        agent_key,
                        "context",
                    ),
                    action=WaitAction(type="WAIT", duration_ticks=1, rationale="arrival"),
                    rationale="arrival",
                )
                actions = (
                    ValidatedAction(
                        kind="arrive",
                        params={
                            "to_key": to_key,
                            "summary": summary,
                            "arrival_tick": scheduled,
                            "from_key": moving_from,
                            "path": path,
                        },
                    ),
                )
                await gatekeeper.commit_turn(
                    ctx,
                    decision,
                    actions=actions,
                    strict_graph_version=False,
                    turn_namespace=namespace,
                    lease_owner=MOVE_LEASE_OWNER,
                )
            except TurnRejected as exc:
                self._note_conflict(exc)
                detail = f" {exc.describe()}" if exc.guard else ""
                self.arrival_errors.append(f"{tick_id}: {agent_key}: {exc.code.value}{detail}")
            except Exception as exc:
                self.arrival_errors.append(f"{tick_id}: {agent_key}: {exc!r}")

    async def _due_arrivals(self, tick_id: int) -> list[dict[str, Any]]:
        reader = getattr(self.repository, "due_arrivals", None)
        if not callable(reader):
            return []
        raw_rows: Any = await reader(tick_id)
        out: list[dict[str, Any]] = []
        for row in raw_rows:
            out.append(dict(row))
        return out

    def _move_gatekeeper(self) -> Any:
        runner_gatekeeper = getattr(self.turn_runner, "gatekeeper", None)
        if runner_gatekeeper is not None and hasattr(runner_gatekeeper, "commit_turn"):
            return runner_gatekeeper
        return TransactionGatekeeper(
            self.repository,  # type: ignore[arg-type]
            self.writer,  # type: ignore[arg-type]
        )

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
        self, tick_id: int, commands: Sequence[DispatchCommand]
    ) -> None:
        """Enqueue next-tick stimuli for committed speech and improvised acts (D46-T1, D51 I4).

        ``SPEAK_TO`` (D46-T1): one ``AGENT_SPEECH`` stimulus per committed speak command; targets
        are the listeners + witnesses read from the committed Event's ``PARTICIPATED_IN`` edges
        (speaker excluded). A failed read falls back to the named target and records a
        diagnostic.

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

    async def _ambient_beat(self, tick_id: int) -> None:
        """Commit one deterministic ambient world beat on the engine's ambient cadence (D46-T2).

        D57: the cadence is derived from the configured day length
        (``max(1, ticks_per_day // 4)``, i.e. 5 at the default 20) with the fixed
        ``AMBIENT_OFFSET`` 2 (default: ``tick % 5 == 2``). Picked from the fixture beats by
        ``derive_seed(session_seed, tick, "ambient")`` and committed through the gatekeeper
        under the ``world`` namespace / ``world-worker`` lease owner with key
        ``ambient:<tick>``. An empty list emits nothing; a rejected commit is recorded on
        ``ambient_errors`` and never aborts the tick.
        """
        cadence = max(1, self.ticks_per_day // 4)
        if tick_id % cadence != AMBIENT_OFFSET or not self.ambient_beats:
            return
        if self.repository is None or self.writer is None:
            return
        rng = make_rng(derive_seed(self.session_seed, tick_id, "ambient"))
        beat = rng.choice(self.ambient_beats)
        gatekeeper = self._ambient_gatekeeper()
        try:
            graph_version = await self._graph_version()
        except Exception as exc:
            self.ambient_errors.append(f"{tick_id}: {exc!r}")
            return
        ctx = GraphContext(
            root_key="world",
            tick=tick_id,
            depth=1,
            graph_version=graph_version,
            nodes=(),
            edges=(),
            lock_tokens={},
        )
        decision = AgentDecision(
            decision_id=deterministic_uuid(
                self.session_id,
                AMBIENT_TURN_NAMESPACE,
                str(tick_id),
                "world",
                "decision",
            ),
            session_id=self.session_id,
            tick_id=tick_id,
            agent_id="world",
            context_id=deterministic_uuid(
                self.session_id,
                AMBIENT_TURN_NAMESPACE,
                str(tick_id),
                "world",
                "context",
            ),
            action=WaitAction(type="WAIT", duration_ticks=1, rationale="ambient beat"),
            rationale="ambient beat",
        )
        actions = (
            ValidatedAction(
                kind="ambient_beat",
                params={"summary": beat.text, "location_key": beat.location},
            ),
        )
        try:
            await gatekeeper.commit_turn(
                ctx,
                decision,
                actions=actions,
                strict_graph_version=False,
                turn_namespace=AMBIENT_TURN_NAMESPACE,
                lease_owner=AMBIENT_LEASE_OWNER,
            )
        except TurnRejected as exc:
            self._note_conflict(exc)
            detail = f" {exc.describe()}" if exc.guard else ""
            self.ambient_errors.append(f"{tick_id}: {exc.code.value}{detail}")
        except Exception as exc:
            self.ambient_errors.append(f"{tick_id}: {exc!r}")

    def _ambient_gatekeeper(self) -> Any:
        runner_gatekeeper = getattr(self.turn_runner, "gatekeeper", None)
        if runner_gatekeeper is not None and hasattr(runner_gatekeeper, "commit_turn"):
            return runner_gatekeeper
        return TransactionGatekeeper(
            self.repository,  # type: ignore[arg-type]
            self.writer,  # type: ignore[arg-type]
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
            if agent_key not in active
        )

    async def _character_updates(
        self,
        tick_id: int,
        plan: ActivationPlan,
        commands: Sequence[DispatchCommand],
    ) -> None:
        """Apply the D39/D45 character model to every agent once per tick (D39-T3, D45-T3).

        Runs only on the repo-backed path: a harness with no repository/writer, or a fake repo
        without ``agent_core``/``world_state``, is a clean no-op. Each agent's update is a
        gatekeeper commit with its own turn namespace/lease owner, ``strict_graph_version=False``
        (later commits in the same tick share the tick's graph version) and an exact per-node
        ``expected_version`` CAS from ``ctx.lock_tokens``. A ``TurnRejected`` is recorded on
        ``character_errors`` and never aborts the tick.
        """
        if self.repository is None or self.writer is None:
            return
        if not (hasattr(self.repository, "agent_core") and hasattr(self.repository, "world_state")):
            return
        gatekeeper = self._character_gatekeeper()
        if gatekeeper is None:
            return

        # The D39 mood terms and D45 need terms come from the tick's committed commands, not
        # from LLM payloads. ``spoke_involved`` is the speaker-or-named-target union, so a
        # self-directed SPEAK_TO still yields only one +0.20 social term.
        spoke_targets: set[str] = set()
        spoke_involved: set[str] = set()
        completed_task_agents: set[str] = set()
        began_task_agents: set[str] = set()
        for command in commands:
            action = command.action
            if isinstance(action, SpeakTo):
                target = strip_handle(action.target_agent_id)
                spoke_targets.add(target)
                spoke_involved.add(command.agent_id)
                spoke_involved.add(target)
            elif isinstance(action, CompleteTask):
                completed_task_agents.add(command.agent_id)
            elif isinstance(action, BeginTask):
                began_task_agents.add(command.agent_id)

        state = await self.repository.world_state()
        graph_version = int(state["graph_version"])

        for agent_key in sorted(self.agents):
            core = await self.repository.agent_core(agent_key)
            props = core.get("agent") if isinstance(core, Mapping) else None
            if not isinstance(props, Mapping):
                continue
            raw_mood = props.get("mood")
            raw_energy = props.get("energy")
            mood = float(raw_mood) if raw_mood is not None else 0.5
            energy = float(raw_energy) if raw_energy is not None else 1.0
            raw_social = props.get("social")
            raw_purpose = props.get("purpose")
            social = float(raw_social) if raw_social is not None else 0.5
            purpose = float(raw_purpose) if raw_purpose is not None else 0.5
            version = max(1, int(props.get("version", 1) or 1))
            updated_tick = max(0, int(props.get("updated_tick", 0) or 0))

            (
                mood_prime,
                energy_prime,
                mood_delta,
                social_prime,
                purpose_prime,
            ) = character_needs_tick(
                mood,
                energy,
                social,
                purpose,
                was_active=agent_key in plan.active,
                spoke_target_of_agent=agent_key in spoke_targets,
                completed_task_by_agent=agent_key in completed_task_agents,
                spoke_involved=agent_key in spoke_involved,
                began_task=agent_key in began_task_agents,
                completed_task=agent_key in completed_task_agents,
            )
            ctx = GraphContext(
                root_key=agent_key,
                tick=tick_id,
                depth=1,
                graph_version=graph_version,
                nodes=(GraphNode(key=agent_key, label="Agent", props=dict(props)),),
                lock_tokens={
                    f"Agent:{agent_key}": LockToken(version=version, updated_tick=updated_tick)
                },
            )
            decision = AgentDecision(
                decision_id=deterministic_uuid(
                    self.session_id,
                    CHARACTER_TURN_NAMESPACE,
                    str(tick_id),
                    agent_key,
                    "decision",
                ),
                session_id=self.session_id,
                tick_id=tick_id,
                agent_id=agent_key,
                context_id=deterministic_uuid(
                    self.session_id,
                    CHARACTER_TURN_NAMESPACE,
                    str(tick_id),
                    agent_key,
                    "context",
                ),
                action=WaitAction(type="WAIT", duration_ticks=1, rationale="character tick"),
                rationale="character tick",
            )
            actions = (
                ValidatedAction(
                    kind="character_tick",
                    params={
                        "mood": mood_prime,
                        "energy": energy_prime,
                        "mood_delta": mood_delta,
                        "social": social_prime,
                        "purpose": purpose_prime,
                    },
                ),
            )
            try:
                await gatekeeper.commit_turn(
                    ctx,
                    decision,
                    actions=actions,
                    strict_graph_version=False,
                    turn_namespace=CHARACTER_TURN_NAMESPACE,
                    lease_owner=CHARACTER_LEASE_OWNER,
                )
            except TurnRejected as exc:
                self._note_conflict(exc)
                detail = f" {exc.describe()}" if exc.guard else ""
                self.character_errors.append(f"{agent_key}: {exc.code.value}{detail}")

    def _character_gatekeeper(self) -> Any:
        runner_gatekeeper = getattr(self.turn_runner, "gatekeeper", None)
        if runner_gatekeeper is not None and hasattr(runner_gatekeeper, "commit_turn"):
            return runner_gatekeeper
        return TransactionGatekeeper(
            self.repository,  # type: ignore[arg-type]
            self.writer,  # type: ignore[arg-type]
        )

    async def _daily_plans(
        self,
        tick_id: int,
        *,
        deadline_at: int,
        failures: list[AdapterFailure],
        replay: bool = False,
    ) -> None:
        """Create the day's deterministic plans in one engine-initiated turn (D44-T4, A5).

        Runs only on a day boundary. A harness without a repository/writer, a fake repo without
        ``world_state``, or ``enable_planner=False`` is a clean no-op. Each agent's plans come
        from the pure :func:`plan_daily_task`; all actions are committed through the gatekeeper
        with the ``planner`` namespace/lease owner and ``strict_graph_version=True`` (the tick's
        first commit). Failures are recorded and never abort the tick.
        """
        if not self.enable_planner or self.repository is None or self.writer is None:
            return
        if not hasattr(self.repository, "world_state"):
            return

        day = day_for(tick_id, ticks_per_day=self.ticks_per_day)
        fixture_refs = await self._daily_fixture_refs(
            deadline_at=deadline_at, failures=failures, replay=replay
        )
        actions: list[ValidatedAction] = []
        for agent_key in sorted(self.agents):
            rows = await self._planner_task_rows(tick_id, agent_key)
            if rows is None:
                continue
            existing_keys: set[str] = set()
            open_planner_tasks = 0
            for row in rows:
                if not isinstance(row, Mapping):
                    continue
                key = row.get("key")
                if not isinstance(key, str):
                    key = row.get("task_key")
                if isinstance(key, str) and key:
                    existing_keys.add(key)
                if is_open_planner_task(row):
                    open_planner_tasks += 1
            try:
                plan = plan_daily_task(
                    self.session_seed,
                    day,
                    agent_key,
                    fixture_refs,
                    open_planner_tasks=open_planner_tasks,
                    existing_keys=existing_keys,
                    ticks_per_day=self.ticks_per_day,
                )
            except Exception as exc:
                self.planner_errors.append(f"{tick_id}: {agent_key}: {exc!r}")
                continue
            if plan is None:
                continue
            actions.append(ValidatedAction(kind="create_task", params=plan.params(tick_id)))
        if not actions:
            return

        gatekeeper = self._planner_gatekeeper()
        if gatekeeper is None:
            return
        graph_version = await self._graph_version()
        ctx = GraphContext(
            root_key="planner",
            tick=tick_id,
            depth=1,
            graph_version=graph_version,
            nodes=(),
            edges=(),
            lock_tokens={},
        )
        decision = AgentDecision(
            decision_id=deterministic_uuid(
                self.session_id,
                PLANNER_TURN_NAMESPACE,
                str(tick_id),
                "planner",
                "decision",
            ),
            session_id=self.session_id,
            tick_id=tick_id,
            agent_id="planner",
            context_id=deterministic_uuid(
                self.session_id,
                PLANNER_TURN_NAMESPACE,
                str(tick_id),
                "planner",
                "context",
            ),
            action=WaitAction(type="WAIT", duration_ticks=1, rationale="daily plan"),
            rationale="daily plan",
        )
        try:
            await gatekeeper.commit_turn(
                ctx,
                decision,
                actions=tuple(actions),
                strict_graph_version=True,
                turn_namespace=PLANNER_TURN_NAMESPACE,
                lease_owner=PLANNER_LEASE_OWNER,
            )
        except TurnRejected as exc:
            self._note_conflict(exc)
            detail = f" {exc.describe()}" if exc.guard else ""
            self.planner_errors.append(f"{tick_id}: {exc.code.value}{detail}")
        except Exception as exc:
            self.planner_errors.append(repr(exc))

    async def _daily_fixture_refs(
        self,
        *,
        deadline_at: int,
        failures: list[AdapterFailure],
        replay: bool = False,
    ) -> object:
        """Fixture refs for the planner: explicit refs, else agents + adapter snapshot locations."""
        if self.fixture_refs is not None:
            return self.fixture_refs
        if replay:
            # D55 replay never calls adapter.get_world_snapshot; use cached/fallback refs.
            if self.last_fixture_refs is not None:
                return self.last_fixture_refs
            return {"agents": list(self.agents), "locations": []}
        locations: list[str] = []
        capabilities = getattr(self.adapter, "capabilities", None)
        if bool(getattr(capabilities, "supports_world_snapshot", False)):
            ok, snapshot = await self._adapter_call(
                "get_world_snapshot",
                self.adapter.get_world_snapshot,
                deadline_at=deadline_at,
                failures=failures,
            )
            if ok and snapshot is not None:
                try:
                    raw_locations = getattr(snapshot, "locations", None)
                    if isinstance(raw_locations, Mapping):
                        locations = [str(key) for key in raw_locations]
                    elif isinstance(raw_locations, Iterable) and not isinstance(
                        raw_locations, (str, bytes)
                    ):
                        locations = [str(item) for item in raw_locations]
                except Exception:
                    locations = []
        refs = {"agents": list(self.agents), "locations": locations}
        self.last_fixture_refs = refs
        return refs

    async def _planner_task_rows(self, tick_id: int, agent_key: str) -> list[Any] | None:
        """Read all tasks for one agent; ``None`` means the read failed and was recorded."""
        reader = getattr(self.repository, "open_tasks", None)
        if not callable(reader):
            return []
        try:
            rows = await reader(agent_key, statuses=_OPEN_TASK_STATUSES, limit=200)
        except TypeError:
            try:
                rows = await reader(agent_key)
            except Exception as exc:
                self.planner_errors.append(f"{tick_id}: {agent_key}: {exc!r}")
                return None
        except Exception as exc:
            self.planner_errors.append(f"{tick_id}: {agent_key}: {exc!r}")
            return None
        if rows is None:
            return []
        return list(rows)

    def _planner_gatekeeper(self) -> Any:
        runner_gatekeeper = getattr(self.turn_runner, "gatekeeper", None)
        if runner_gatekeeper is not None and hasattr(runner_gatekeeper, "commit_turn"):
            return runner_gatekeeper
        return TransactionGatekeeper(
            self.repository,  # type: ignore[arg-type]
            self.writer,  # type: ignore[arg-type]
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
            out[key] = AgentSignals(
                last_think_tick=int(row.get("last_think_tick") or 0),
                next_think_tick=int(row.get("next_think_tick") or 0),
                task_due_in=row.get("task_due_in"),
                mood_delta=float(row.get("mood_delta") or 0.0),
                co_located=int(row.get("co_located") or 0),
                social=0.5 if raw_social is None else float(raw_social),
                purpose=0.5 if raw_purpose is None else float(raw_purpose),
                in_transit=in_transit,
            )
        return out

    async def _graph_version(self) -> int:
        if self.repository is None:
            return 0
        state = await self.repository.world_state()  # type: ignore[attr-defined]
        return int(state["graph_version"])

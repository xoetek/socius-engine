"""TickEngine — deterministic tick state machine (B §2.1, §2.2).

M2 ships the OBSERVE → ACTIVATE → (turn loop) → seal skeleton with a ``WAIT`` fallback when no
inference port is wired. Retrieval/commit against the graph, System 2 and real dispatch land in
M3–M5; the loop structure, RNG and trace format are established and deterministic here.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from ..domain import (
    ActivationPlan,
    AgentDecision,
    AgentTurnReport,
    BeginTask,
    CognitiveState,
    CompleteTask,
    DispatchCommand,
    ObservationEvent,
    SpeakTo,
    TickReport,
    TurnRejected,
    ValidatedAction,
    WaitAction,
)
from ..domain.character import character_needs_tick
from ..domain.day_clock import (
    TICKS_PER_DAY,
    day_for,
    is_open_planner_task,
    plan_daily_task,
)
from ..graph.snapshot import GraphContext, GraphNode, LockToken
from ..simulation import (
    BaseEnvironmentAdapter,
    derive_seed,
    deterministic_uuid,
    monotonic_ms,
    rand_key,
    utc_now,
)
from ..telemetry import TraceWriter
from .activation import ActivationScheduler, AgentSignals
from .event_queue import EventQueue
from .gatekeeper import TransactionGatekeeper, strip_handle

__all__ = [
    "CHARACTER_LEASE_OWNER",
    "CHARACTER_TURN_NAMESPACE",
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

_OPEN_TASK_STATUSES = ("open", "in_progress", "blocked", "done", "failed", "cancelled")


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
        enable_planner: bool = True,
    ) -> None:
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
        self.enable_planner = enable_planner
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

    async def run(self, start_tick: int = 0, num_ticks: int = 1) -> list[TickReport]:
        return [await self.run_tick(tick) for tick in range(start_tick, start_tick + num_ticks)]

    async def run_tick(self, tick_id: int, *, deadline_ms: int = 5000) -> TickReport:
        started_at = utc_now()
        t0 = monotonic_ms()
        rng_seed = derive_seed(self.session_seed, tick_id)

        # OBSERVE: adapter-emitted external events join the queue before the tick is frozen.
        try:
            external = await self.adapter.drain_external_events(tick_id)
        except Exception:
            external = ()
        for raw in external:
            try:
                actor_raw = raw.get("agent_id")
                actor_text = str(actor_raw).strip() if actor_raw is not None else ""
                actor_id = actor_text or None
                summary = str(raw.get("summary") or "")
                target_ids = _normalise_target_ids(raw.get("target_ids"))
                location_raw = raw.get("location_id")
                location_text = str(location_raw).strip() if location_raw is not None else ""
                self.event_queue.ingest(
                    ObservationEvent(
                        event_id=uuid4(),
                        session_id=self.session_id,
                        tick_id=tick_id,
                        occurred_at=datetime.now(UTC),
                        kind="SYSTEM",
                        source="adapter",
                        actor_id=actor_id,
                        target_ids=target_ids,
                        location_id=location_text or None,
                        payload={"summary": summary},
                    )
                )
            except Exception:
                # A malformed adapter row must never abort the tick; keep other valid rows.
                continue
        events = await self.event_queue.freeze(tick_id)

        # ACTIVATE (deterministic, no LLM)
        signals = await self._signals(tick_id)
        if signals is None:
            plan = self.scheduler.fail_closed_plan(self.agents, self._states)
        else:
            plan = self.scheduler.activate(
                self.agents, self._states, events, tick_id, signals=signals
            )
        self._states = dict(plan.state)
        turn_order = sorted(plan.active, key=lambda agent: rand_key(rng_seed, agent))

        graph_version_before = await self._graph_version()
        # D44-T4/A5: on a day boundary the deterministic planner commits the day's tasks before
        # batch preparation and the serial turn loop, so the new tasks are visible in prompts.
        if tick_id % TICKS_PER_DAY == 0:
            await self._daily_plans(tick_id)

        reports: list[AgentTurnReport] = []
        commands: list[DispatchCommand] = []
        batch_ids: list[str] = []
        batch_partial = 0

        if self.batcher is not None and self.turn_runner is not None:
            # Round 1: retrieve + render for every ACTIVE agent, then one batched inference pass.
            prepared = []
            for agent_id in turn_order:
                if hasattr(self.turn_runner, "prepare"):
                    prepared.append(
                        await self.turn_runner.prepare(agent_id, tick_id, observations=events)
                    )
            if prepared:
                from .batching import BatchRequest

                outcome = await self.batcher.run(  # type: ignore[attr-defined]
                    tick_id,
                    [
                        BatchRequest(
                            request_id=f"{p.agent_id}:{tick_id}",
                            agent_id=p.agent_id,
                            messages=p.messages,
                            # Same structured-output contract as the serial path: without this the
                            # batched request silently drops response_format (audit round 15).
                            json_schema=AgentDecision.model_json_schema(mode="validation"),
                            seed=derive_seed(self.session_seed, tick_id, p.agent_id),
                        )
                        for p in prepared
                    ],
                )
                batch_ids.append(outcome.batch_id)
                batch_partial = outcome.partial_failures
                for index, p in enumerate(prepared):
                    item = outcome.get(f"{p.agent_id}:{tick_id}")
                    prefetched = item.content if item is not None and item.ok else None
                    result = await self.turn_runner.run_prepared(  # type: ignore[attr-defined]
                        p, prefetched=prefetched, strict_graph_version=(index == 0)
                    )
                    reports.append(result.report)
                    if result.command is not None:
                        commands.append(result.command)
        else:
            for agent_id in turn_order:
                turn_report, command = await self._turn(agent_id, tick_id, plan, events)
                reports.append(turn_report)
                if command is not None:
                    commands.append(command)

        # D39-T3: engine-initiated character dynamics for every agent (ACTIVE and ASLEEP) once
        # per tick, through the gatekeeper — never a direct write and never per-turn.
        await self._character_updates(tick_id, plan, commands)

        # COMMIT: seal the tick cursor (the tick barrier) before anything leaves the core.
        if self.writer is not None:
            await self.writer.seal_tick(tick_id)  # type: ignore[attr-defined]

        # DISPATCH: hand validated commands to the environment adapter. A failing adapter must not
        # abort the tick (the graph is already committed); it is counted and the tick is degraded.
        dispatch_failures = 0
        if commands:
            executor = getattr(self.turn_runner, "executor", None)
            if executor is not None:
                world_commands = [executor.to_world_command(c) for c in commands]
                try:
                    await self.adapter.apply_actions(tick_id, world_commands)
                except Exception:
                    dispatch_failures = len(world_commands)

        graph_version_after = await self._graph_version()
        tick_duration_ms = monotonic_ms() - t0
        degraded = any(r.degraded for r in reports) or dispatch_failures > 0

        report = TickReport(
            session_id=self.session_id,
            tick_id=tick_id,
            status="COMMIT",
            degraded=degraded,
            rng_seed=rng_seed,
            graph_version_before=graph_version_before,
            graph_version_after=graph_version_after,
            agents=tuple(reports),
            stage_ms={},
            conflicts={},
            cognitive_active=len(turn_order),
            deferred_turns=len(plan.deferred),
            activation_ratio=round(len(turn_order) / max(1, len(self.agents)), 4),
            batch_partial_failures=batch_partial,
            batch_ids=tuple(batch_ids),
            dispatch_failures=dispatch_failures,
            tick_duration_ms=tick_duration_ms,
            commands=tuple(commands),
            commit_tx_id=None,
            failure=None,
            trace_id=f"{self.session_id}:tick:{tick_id}",
            started_at=started_at,
            finished_at=utc_now(),
        )
        # System 2 (narrator): scheduled, never awaited — the tick wall clock must not depend on it.
        if self.synthesizer is not None and self.agents:
            try:
                self.synthesizer.maybe_spawn(tick_id, agent_key=self.agents[0])  # type: ignore[attr-defined]
                self.system2_calls = int(getattr(self.synthesizer, "calls", 0))
                self.system2_skipped = int(getattr(self.synthesizer, "skipped", 0))
                self.system2_committed = len(getattr(self.synthesizer, "committed", []))
                self.system2_replayed = int(getattr(self.synthesizer, "replayed", 0))
                self.system2_rejected = len(getattr(self.synthesizer, "rejected", []))
                self.system2_errors = len(getattr(self.synthesizer, "errors", []))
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

    async def _turn(
        self,
        agent_id: str,
        tick_id: int,
        plan: ActivationPlan,
        observations: Sequence[ObservationEvent] = (),
    ) -> tuple[AgentTurnReport, DispatchCommand | None]:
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
            )

        result = await self.turn_runner.run(  # type: ignore[attr-defined]
            agent_id, tick_id, observations=observations
        )
        report: AgentTurnReport = result.report
        command: DispatchCommand | None = result.command
        return report, command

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
                self.character_errors.append(f"{agent_key}: {exc.code.value}")

    def _character_gatekeeper(self) -> Any:
        runner_gatekeeper = getattr(self.turn_runner, "gatekeeper", None)
        if runner_gatekeeper is not None and hasattr(runner_gatekeeper, "commit_turn"):
            return runner_gatekeeper
        return TransactionGatekeeper(
            self.repository,  # type: ignore[arg-type]
            self.writer,  # type: ignore[arg-type]
        )

    async def _daily_plans(self, tick_id: int) -> None:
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

        day = day_for(tick_id)
        fixture_refs = await self._daily_fixture_refs()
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
            self.planner_errors.append(f"{tick_id}: {exc.code.value}")
        except Exception as exc:
            self.planner_errors.append(repr(exc))

    async def _daily_fixture_refs(self) -> object:
        """Fixture refs for the planner: explicit refs, else agents + adapter snapshot locations."""
        if self.fixture_refs is not None:
            return self.fixture_refs
        locations: list[str] = []
        capabilities = getattr(self.adapter, "capabilities", None)
        if bool(getattr(capabilities, "supports_world_snapshot", False)):
            try:
                snapshot = await self.adapter.get_world_snapshot()
                raw_locations = getattr(snapshot, "locations", None)
                if isinstance(raw_locations, Mapping):
                    locations = [str(key) for key in raw_locations]
                elif isinstance(raw_locations, Iterable) and not isinstance(
                    raw_locations, (str, bytes)
                ):
                    locations = [str(item) for item in raw_locations]
            except Exception:
                locations = []
        return {"agents": list(self.agents), "locations": locations}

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
            out[key] = AgentSignals(
                last_think_tick=int(row.get("last_think_tick") or 0),
                next_think_tick=int(row.get("next_think_tick") or 0),
                task_due_in=row.get("task_due_in"),
                mood_delta=float(row.get("mood_delta") or 0.0),
                co_located=int(row.get("co_located") or 0),
                social=0.5 if raw_social is None else float(raw_social),
                purpose=0.5 if raw_purpose is None else float(raw_purpose),
            )
        return out

    async def _graph_version(self) -> int:
        if self.repository is None:
            return 0
        state = await self.repository.world_state()  # type: ignore[attr-defined]
        return int(state["graph_version"])

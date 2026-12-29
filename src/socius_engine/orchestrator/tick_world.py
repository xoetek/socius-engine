"""World-side tick phases: ambient beats, character needs and daily plans."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from ..domain import (
    ActivationPlan,
    AdapterFailure,
    AgentDecision,
    BeginTask,
    CompleteTask,
    DispatchCommand,
    SpeakTo,
    TurnRejected,
    ValidatedAction,
    WaitAction,
)
from ..domain.character import character_needs_tick
from ..domain.day_clock import (
    day_for,
    is_night,
    is_open_planner_task,
    plan_daily_task,
)
from ..graph.snapshot import GraphContext, GraphNode, LockToken
from ..simulation import derive_seed, deterministic_uuid, make_rng
from .gatekeeper import TransactionGatekeeper, strip_handle
from .tick_base import _TickEngineBase
from .tick_constants import (
    AMBIENT_LEASE_OWNER,
    AMBIENT_OFFSET,
    AMBIENT_TURN_NAMESPACE,
    CHARACTER_LEASE_OWNER,
    CHARACTER_TURN_NAMESPACE,
    PLANNER_LEASE_OWNER,
    PLANNER_TURN_NAMESPACE,
)
from .tick_constants import (
    OPEN_TASK_STATUSES as _OPEN_TASK_STATUSES,
)

__all__ = ["TickWorldMixin"]


class TickWorldMixin(_TickEngineBase):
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
        # D97: derive the night flag once per tick from the configured clock + night window.
        night = is_night(
            tick_id,
            ticks_per_day=self.ticks_per_day,
            night_start_hour=self.night_start_hour,
            night_end_hour=self.night_end_hour,
        )

        for agent_key in sorted(self._living_agents()):
            core = await self.repository.agent_core(agent_key)
            props = core.get("agent") if isinstance(core, Mapping) else None
            if not isinstance(props, Mapping):
                continue
            if str(props.get("status") or "") == "dead" or props.get("died_tick") is not None:
                self._dead_agents.add(agent_key)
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
                is_night=night,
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
        for agent_key in sorted(self._living_agents()):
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

    @staticmethod
    def _snapshot_entry_name(entry: object) -> str | None:
        """D80: display name of a snapshot mapping entry when it is a non-empty string."""
        if isinstance(entry, Mapping):
            name = entry.get("name")
            if isinstance(name, str) and name.strip():
                return name.strip()
        return None

    @classmethod
    def _planner_ref(cls, key: str, name: str | None) -> object:
        """D80: planner ref as ``{'key': k, 'name': name}`` when named, else the bare key.

        The record stays JSON-safe (plain strings in a dict) because the session manifest
        stores ``last_fixture_refs``.
        """
        if name:
            return {"key": key, "name": name}
        return key

    async def _daily_fixture_refs(
        self,
        *,
        deadline_at: int,
        failures: list[AdapterFailure],
        replay: bool = False,
    ) -> object:
        """Fixture refs for the planner: explicit refs, else agents + adapter snapshot locations.

        D80: when the adapter world snapshot carries display names, each agent/location ref is
        supplied as ``{'key': key, 'name': name}`` so the planner's task titles use display
        names while ``plan.target`` stays the raw key; unnamed entries stay bare key strings.
        """
        if self.fixture_refs is not None:
            return self.fixture_refs
        if replay:
            # D55 replay never calls adapter.get_world_snapshot; use cached/fallback refs.
            if self.last_fixture_refs is not None:
                return self.last_fixture_refs
            return {"agents": list(self.agents), "locations": []}
        agents: list[object] = list(self.agents)
        locations: list[object] = []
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
                    raw_agents = getattr(snapshot, "agents", None)
                    if isinstance(raw_agents, Mapping):
                        agents = [
                            self._planner_ref(
                                str(agent_key),
                                self._snapshot_entry_name(raw_agents.get(agent_key)),
                            )
                            for agent_key in self.agents
                        ]
                    raw_locations = getattr(snapshot, "locations", None)
                    if isinstance(raw_locations, Mapping):
                        locations = [
                            self._planner_ref(
                                str(key), self._snapshot_entry_name(raw_locations[key])
                            )
                            for key in raw_locations
                        ]
                    elif isinstance(raw_locations, Iterable) and not isinstance(
                        raw_locations, (str, bytes)
                    ):
                        locations = [str(item) for item in raw_locations]
                except Exception:
                    agents = list(self.agents)
                    locations = []
        refs = {"agents": agents, "locations": locations}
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

"""Public embedding API for the deterministic simulation kernel.

:class:`SociusEngine` is a thin facade over the same ``TickEngine`` / ``GraphRepository`` /
``Writer`` / environment-adapter seam used by the product CLI (``socius run``). It is not a second
engine: wiring, validation, gatekeeping and the deterministic digest are identical, so a mock run
driven through the API produces the same ticks and digests as ``socius run --mock``.

Reference host loop
-------------------
:func:`run_reference_host_loop` is the documented "embed the kernel" entry point; the same loop can
be driven tick by tick::

    import asyncio

    from socius_engine.api import (
        create_engine,
        load_adapter,
        register_adapter,
        run_reference_host_loop,
    )

    async def main() -> None:
        # Built-ins: "scripted" (default) and "null"; custom adapters can be registered by
        # name, loaded from an entry point (group "socius_engine.adapters"), or loaded by an
        # explicit "module:Class" path.
        register_adapter("my-adapter", MyAdapter)
        adapter = load_adapter("my-adapter")

        engine = await create_engine(
            adapter="my-adapter",
            scenario="demo",
            seed=42,
            mock=True,
        )
        async with engine:
            # Tick by tick: next_tick starts at 0 and advances after every run_tick().
            report = await engine.run_tick()
            print(report.tick_id, report.deterministic_digest())
            print(len(engine.reports), len(engine.commands), len(engine.world_commands))

            # Or run a block of ticks from the current next_tick.
            await engine.run(2)

        reports = await run_reference_host_loop(ticks=2, seed=42)

    asyncio.run(main())

:func:`create_engine` accepts settings, a fixture (``WorldFixture``, mapping, JSON path or a
scenario name resolved through the CLI helper), an adapter spec/instance, inference overrides and
the same batching/System 2 options as the CLI. :func:`seed_world` performs admin-side migrations,
role-user provisioning and fixture seeding without printing.
"""

from __future__ import annotations

import inspect
import json
from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from contextlib import suppress
from pathlib import Path
from typing import Any, cast
from uuid import UUID

from pydantic import TypeAdapter, ValidationError

from ..config import Settings, get_settings
from ..domain import (
    AgentAction,
    AgentDecision,
    AgentTurnReport,
    DispatchCommand,
    ExternalEventReceipt,
    ExternalEventRecord,
    IngressReason,
    PlayerReceipt,
    PlayerTurn,
    SpeakTo,
    TickReport,
    WorldFixture,
)
from ..domain.day_clock import (
    DAYS_PER_YEAR,
    NIGHT_END_HOUR,
    NIGHT_START_HOUR,
    TICKS_PER_DAY,
    ClockConfig,
    validate_days_per_year,
    validate_night_window,
    validate_ticks_per_day,
)
from ..graph import (
    GraphRAGRetriever,
    GraphRepository,
    MigrationRunner,
    Neo4jConnection,
    RoleConnections,
    Writer,
    load_fixture,
    open_role_connections,
    provision_role_users,
)
from ..graph.maintenance import reset_world, world_is_empty
from ..inference import InferenceClient, MockInference, build_inference
from ..orchestrator import (
    S2_BUDGET,
    ActionExecutor,
    ActivationScheduler,
    BatchCoordinator,
    ContextBuilder,
    EventQueue,
    MemorySynthesizer,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from ..orchestrator.gatekeeper import S2_LEASE_OWNER, S2_TURN_NAMESPACE
from ..orchestrator.turn import INTERACTIVE_MAX_ATTEMPTS, MAX_ATTEMPTS
from ..simulation import (
    AdapterCapabilities,
    AgentId,
    BaseEnvironmentAdapter,
    Observation,
    Tick,
    WorldCommand,
    WorldSnapshot,
    deterministic_uuid,
)
from ..telemetry import TraceWriter
from .adapter_loading import AdapterInfo, _load_adapter_with_info
from .binding import (
    ClientBindingRegistry,
    Player,
    validate_client_bindings,
)
from .driver_lock import DriverLock
from .mock import AgentMockInference
from .session import (
    SESSION_BUNDLE_VERSION,
    ClientBinding,
    SessionError,
    SessionIntegrityError,
    SessionManifest,
    SessionTickDigest,
    fixture_sha256,
    prompt_manifest_sha256,
    read_session_bundle,
    session_trace_path,
    validate_session_id,
    write_session_bundle,
)
from .view import iter_trace_reports

__all__ = [
    "DEFAULT_MAX_INGRESS_OUTCOME_JOURNAL",
    "DEFAULT_MAX_PENDING_EXTERNAL_EVENTS",
    "SociusEngine",
    "create_engine",
    "run_reference_host_loop",
    "seed_world",
]

# D58-D4: bounded pending host-ingress queue; overflow is an explicit ``deferred`` receipt.
DEFAULT_MAX_PENDING_EXTERNAL_EVENTS = 64
# D58-D4: bounded per-tick receipt journal (receipts are always returned synchronously; receipts
# beyond the journal bound are counted in TickReport.ingress_outcomes_suppressed).
DEFAULT_MAX_INGRESS_OUTCOME_JOURNAL = 128


class _RecordingAdapter:
    """Adapter proxy that records every dispatched :class:`WorldCommand`.

    Delegates the complete :class:`BaseEnvironmentAdapter` protocol to the wrapped adapter while
    preserving command order. The public engine keeps exposing the original adapter.
    """

    def __init__(self, adapter: BaseEnvironmentAdapter) -> None:
        self._adapter = adapter
        self._commands: list[WorldCommand] = []

    @property
    def capabilities(self) -> AdapterCapabilities:
        return self._adapter.capabilities

    async def initialize_world(self, world: Mapping[str, Any], *, seed: int) -> WorldSnapshot:
        return await self._adapter.initialize_world(world, seed=seed)

    async def get_observations(
        self, tick: Tick, *, agent_ids: Sequence[AgentId] | None = None
    ) -> Sequence[Observation]:
        return await self._adapter.get_observations(tick, agent_ids=agent_ids)

    async def apply_actions(self, tick: Tick, commands: Sequence[WorldCommand]) -> Sequence[str]:
        self._commands.extend(commands)
        return await self._adapter.apply_actions(tick, commands)

    async def get_world_snapshot(self) -> WorldSnapshot:
        return await self._adapter.get_world_snapshot()

    async def on_tick_end(self, tick: Tick, *, committed: Sequence[WorldCommand]) -> None:
        await self._adapter.on_tick_end(tick, committed=committed)

    async def drain_external_events(self, tick: Tick) -> Sequence[Mapping[str, Any]]:
        return await self._adapter.drain_external_events(tick)

    async def close(self) -> None:
        await self._adapter.close()

    def reset(self) -> None:
        """D55 session rewind: drop recorded world commands before replaying ticks."""
        self._commands.clear()

    @property
    def recorded_world_commands(self) -> tuple[WorldCommand, ...]:
        return tuple(self._commands)


def _normalise_external_target_ids(value: object) -> list[str]:
    """Host external-event targets: a string or sequence, stripped, empty entries dropped."""
    if value is None:
        return []
    if isinstance(value, str):
        candidates: list[object] = [value]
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
    return out


def _jsonable(value: object) -> Any | None:
    """Round-trip a value through JSON so a manifest field is always JSON-safe."""
    if value is None:
        return None
    dump = getattr(value, "model_dump", None)
    if callable(dump):
        with suppress(Exception):
            value = dump(mode="json")
    try:
        return json.loads(json.dumps(value, ensure_ascii=False))
    except (TypeError, ValueError):
        try:
            return json.loads(json.dumps(value, ensure_ascii=False, default=str))
        except (TypeError, ValueError):
            return None


async def _close_resource(resource: object | None) -> None:
    """Close a resource that has a sync or async ``close`` method; no-op otherwise."""
    if resource is None:
        return
    closer = getattr(resource, "close", None)
    if not callable(closer):
        return
    close_fn = cast(Callable[[], object], closer)
    result = close_fn()
    if inspect.isawaitable(result):
        await cast(Awaitable[object], result)


class SociusEngine:
    """Facade over the kernel wiring: drive ticks and read reports/commands.

    Construct it through :func:`create_engine`; :meth:`run_tick`, :meth:`run`,
    :meth:`inspect_adapter` and :meth:`close` form the public host surface. The engine is an async
    context manager and exposes the original ``adapter`` alongside accumulated ``reports``,
    ``commands`` and dispatched ``world_commands``.
    """

    def __init__(
        self,
        *,
        settings: Settings,
        fixture: WorldFixture,
        adapter: BaseEnvironmentAdapter,
        adapter_info: AdapterInfo,
        session_id: str,
        next_tick: int,
        tick_engine: TickEngine,
        recording_adapter: _RecordingAdapter,
        trace: TraceWriter,
        seed: int,
        roles: RoleConnections | None = None,
        inference: object | None = None,
        synthesizer: object | None = None,
        system2: object | None = None,
        interactive: bool = False,
        interactive_system2_every: int | None = None,
        batch_size: int = 1,
        depth: int = 2,
        system2_enabled: bool = False,
        system2_every: int = 10,
        max_pending_external_events: int = DEFAULT_MAX_PENDING_EXTERNAL_EVENTS,
        driver_lock: DriverLock | None = None,
    ) -> None:
        if (
            isinstance(max_pending_external_events, bool)
            or not isinstance(max_pending_external_events, int)
            or max_pending_external_events < 1
        ):
            raise ValueError("max_pending_external_events must be a positive int")
        session_id = validate_session_id(session_id)
        # D58-D2: exactly one writer per session trace (in-process guard + advisory lock file).
        # create_engine acquires the lock early (before roles/trace); direct construction takes it
        # here. Either way exactly one DriverLock is owned and released by close().
        self._driver_lock = (
            driver_lock
            if driver_lock is not None
            else DriverLock.acquire(trace.path, session_id=session_id)
        )
        self.settings = settings
        self.fixture = fixture
        self.adapter = adapter
        self.session_id = session_id
        self.next_tick = next_tick
        self._seed = seed
        self._interactive = bool(interactive)
        self.interactive_system2_every = interactive_system2_every
        self.batch_size = batch_size
        self.depth = depth
        self.system2_enabled = bool(system2_enabled)
        self.system2_every = system2_every
        self._adapter_info = adapter_info
        self._tick_engine = tick_engine
        self._recording_adapter = recording_adapter
        self._trace = trace
        self._roles = roles
        self._inference = inference
        self._synthesizer = synthesizer
        self._system2 = system2
        self._reports: list[TickReport] = []
        self._commands: list[DispatchCommand] = []
        self._pending_external: list[dict[str, Any]] = []
        self._pending_outcomes: list[ExternalEventReceipt] = []
        self._pending_outcomes_suppressed = 0
        # D59: queued human participant inputs (target_tick, PlayerTurn); never applied mid-tick.
        self._pending_player: list[tuple[int, PlayerTurn]] = []
        # D59-R2: synchronous admission reservations held across the validator await
        # (target_tick, kind, agent_id, decision_id); released in a finally after validation.
        self._player_reservations: list[tuple[int, str, str, UUID]] = []
        self._tick_in_flight = False
        self._in_flight_tick: int | None = None
        self._max_pending_external_events = max_pending_external_events
        self._max_outcome_journal = max(
            DEFAULT_MAX_INGRESS_OUTCOME_JOURNAL, max_pending_external_events * 4
        )
        self._known_agents = frozenset(agent.key for agent in fixture.agents)
        self._bindings = ClientBindingRegistry(known_agents=self._known_agents)
        self._ingress_idempotency: dict[tuple[str | None, str], ExternalEventReceipt] = {}
        try:
            self._load_idempotency_from_trace(trace.path)
        except BaseException:
            self._driver_lock.release()
            raise
        self._last_session_dir: Path | None = None
        self._closed = False

    @property
    def tick_engine(self) -> TickEngine:
        """The underlying :class:`TickEngine` (read-only access for advanced hosts)."""
        return self._tick_engine

    @property
    def ticks_per_day(self) -> int:
        """Configured day-clock length (single source of truth: the :class:`TickEngine`)."""
        return self._tick_engine.ticks_per_day

    @property
    def days_per_year(self) -> int:
        """Configured calendar year length (D96, single source of truth: the TickEngine)."""
        return self._tick_engine.days_per_year

    @property
    def night_start_hour(self) -> int:
        """Configured night-window start hour (D96, inclusive)."""
        return self._tick_engine.night_start_hour

    @property
    def night_end_hour(self) -> int:
        """Configured night-window end hour (D96, exclusive)."""
        return self._tick_engine.night_end_hour

    @property
    def clock_config(self) -> ClockConfig:
        """Read-only logical clock configuration shared by reports and host views (D96)."""
        return self._tick_engine.clock_config

    @property
    def interactive(self) -> bool:
        """True when the explicit D55 interactive profile is active (default off)."""
        return self._interactive

    @property
    def seed(self) -> int:
        """The session seed this engine was constructed with."""
        return self._seed

    @property
    def trace_path(self) -> Path:
        """The session trace JSONL this engine (and its driver lock) is anchored to."""
        return Path(self._trace.path)

    @property
    def bindings(self) -> tuple[ClientBinding, ...]:
        """D58-D5: active client->agent control bindings (sorted by ``client_id``)."""
        return self._bindings.bindings

    @property
    def max_pending_external_events(self) -> int:
        """D58-D4: bounded pending host-ingress queue capacity."""
        return self._max_pending_external_events

    def bind_client(self, client_id: str, agent_id: str) -> ClientBinding:
        """Bind one client to one agent (one client per agent, one agent per client)."""
        return self._bindings.bind_client(client_id, agent_id)

    def unbind(self, client_id: str) -> ClientBinding | None:
        """Release ``client_id``'s agent binding (no-op for a spectator/unbound client)."""
        return self._bindings.unbind(client_id)

    def binding_for_client(self, client_id: str) -> str | None:
        """The agent bound to ``client_id``, or ``None`` (spectator/unbound)."""
        return self._bindings.binding_for_client(client_id)

    def client_for_agent(self, agent_id: str) -> str | None:
        """The client controlling ``agent_id``, or ``None`` (unbound)."""
        return self._bindings.client_for_agent(agent_id)

    def player_for_client(self, client_id: str) -> Player | None:
        """D59-D1: the bound human Player record for ``client_id``, or ``None`` (spectator)."""
        return self._bindings.player_for_client(client_id)

    @property
    def players(self) -> tuple[Player, ...]:
        """D59-D1: active bound human players (sorted by player/client id)."""
        return self._bindings.players

    def _player_queue_status(self) -> tuple[int, str]:
        """Target tick + queue status for a submission arriving now (D59-D6)."""
        if self._tick_in_flight and self._in_flight_tick is not None:
            return self._in_flight_tick + 1, "queued"
        return self.next_tick, "accepted"

    def _player_binding(
        self,
        kind: str,
        client_id: object,
        *,
        expected_agent_id: str | None = None,
    ) -> tuple[str, str, PlayerReceipt | None]:
        """Validate a player submission's client binding (unbound/wrong agent typed reject)."""
        raw_id = client_id if isinstance(client_id, str) else str(client_id)
        if (
            not isinstance(client_id, str)
            or not client_id
            or client_id != client_id.strip()
            or len(client_id) > 128
        ):
            return (
                raw_id,
                "",
                PlayerReceipt(
                    kind=kind,
                    player_id=raw_id[:128] or "?",
                    agent_id="",
                    status="rejected",
                    reason="invalid_client_id",
                ),
            )
        bound = self._bindings.binding_for_client(client_id)
        if bound is None:
            return (
                client_id,
                "",
                PlayerReceipt(
                    kind=kind,
                    player_id=client_id,
                    agent_id="",
                    status="rejected",
                    reason="unbound_client",
                ),
            )
        if expected_agent_id is not None and expected_agent_id != bound:
            return (
                client_id,
                bound,
                PlayerReceipt(
                    kind=kind,
                    player_id=client_id,
                    agent_id=bound,
                    status="rejected",
                    reason="binding_mismatch",
                ),
            )
        return client_id, bound, None

    async def submit_player_message(
        self,
        client_id: str,
        target_agent_id: str,
        message: object,
        *,
        private: bool = False,
        introduces_as: str | None = None,
    ) -> PlayerReceipt:
        """D59-D2/D94-D2: queue a human dialogue event for the next tick (player actor, never an
        Agent).

        The message is validated now against the bound agent's snapshot through the same
        Grammar + Semantic validators (typed rejection with the validator code); accepted input
        is queued and committed at the next tick boundary (never applied mid-tick). ``private``
        selects ``visibility='PRIVATE'`` with ``owner_id`` = listener and no witness edges.
        ``introduces_as`` (optional, 1..40 validated) claims the human's name in the same speech
        event so listeners/witnesses learn it through per-observer ``CALLS`` claims; when it is
        supplied the deterministic decision/context ids include it as an extra input part (ids
        with ``introduces_as=None`` stay byte-identical to pre-D94).
        """
        player_id, agent_id, rejection = self._player_binding("dialogue", client_id)
        if rejection is not None:
            return rejection
        target_tick, queue_status = self._player_queue_status()
        target_text = target_agent_id if isinstance(target_agent_id, str) else str(target_agent_id)
        message_text = message if isinstance(message, str) else str(message)
        plain_target = target_text.strip()
        extra_parts: tuple[str, ...] = (
            ("introduces_as", str(introduces_as)) if introduces_as is not None else ()
        )
        decision_id = deterministic_uuid(
            self.session_id,
            "player-talk",
            str(target_tick),
            player_id,
            plain_target,
            "private" if private else "public",
            message_text,
            *extra_parts,
            "decision",
        )
        context_id = deterministic_uuid(
            self.session_id,
            "player-talk",
            str(target_tick),
            player_id,
            plain_target,
            "private" if private else "public",
            message_text,
            *extra_parts,
            "context",
        )
        decision_uuid = UUID(decision_id)
        context_uuid = UUID(context_id)
        if any(
            tick == target_tick and turn.kind == "dialogue" and turn.decision_id == decision_uuid
            for tick, turn in self._pending_player
        ) or any(
            res_tick == target_tick and res_kind == "dialogue" and res_decision == decision_uuid
            for res_tick, res_kind, _res_agent, res_decision in self._player_reservations
        ):
            return PlayerReceipt(
                kind="dialogue",
                player_id=player_id,
                agent_id=agent_id,
                status="rejected",
                reason="duplicate_pending",
                target_tick=target_tick,
                decision_id=decision_uuid,
                context_id=context_uuid,
            )
        if (
            len(self._pending_player) + len(self._player_reservations)
            >= self._max_pending_external_events
        ):
            return PlayerReceipt(
                kind="dialogue",
                player_id=player_id,
                agent_id=agent_id,
                status="deferred",
                reason="queue_full",
                target_tick=target_tick,
                decision_id=decision_uuid,
                context_id=context_uuid,
            )
        runner = getattr(self._tick_engine, "turn_runner", None)
        validator = getattr(runner, "validate_player_dialogue", None)
        if not callable(validator):
            return PlayerReceipt(
                kind="dialogue",
                player_id=player_id,
                agent_id=agent_id,
                status="rejected",
                reason="validator_unavailable",
                target_tick=target_tick,
                decision_id=decision_uuid,
                context_id=context_uuid,
            )
        reservation = (target_tick, "dialogue", agent_id, decision_uuid)
        self._player_reservations.append(reservation)
        try:
            validation = await validator(
                agent_id=agent_id,
                tick_id=target_tick,
                player_id=player_id,
                target_agent_id=target_text,
                message=message,
                decision_id=decision_uuid,
                context_id=context_uuid,
                private=private,
                introduces_as=introduces_as,
            )
            if validation.decision is None or validation.ctx is None:
                return PlayerReceipt(
                    kind="dialogue",
                    player_id=player_id,
                    agent_id=agent_id,
                    status="rejected",
                    reason=validation.code or "E_SCHEMA_TYPE",
                    detail=(validation.detail or "")[:400] or None,
                    target_tick=target_tick,
                    decision_id=decision_uuid,
                    context_id=context_uuid,
                )
            turn = PlayerTurn(
                kind="dialogue",
                player_id=player_id,
                agent_id=agent_id,
                action=validation.decision.action,
                private=private,
                decision_id=decision_uuid,
                context_id=context_uuid,
            )
            self._pending_player.append((target_tick, turn))
            return PlayerReceipt(
                kind="dialogue",
                player_id=player_id,
                agent_id=agent_id,
                status=queue_status,
                queued=True,
                target_tick=target_tick,
                decision_id=decision_uuid,
                context_id=context_uuid,
            )
        finally:
            self._player_reservations.remove(reservation)

    async def submit_player_action(
        self,
        client_id: str,
        action: AgentAction | Mapping[str, Any],
        *,
        agent_id: str | None = None,
        private: bool = False,
    ) -> PlayerReceipt:
        """D59-D3: queue an ordinary validated agent action for the bound agent (possession).

        The action is validated now through the full SemanticValidator chain (same validator,
        references, conditions and affordances as the bound agent) and committed at the next tick
        boundary in place of the agent's own S1 turn under the ``player`` namespace/lease owner.
        ``private=True`` is accepted only for ``SPEAK_TO`` (D59-D4 private scope).
        """
        player_id, bound_agent, rejection = self._player_binding(
            "action", client_id, expected_agent_id=agent_id
        )
        if rejection is not None:
            return rejection
        target_tick, queue_status = self._player_queue_status()
        if not isinstance(action, (dict,)) and not hasattr(action, "model_dump"):
            return PlayerReceipt(
                kind="action",
                player_id=player_id,
                agent_id=bound_agent,
                status="rejected",
                reason="E_SCHEMA_TYPE",
                detail="action must be an AgentAction or mapping",
                target_tick=target_tick,
            )
        action_adapter: Any = TypeAdapter(cast(Any, AgentAction))
        if isinstance(action, Mapping):
            try:
                parsed_action: Any = action_adapter.validate_python(dict(action))
            except ValidationError as exc:
                errors = exc.errors()
                first: Any = errors[0] if errors else {}
                reason = (
                    "E_SCHEMA_MISSING_FIELD" if first.get("type") == "missing" else "E_SCHEMA_TYPE"
                )
                return PlayerReceipt(
                    kind="action",
                    player_id=player_id,
                    agent_id=bound_agent,
                    status="rejected",
                    reason=reason,
                    detail=str(first.get("msg", "invalid action"))[:400],
                    target_tick=target_tick,
                )
        else:
            try:
                parsed_action = action_adapter.validate_python(action)
            except ValidationError as exc:
                errors = exc.errors()
                first = errors[0] if errors else {}
                return PlayerReceipt(
                    kind="action",
                    player_id=player_id,
                    agent_id=bound_agent,
                    status="rejected",
                    reason=(
                        "E_SCHEMA_MISSING_FIELD"
                        if first.get("type") == "missing"
                        else "E_SCHEMA_TYPE"
                    ),
                    detail=str(first.get("msg", "invalid action"))[:400],
                    target_tick=target_tick,
                )
        if private and not isinstance(parsed_action, SpeakTo):
            return PlayerReceipt(
                kind="action",
                player_id=player_id,
                agent_id=bound_agent,
                status="rejected",
                reason="E_SCHEMA_TYPE",
                detail="private scope requires SPEAK_TO",
                target_tick=target_tick,
            )
        action_text = json.dumps(
            parsed_action.model_dump(mode="json"),
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        decision_id = deterministic_uuid(
            self.session_id,
            "player",
            str(target_tick),
            bound_agent,
            player_id,
            "private" if private else "public",
            action_text,
            "decision",
        )
        context_id = deterministic_uuid(
            self.session_id,
            "player",
            str(target_tick),
            bound_agent,
            player_id,
            "private" if private else "public",
            action_text,
            "context",
        )
        decision_uuid = UUID(decision_id)
        context_uuid = UUID(context_id)
        if any(
            tick == target_tick and turn.kind == "action" and turn.agent_id == bound_agent
            for tick, turn in self._pending_player
        ) or any(
            res_tick == target_tick and res_kind == "action" and res_agent == bound_agent
            for res_tick, res_kind, res_agent, _res_decision in self._player_reservations
        ):
            return PlayerReceipt(
                kind="action",
                player_id=player_id,
                agent_id=bound_agent,
                status="rejected",
                reason="pending_conflict",
                detail="one player action per agent per tick",
                target_tick=target_tick,
                decision_id=decision_uuid,
                context_id=context_uuid,
            )
        if (
            len(self._pending_player) + len(self._player_reservations)
            >= self._max_pending_external_events
        ):
            return PlayerReceipt(
                kind="action",
                player_id=player_id,
                agent_id=bound_agent,
                status="deferred",
                reason="queue_full",
                target_tick=target_tick,
                decision_id=decision_uuid,
                context_id=context_uuid,
            )
        runner = getattr(self._tick_engine, "turn_runner", None)
        validator = getattr(runner, "validate_player_action", None)
        if not callable(validator):
            return PlayerReceipt(
                kind="action",
                player_id=player_id,
                agent_id=bound_agent,
                status="rejected",
                reason="validator_unavailable",
                target_tick=target_tick,
                decision_id=decision_uuid,
                context_id=context_uuid,
            )
        reservation = (target_tick, "action", bound_agent, decision_uuid)
        self._player_reservations.append(reservation)
        try:
            validation = await validator(
                agent_id=bound_agent,
                tick_id=target_tick,
                action=parsed_action,
                decision_id=decision_uuid,
                context_id=context_uuid,
                private=private,
            )
            if validation.decision is None or validation.ctx is None:
                return PlayerReceipt(
                    kind="action",
                    player_id=player_id,
                    agent_id=bound_agent,
                    status="rejected",
                    reason=validation.code or "E_SCHEMA_TYPE",
                    detail=(validation.detail or "")[:400] or None,
                    target_tick=target_tick,
                    decision_id=decision_uuid,
                    context_id=context_uuid,
                )
            turn = PlayerTurn(
                kind="action",
                player_id=player_id,
                agent_id=bound_agent,
                action=parsed_action,
                private=private,
                decision_id=decision_uuid,
                context_id=context_uuid,
            )
            self._pending_player.append((target_tick, turn))
            return PlayerReceipt(
                kind="action",
                player_id=player_id,
                agent_id=bound_agent,
                status=queue_status,
                queued=True,
                target_tick=target_tick,
                decision_id=decision_uuid,
                context_id=context_uuid,
            )
        finally:
            self._player_reservations.remove(reservation)

    @property
    def reports(self) -> tuple[TickReport, ...]:
        """All tick reports produced by this engine so far, in order."""
        return tuple(self._reports)

    @property
    def commands(self) -> tuple[DispatchCommand, ...]:
        """All committed dispatch commands from the reports so far, in order."""
        return tuple(self._commands)

    @property
    def world_commands(self) -> tuple[WorldCommand, ...]:
        """All :class:`WorldCommand`s passed to the adapter's ``apply_actions``, in order."""
        return self._recording_adapter.recorded_world_commands

    def _remember_outcome(self, receipt: ExternalEventReceipt) -> ExternalEventReceipt:
        if len(self._pending_outcomes) < self._max_outcome_journal:
            self._pending_outcomes.append(receipt)
        else:
            self._pending_outcomes_suppressed += 1
        return receipt

    def _remember_event_records(self, records: Iterable[ExternalEventRecord]) -> None:
        """Update the durable in-memory idempotency ledger from accepted record evidence."""
        for record in records:
            if record.idempotency_key is None:
                continue
            key = (record.client_id, record.idempotency_key)
            self._ingress_idempotency[key] = ExternalEventReceipt(
                status="accepted",
                client_id=record.client_id,
                idempotency_key=record.idempotency_key,
                event_id=record.event_id,
                tick_id=record.tick_id,
            )

    def _load_idempotency_from_trace(self, path: Path) -> None:
        """Reconnect (D58-D6): rebuild accepted ``(client_id, key)`` ids from the existing trace."""
        if not path.exists():
            return
        for report in iter_trace_reports(path):
            self._remember_event_records(report.external_events)

    @staticmethod
    def _normalise_ingress_identity(
        value: object,
    ) -> tuple[str | None, bool]:
        """Return ``(normalised_value, valid)`` for an optional client id / idempotency key."""
        if value is None:
            return None, True
        if not isinstance(value, str):
            return None, False
        text = value.strip()
        if not text or len(text) > 128:
            return text or None, False
        return text, True

    def submit_external_event(
        self,
        event: Mapping[str, Any] | None = None,
        *,
        summary: str | None = None,
        actor_id: str | None = None,
        target_ids: Sequence[str] = (),
        location_id: str | None = None,
        client_id: str | None = None,
        idempotency_key: str | None = None,
    ) -> ExternalEventReceipt:
        """Queue host/player input for the next live tick (D55; delivered via D54 ingress).

        Accepts either a mapping with allowed keys ``summary``/``actor_id``/``agent_id``/
        ``target_ids``/``location_id`` or the ``summary=`` keyword (one is required). The row is
        normalised to the D54 adapter-row shape and consumed by the next live ``step()``/``run_tick``
        through the deterministic recorded-ingress path (deterministic id, tick-derived
        ``occurred_at``, digest-excluded).

        D58-D4: ``client_id`` and ``idempotency_key`` are optional submission attributes (never an
        ``Agent``). Every submission returns an :class:`ExternalEventReceipt` with status
        ``accepted`` / ``duplicate`` / ``rejected`` / ``deferred`` and a typed reason for the
        non-accepted outcomes; receipts are also attached to the next tick report as
        ``TickReport.ingress_outcomes``. The pending queue is bounded by
        :attr:`max_pending_external_events`; overflow is an explicit ``deferred`` receipt and is
        never a silent drop. Same ``(client_id, idempotency_key)`` as an accepted submission is a
        ``duplicate`` returning the original event identity and never queues a second event;
        accepted rows carry ``client_id``/``idempotency_key`` into the recorded evidence.
        """
        allowed = {"summary", "actor_id", "agent_id", "target_ids", "location_id"}
        if event is not None:
            if not isinstance(event, Mapping):
                raise ValueError("event must be a mapping")
            unknown = sorted(set(event) - allowed)
            if unknown:
                raise ValueError(f"unknown external event field(s): {', '.join(unknown)}")
        if event is None and summary is None:
            raise ValueError("submit_external_event requires an event mapping or summary=")

        if event is not None:
            raw_actor = event.get("actor_id")
            if raw_actor is None:
                raw_actor = event.get("agent_id")
            raw_summary = event.get("summary")
            raw_targets = event.get("target_ids", ())
            raw_location = event.get("location_id")
            if raw_summary is None and summary is not None:
                raw_summary = summary
            if raw_actor is None and actor_id is not None:
                raw_actor = actor_id
            if "target_ids" not in event and target_ids:
                raw_targets = target_ids
            if raw_location is None and location_id is not None:
                raw_location = location_id
        else:
            raw_actor = actor_id
            raw_summary = summary
            raw_targets = target_ids
            raw_location = location_id

        actor = None if raw_actor is None else (str(raw_actor).strip() or None)
        location = None if raw_location is None else (str(raw_location).strip() or None)

        normalised_client, client_valid = self._normalise_ingress_identity(client_id)
        normalised_key, key_valid = self._normalise_ingress_identity(idempotency_key)
        if not client_valid:
            return self._remember_outcome(
                ExternalEventReceipt(
                    status="rejected",
                    client_id=normalised_client,
                    idempotency_key=normalised_key,
                    reason=IngressReason.INVALID_CLIENT_ID,
                    queue_depth=len(self._pending_external),
                )
            )
        if not key_valid:
            return self._remember_outcome(
                ExternalEventReceipt(
                    status="rejected",
                    client_id=normalised_client,
                    idempotency_key=normalised_key,
                    reason=IngressReason.INVALID_IDEMPOTENCY_KEY,
                    queue_depth=len(self._pending_external),
                )
            )

        if normalised_key is not None:
            original = self._ingress_idempotency.get((normalised_client, normalised_key))
            if original is not None:
                return self._remember_outcome(
                    ExternalEventReceipt(
                        status="duplicate",
                        client_id=normalised_client,
                        idempotency_key=normalised_key,
                        reason=IngressReason.DUPLICATE_IDEMPOTENCY_KEY,
                        event_id=original.event_id,
                        tick_id=original.tick_id,
                        queue_depth=len(self._pending_external),
                    )
                )

        if len(self._pending_external) >= self._max_pending_external_events:
            return self._remember_outcome(
                ExternalEventReceipt(
                    status="deferred",
                    client_id=normalised_client,
                    idempotency_key=normalised_key,
                    reason=IngressReason.QUEUE_FULL,
                    queue_depth=len(self._pending_external),
                )
            )

        entry: dict[str, Any] = {
            "agent_id": actor,
            "summary": "" if raw_summary is None else str(raw_summary),
            "target_ids": _normalise_external_target_ids(raw_targets),
            "location_id": location,
        }
        if normalised_client is not None:
            entry["client_id"] = normalised_client
        if normalised_key is not None:
            entry["idempotency_key"] = normalised_key
        self._pending_external.append(entry)
        receipt = ExternalEventReceipt(
            status="accepted",
            client_id=normalised_client,
            idempotency_key=normalised_key,
            queue_depth=len(self._pending_external),
        )
        if normalised_key is not None:
            self._ingress_idempotency[(normalised_client, normalised_key)] = receipt
        return self._remember_outcome(receipt)

    async def step(self, *, deadline_ms: int = 5000) -> TickReport:
        """D55 host-paced driver: run exactly one tick at ``next_tick`` (pause = don't call)."""
        return await self.run_tick(deadline_ms=deadline_ms)

    async def run_tick(
        self,
        tick_id: int | None = None,
        *,
        deadline_ms: int = 5000,
        recorded_decisions: Mapping[str, AgentDecision] | None = None,
        recorded_external: Sequence[ExternalEventRecord | Mapping[str, Any]] | None = None,
        recorded_turn_reports: Mapping[str, AgentTurnReport] | None = None,
        replay: bool = False,
    ) -> TickReport:
        """Run one tick (defaulting to ``next_tick``), record it and return its report.

        ``recorded_external`` replays recorded external ingress without calling the adapter's
        ``drain_external_events`` (D54-R5); ``None`` keeps the live drain and delivers any pending
        host/player input (D55).
        """
        effective_tick = self.next_tick if tick_id is None else tick_id
        if recorded_external is not None and self._pending_external:
            raise SessionError("cannot replay recorded_external while host events are pending")
        if recorded_external is not None and self._pending_player:
            raise SessionError("cannot replay recorded_external while player inputs are pending")
        host_external: list[dict[str, Any]] | None = None
        host_outcomes: list[ExternalEventReceipt] | None = None
        host_outcomes_suppressed = 0
        drained_players: list[tuple[int, PlayerTurn]] = []
        if not replay and recorded_external is None:
            if self._pending_external:
                host_external = list(self._pending_external)
                self._pending_external.clear()
            if self._pending_outcomes or self._pending_outcomes_suppressed:
                host_outcomes = list(self._pending_outcomes)
                host_outcomes_suppressed = self._pending_outcomes_suppressed
                self._pending_outcomes.clear()
                self._pending_outcomes_suppressed = 0
            due_players = [
                (target, turn) for target, turn in self._pending_player if target <= effective_tick
            ]
            if due_players:
                due_ids = {id(turn) for _target, turn in due_players}
                self._pending_player = [
                    (target, turn)
                    for target, turn in self._pending_player
                    if id(turn) not in due_ids
                ]
                drained_players = due_players
        self._tick_in_flight = True
        self._in_flight_tick = effective_tick
        try:
            report = await self._tick_engine.run_tick(
                effective_tick,
                deadline_ms=deadline_ms,
                recorded_decisions=recorded_decisions,
                recorded_external=recorded_external,
                recorded_turn_reports=recorded_turn_reports,
                host_external=host_external,
                host_ingress_outcomes=host_outcomes,
                host_ingress_outcomes_suppressed=host_outcomes_suppressed,
                player_inputs=tuple(turn for _target, turn in drained_players),
                replay=replay,
            )
        except BaseException:
            if host_external:
                self._pending_external = [*host_external, *self._pending_external]
            if host_outcomes is not None:
                self._pending_outcomes = [*host_outcomes, *self._pending_outcomes]
            self._pending_outcomes_suppressed += host_outcomes_suppressed
            if drained_players:
                self._pending_player = [*drained_players, *self._pending_player]
            self._tick_in_flight = False
            self._in_flight_tick = None
            raise
        finally:
            self._tick_in_flight = False
            self._in_flight_tick = None
        self._remember_event_records(report.external_events)
        self._reports.append(report)
        self._commands.extend(report.commands)
        self.next_tick = max(self.next_tick, effective_tick + 1)
        return report

    def _profile_snapshot(self) -> dict[str, Any]:
        """Profile fields recorded in the session manifest and checked before rewind."""
        return {
            "interactive": self._interactive,
            "interactive_system2_every": self.interactive_system2_every,
            "batch_size": self.batch_size,
            "depth": self.depth,
            "system2_enabled": self.system2_enabled,
            "system2_every": self.system2_every,
            "max_context_tokens": self.settings.max_context_tokens,
            "capture_rejections": self.settings.capture_rejections,
            "ticks_per_day": self.ticks_per_day,
            "days_per_year": self.days_per_year,
            "night_start_hour": self.night_start_hour,
            "night_end_hour": self.night_end_hour,
        }

    async def save_session(self, directory: Path | str) -> Path:
        """Write a portable D55 session bundle (manifest + trace + recorded inputs) to ``directory``."""
        report_ticks = [report.tick_id for report in self._reports]
        if report_ticks != list(range(len(self._reports))):
            raise SessionError(
                f"reports must be contiguous from tick 0 to save a session; got ticks {report_ticks}"
            )
        reports = tuple(self._reports)
        last_report = reports[-1] if reports else None
        fixture_refs = (
            self._tick_engine.fixture_refs
            if self._tick_engine.fixture_refs is not None
            else self._tick_engine.last_fixture_refs
        )
        manifest = SessionManifest(
            bundle_version=SESSION_BUNDLE_VERSION,
            fixture_sha256=fixture_sha256(self.fixture),
            seed=self.seed,
            session_id=self.session_id,
            profile=self._profile_snapshot(),
            prompt_manifest_sha256=await prompt_manifest_sha256(),
            last_tick=last_report.tick_id if last_report is not None else -1,
            tick_digests=tuple(
                SessionTickDigest(
                    tick_id=report.tick_id,
                    deterministic_digest=report.deterministic_digest(),
                )
                for report in reports
            ),
            planner_fixture_refs=_jsonable(fixture_refs),
            client_bindings=self._bindings.bindings,
        )
        decisions = {
            tick: dict(entries) for tick, entries in self._tick_engine.tick_decisions.items()
        }
        degraded = {
            tick: dict(entries) for tick, entries in self._tick_engine.tick_degraded_reports.items()
        }
        external = {report.tick_id: tuple(report.external_events) for report in reports}
        player_turns = {
            tick: tuple(entries) for tick, entries in self._tick_engine.tick_player_turns.items()
        }
        path = write_session_bundle(
            Path(directory),
            manifest=manifest,
            reports=reports,
            decisions=decisions,
            degraded_reports=degraded,
            external=external,
            player_turns=player_turns,
        )
        self._last_session_dir = Path(directory)
        return path

    async def rewind(
        self,
        tick: int,
        *,
        session_dir: Path | str | None = None,
        deadline_ms: int = 5000,
    ) -> TickReport:
        """D55 rewind: validate the saved bundle, reset the world/trace and replay to ``tick``.

        The replay is adapter-free (recorded decisions/reports and recorded ingress only) and
        verifies the recorded digest chain before any destructive reset as well as after every
        replayed tick. After the call, :meth:`step` continues at ``tick + 1``.
        """
        if isinstance(tick, bool) or not isinstance(tick, int) or tick < 0:
            raise ValueError("tick must be a non-negative int")
        directory = Path(session_dir) if session_dir is not None else self._last_session_dir
        if directory is None:
            raise SessionError("no saved session; call save_session(directory) first")
        bundle = read_session_bundle(directory)
        manifest = bundle.manifest

        # Validation happens before any world reset or destructive action.
        if manifest.fixture_sha256 != fixture_sha256(self.fixture):
            raise SessionError("session fixture_sha256 does not match the current fixture")
        if manifest.seed != self.seed:
            raise SessionError("session seed does not match the engine seed")
        if manifest.session_id != self.session_id:
            raise SessionError("session session_id does not match the engine session_id")
        saved_ticks_per_day = manifest.profile.get("ticks_per_day", TICKS_PER_DAY)
        if saved_ticks_per_day != self.ticks_per_day:
            raise SessionError(
                f"session ticks_per_day {saved_ticks_per_day!r} does not match the engine "
                f"ticks_per_day {self.ticks_per_day}"
            )
        saved_days_per_year = manifest.profile.get("days_per_year", DAYS_PER_YEAR)
        if saved_days_per_year != self.days_per_year:
            raise SessionError(
                f"session days_per_year {saved_days_per_year!r} does not match the engine "
                f"days_per_year {self.days_per_year}"
            )
        saved_night_start = manifest.profile.get("night_start_hour", NIGHT_START_HOUR)
        saved_night_end = manifest.profile.get("night_end_hour", NIGHT_END_HOUR)
        if (saved_night_start, saved_night_end) != (self.night_start_hour, self.night_end_hour):
            raise SessionError(
                f"session night window {(saved_night_start, saved_night_end)!r} does not match "
                f"the engine night window {(self.night_start_hour, self.night_end_hour)!r}"
            )
        if manifest.profile != self._profile_snapshot():
            raise SessionError("session profile does not match the current engine profile")
        if manifest.prompt_manifest_sha256 != await prompt_manifest_sha256():
            raise SessionError("session prompt_manifest_sha256 does not match the prompt surface")
        # D58-D5: a bundle with a conflicting or dangling client binding is refused before reset.
        validated_bindings = validate_client_bindings(
            manifest.client_bindings, known_agents=self._known_agents
        )
        last_tick = manifest.last_tick
        if last_tick < 0 or tick > last_tick:
            raise SessionError(
                f"cannot rewind to tick {tick}: saved manifest last_tick is {last_tick}"
            )
        expected_ticks = list(range(last_tick + 1))
        report_ticks = [report.tick_id for report in bundle.reports]
        if len(bundle.reports) != last_tick + 1 or report_ticks != expected_ticks:
            raise SessionIntegrityError(
                f"trace.jsonl ticks {report_ticks} do not cover 0..{last_tick}"
            )
        digest_ticks = [entry.tick_id for entry in manifest.tick_digests]
        if len(manifest.tick_digests) != last_tick + 1 or digest_ticks != expected_ticks:
            raise SessionIntegrityError(
                f"manifest tick_digests ticks {digest_ticks} do not cover 0..{last_tick}"
            )
        for saved_tick in expected_ticks:
            saved_report = bundle.reports[saved_tick]
            recomputed = saved_report.deterministic_digest()
            recorded = saved_report.recorded_digest
            manifest_digest = manifest.tick_digests[saved_tick].deterministic_digest
            if recorded != recomputed or recomputed != manifest_digest:
                raise SessionIntegrityError(
                    f"tick {saved_tick}: digest chain mismatch "
                    f"(recorded={recorded!r} recomputed={recomputed!r} "
                    f"manifest={manifest_digest!r})"
                )
        for saved_tick in expected_ticks:
            if saved_tick not in bundle.decisions:
                raise SessionIntegrityError(f"decisions.jsonl is missing tick {saved_tick}")
            if saved_tick not in bundle.degraded_reports:
                raise SessionIntegrityError(
                    f"decisions.jsonl is missing degraded reports for tick {saved_tick}"
                )
            if saved_tick not in bundle.external:
                raise SessionIntegrityError(f"external_events.jsonl is missing tick {saved_tick}")

        # Reset the world through the admin connection (never through the adapter).
        database = self.settings.neo4j_database
        conn = Neo4jConnection(
            self.settings.neo4j_uri,
            self.settings.neo4j_user,
            self.settings.neo4j_password,
            database,
        )
        try:
            await reset_world(conn.driver, database=database)
            await MigrationRunner(conn.driver, database=database).apply()
            await provision_role_users(
                conn.driver,
                read_user=self.settings.neo4j_read_user,
                read_password=self.settings.neo4j_read_password,
                write_user=self.settings.neo4j_write_user,
                write_password=self.settings.neo4j_write_password,
                database=database,
            )
            await load_fixture(conn.driver, self.fixture, database=database)
        finally:
            await _close_resource(conn)

        # Reset the live trace file and reopen a fresh writer on the same path.
        trace_path = Path(self._trace.path)
        self._trace.close()
        with suppress(FileNotFoundError):
            trace_path.unlink()
        new_trace = TraceWriter(trace_path)
        self._trace = new_trace
        self._tick_engine.trace = new_trace

        self._recording_adapter.reset()
        if hasattr(self.adapter, "_last_applied_tick"):
            # D55 rewind only resets the built-in adapter's monotonic tick guard and never calls
            # any adapter method; custom adapter state is the host's responsibility.
            self.adapter._last_applied_tick = tick

        self._tick_engine.reset_for_replay(fixture_refs=manifest.planner_fixture_refs)
        turn_runner = self._tick_engine.turn_runner
        executor = getattr(turn_runner, "executor", None)
        for component in (turn_runner, executor, self._tick_engine.synthesizer):
            reset = getattr(component, "reset_for_replay", None)
            if callable(reset):
                reset()

        self._reports = []
        self._commands = []
        self._pending_external = []
        self._pending_outcomes = []
        self._pending_outcomes_suppressed = 0
        self._pending_player = []
        self._player_reservations = []
        # D58-D5/D6: restore the saved binding registry and rebuild the idempotency ledger from
        # the whole saved bundle; accepted keys from the pre-rewind ledger (including pending
        # submissions) stay duplicates after a rewind.
        self._bindings = ClientBindingRegistry(validated_bindings, known_agents=self._known_agents)
        previous_idempotency = dict(self._ingress_idempotency)
        self._ingress_idempotency = {}
        for saved_records in bundle.external.values():
            self._remember_event_records(saved_records)
        for key, receipt in previous_idempotency.items():
            self._ingress_idempotency.setdefault(key, receipt)
        self.next_tick = 0

        replay_turn_runner = self._tick_engine.turn_runner
        for replay_tick in range(tick + 1):
            decisions_for_tick = bundle.decisions.get(replay_tick, {})
            saved_tick_report = bundle.reports[replay_tick]
            if isinstance(self._tick_engine, TickEngine):
                # Saved live reports/batch metadata keep the replayed digest chain identical to
                # the persisted one (the digest covers report facts a recorded commit cannot
                # reconstruct, e.g. ttft/mode/inference_attempts and batch ids).
                self._tick_engine._replay_turn_reports_override = {
                    agent_report.agent_id: agent_report for agent_report in saved_tick_report.agents
                }
                self._tick_engine._replay_batch_ids_override = saved_tick_report.batch_ids
                self._tick_engine._replay_batch_partial_override = (
                    saved_tick_report.batch_partial_failures
                )
            report = await self._tick_engine.run_tick(
                replay_tick,
                deadline_ms=deadline_ms,
                recorded_decisions=decisions_for_tick,
                recorded_external=bundle.external.get(replay_tick, ()),
                recorded_turn_reports=bundle.degraded_reports.get(replay_tick, {}),
                player_inputs=bundle.player_turns.get(replay_tick, ()),
                replay=True,
            )
            self._reports.append(report)
            self._commands.extend(report.commands)
            self.next_tick = replay_tick + 1
            expected_digest = manifest.tick_digests[replay_tick].deterministic_digest
            if report.deterministic_digest() != expected_digest:
                raise SessionIntegrityError(
                    f"tick {replay_tick}: replayed digest "
                    f"{report.deterministic_digest()} does not match saved digest {expected_digest}"
                )
            if replay_turn_runner is not None:
                last_said = getattr(replay_turn_runner, "_last_said", None)
                if isinstance(last_said, dict):
                    for agent_id, decision in decisions_for_tick.items():
                        if isinstance(decision.action, SpeakTo):
                            last_said[agent_id] = (replay_tick, decision.action.dialogue)
        return self._reports[tick]

    async def run(
        self,
        num_ticks: int,
        *,
        start_tick: int | None = None,
        deadline_ms: int = 5000,
    ) -> list[TickReport]:
        """Drive ``num_ticks`` ticks starting at ``start_tick`` (default ``next_tick``)."""
        if num_ticks < 0:
            raise ValueError("num_ticks must be >= 0")
        first = self.next_tick if start_tick is None else start_tick
        return [
            await self.run_tick(tick_id, deadline_ms=deadline_ms)
            for tick_id in range(first, first + num_ticks)
        ]

    def inspect_adapter(self) -> AdapterInfo:
        """Return resolved metadata for this engine's adapter."""
        capabilities = self.adapter.capabilities
        return AdapterInfo(
            name=self._adapter_info.name,
            source=self._adapter_info.source,
            protocol_version=capabilities.protocol_version,
            capabilities=capabilities,
        )

    async def close(self) -> None:
        """Release trace, inference/synthesizer resources, adapter and DB connections (idempotent)."""
        if self._closed:
            return
        self._closed = True
        errors: list[BaseException] = []
        try:
            self._trace.close()
        except Exception as exc:
            errors.append(exc)
        for resource in (self._synthesizer, self._inference, self._system2, self.adapter):
            try:
                await _close_resource(resource)
            except Exception as exc:
                errors.append(exc)
        if self._roles is not None:
            try:
                await self._roles.close()
            except Exception as exc:
                errors.append(exc)
        self._driver_lock.release()
        if errors:
            raise errors[0]

    async def __aenter__(self) -> SociusEngine:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()


def _resolve_fixture(
    fixture: WorldFixture | Mapping[str, Any] | str | Path | None,
    *,
    scenario: str,
    seed: int,
) -> WorldFixture:
    if isinstance(fixture, WorldFixture):
        return fixture
    if isinstance(fixture, Mapping):
        return WorldFixture.model_validate(dict(fixture))
    if isinstance(fixture, (str, Path)):
        raw: object = json.loads(Path(fixture).read_text(encoding="utf-8"))
        return WorldFixture.model_validate(raw)
    if fixture is None:
        # Lazy import: the CLI imports this package, so importing cli at module import time
        # would create a cycle.
        from ..cli.commands.common import load_world_fixture

        return load_world_fixture(scenario, seed=seed)
    raise TypeError(f"unsupported fixture type: {type(fixture).__name__}")


async def create_engine(
    *,
    settings: Settings | None = None,
    fixture: WorldFixture | Mapping[str, Any] | str | Path | None = None,
    adapter: str | BaseEnvironmentAdapter | object | None = None,
    seed: int = 42,
    session_id: str | None = None,
    scenario: str = "demo",
    trace_path: Path | str | None = None,
    inference: object | None = None,
    mock: bool = True,
    batch_size: int | None = None,
    depth: int = 2,
    system2_enabled: bool = False,
    system2_every: int = 10,
    interactive: bool | None = None,
    interactive_system2_every: int | None = None,
    ticks_per_day: int | None = None,
    days_per_year: int | None = None,
    night_start_hour: int | None = None,
    night_end_hour: int | None = None,
    max_pending_external_events: int = DEFAULT_MAX_PENDING_EXTERNAL_EVENTS,
) -> SociusEngine:
    """Construct a wired :class:`SociusEngine` (same wiring as ``socius run --mock``).

    The Neo4j role connections (reader ``socius_ro`` / writer ``socius_rw``) are opened and
    verified here and stay open until :meth:`SociusEngine.close`. Any setup failure closes already
    opened connections, trace and inference resources before re-raising.
    """
    resolved_settings = settings if settings is not None else get_settings()
    # D57: resolve and validate the day clock early, before anything is constructed.
    resolved_ticks_per_day = validate_ticks_per_day(
        resolved_settings.ticks_per_day if ticks_per_day is None else ticks_per_day
    )
    # D96: resolve and validate the calendar + night window before any wiring.
    resolved_days_per_year = validate_days_per_year(
        resolved_settings.days_per_year if days_per_year is None else days_per_year
    )
    resolved_night_start = (
        resolved_settings.night_start_hour if night_start_hour is None else night_start_hour
    )
    resolved_night_end = (
        resolved_settings.night_end_hour if night_end_hour is None else night_end_hour
    )
    resolved_night_start, resolved_night_end = validate_night_window(
        resolved_night_start, resolved_night_end
    )
    resolved_fixture = _resolve_fixture(fixture, scenario=scenario, seed=seed)
    adapter_spec: str | BaseEnvironmentAdapter | object = (
        adapter if adapter is not None else "scripted"
    )
    resolved_adapter, adapter_info = _load_adapter_with_info(adapter_spec)

    effective_batch_size = resolved_settings.batch_size if batch_size is None else batch_size
    if effective_batch_size < 1:
        raise ValueError("batch_size must be >= 1 (1 = serial)")

    resolved_interactive = resolved_settings.interactive if interactive is None else interactive
    resolved_throttle = (
        resolved_settings.interactive_system2_every
        if interactive_system2_every is None
        else interactive_system2_every
    )
    if resolved_throttle is not None and (
        isinstance(resolved_throttle, bool)
        or not isinstance(resolved_throttle, int)
        or resolved_throttle < 1
    ):
        raise ValueError("interactive_system2_every must be a positive int or None")

    resolved_session_id = validate_session_id(
        session_id if session_id is not None else f"run:{seed}"
    )
    if (
        isinstance(max_pending_external_events, bool)
        or not isinstance(max_pending_external_events, int)
        or max_pending_external_events < 1
    ):
        raise ValueError("max_pending_external_events must be a positive int")
    resolved_trace_path = (
        Path(trace_path)
        if trace_path is not None
        else session_trace_path(
            resolved_settings.trace_dir,
            scenario=scenario,
            seed=seed,
            session_id=resolved_session_id,
        )
    )
    agent_keys = [agent.key for agent in resolved_fixture.agents]

    # D58-D2: take the session driver lock before opening roles/DB or the trace writer, so a
    # second driver fails fast with DriverLockError and touches nothing.
    driver_lock = DriverLock.acquire(resolved_trace_path, session_id=resolved_session_id)
    roles: RoleConnections | None = None
    trace: TraceWriter | None = None
    inference_obj: InferenceClient | MockInference | None = None
    system2_obj: InferenceClient | None = None
    synthesizer_obj: MemorySynthesizer | None = None
    roles_opened = False
    try:
        roles = open_role_connections(
            resolved_settings.neo4j_uri,
            database=resolved_settings.neo4j_database,
            read_user=resolved_settings.neo4j_read_user,
            read_password=resolved_settings.neo4j_read_password,
            write_user=resolved_settings.neo4j_write_user,
            write_password=resolved_settings.neo4j_write_password,
        )
        await roles.__aenter__()
        roles_opened = True
        repo = GraphRepository(roles.reader.driver, database=resolved_settings.neo4j_database)
        writer = Writer(roles.writer.driver, database=resolved_settings.neo4j_database)
        trace = TraceWriter(resolved_trace_path)

        if inference is not None:
            inference_obj = cast(InferenceClient | MockInference, inference)
        elif mock:
            inference_obj = AgentMockInference(agent_keys)
        else:
            inference_obj = build_inference(resolved_settings, role="s1")

        batcher: BatchCoordinator | None = (
            BatchCoordinator(inference_obj, batch_size=effective_batch_size)
            if effective_batch_size > 1
            else None
        )

        if system2_enabled and not mock:
            system2_obj = build_inference(resolved_settings, role="s2")
            synthesizer_obj = MemorySynthesizer(
                repository=repo,
                gatekeeper=TransactionGatekeeper(
                    repo,
                    writer,
                    lease_owner=S2_LEASE_OWNER,
                    turn_namespace=S2_TURN_NAMESPACE,
                ),
                inference=system2_obj,
                session_id=resolved_session_id,
                every_n_ticks=max(1, system2_every),
                context_builder=ContextBuilder(
                    budget_tokens=S2_BUDGET,
                    ticks_per_day=resolved_ticks_per_day,
                    days_per_year=resolved_days_per_year,
                    night_start_hour=resolved_night_start,
                    night_end_hour=resolved_night_end,
                ),
                capture_rejections=resolved_settings.capture_rejections,
                rejection_excerpt_chars=resolved_settings.rejection_excerpt_chars,
                ticks_per_day=resolved_ticks_per_day,
            )

        runner = TurnRunner(
            retriever=GraphRAGRetriever(repo),
            inference=inference_obj,
            gatekeeper=TransactionGatekeeper(repo, writer),
            executor=ActionExecutor(),
            context_builder=ContextBuilder(
                budget_tokens=resolved_settings.max_context_tokens,
                ticks_per_day=resolved_ticks_per_day,
                days_per_year=resolved_days_per_year,
                night_start_hour=resolved_night_start,
                night_end_hour=resolved_night_end,
            ),
            session_id=resolved_session_id,
            depth=depth,
            capture_rejections=resolved_settings.capture_rejections,
            rejection_excerpt_chars=resolved_settings.rejection_excerpt_chars,
            max_attempts=(INTERACTIVE_MAX_ATTEMPTS if resolved_interactive else MAX_ATTEMPTS),
        )
        recording_adapter = _RecordingAdapter(resolved_adapter)
        tick_engine = TickEngine(
            adapter=recording_adapter,
            event_queue=EventQueue(),
            trace=trace,
            session_seed=seed,
            agents=agent_keys,
            scheduler=ActivationScheduler(cognitive_budget=resolved_settings.cognitive_budget),
            session_id=resolved_session_id,
            repository=repo,
            writer=writer,
            turn_runner=runner,
            batcher=batcher,
            synthesizer=synthesizer_obj,
            interactive=resolved_interactive,
            interactive_system2_every=resolved_throttle,
            ticks_per_day=resolved_ticks_per_day,
            days_per_year=resolved_days_per_year,
            night_start_hour=resolved_night_start,
            night_end_hour=resolved_night_end,
        )
        await resolved_adapter.initialize_world(
            resolved_fixture.model_dump(mode="json", by_alias=True), seed=seed
        )
        return SociusEngine(
            settings=resolved_settings,
            fixture=resolved_fixture,
            adapter=resolved_adapter,
            adapter_info=adapter_info,
            session_id=resolved_session_id,
            next_tick=0,
            tick_engine=tick_engine,
            recording_adapter=recording_adapter,
            trace=trace,
            seed=seed,
            roles=roles,
            inference=inference_obj,
            synthesizer=synthesizer_obj,
            system2=system2_obj,
            interactive=resolved_interactive,
            interactive_system2_every=resolved_throttle,
            batch_size=effective_batch_size,
            depth=depth,
            system2_enabled=system2_enabled,
            system2_every=system2_every,
            max_pending_external_events=max_pending_external_events,
            driver_lock=driver_lock,
        )
    except BaseException:
        await _cleanup_setup(
            roles=roles if roles_opened else None,
            trace=trace,
            resources=(synthesizer_obj, inference_obj, system2_obj),
            adapter=resolved_adapter,
        )
        driver_lock.release()
        raise


async def _cleanup_setup(
    *,
    roles: RoleConnections | None,
    trace: TraceWriter | None,
    resources: Iterable[object | None],
    adapter: BaseEnvironmentAdapter | None,
) -> None:
    """Best-effort cleanup of partially constructed engine resources."""
    if trace is not None:
        with suppress(Exception):
            trace.close()
    for resource in resources:
        with suppress(Exception):
            await _close_resource(resource)
    if adapter is not None:
        with suppress(Exception):
            await _close_resource(adapter)
    if roles is not None:
        with suppress(Exception):
            await roles.close()


async def seed_world(
    *,
    settings: Settings | None = None,
    fixture: WorldFixture | Mapping[str, Any] | str | Path | None = None,
    scenario: str = "demo",
    seed: int = 42,
    reset: bool = False,
    force: bool = False,
) -> None:
    """Initialise the world through the admin connection: reset, migrate, provision, seed.

    Mirrors ``socius init-world`` without printing. Without ``reset``/``force`` a non-empty world
    raises ``RuntimeError("world already initialised; pass reset=True or force=True")``.
    """
    resolved_settings = settings if settings is not None else get_settings()
    resolved_fixture = _resolve_fixture(fixture, scenario=scenario, seed=seed)
    conn = Neo4jConnection(
        resolved_settings.neo4j_uri,
        resolved_settings.neo4j_user,
        resolved_settings.neo4j_password,
        resolved_settings.neo4j_database,
    )
    async with conn:
        if reset:
            await reset_world(conn.driver, database=resolved_settings.neo4j_database)
        elif not force and not await world_is_empty(
            conn.driver, database=resolved_settings.neo4j_database
        ):
            raise RuntimeError("world already initialised; pass reset=True or force=True")

        runner = MigrationRunner(conn.driver, database=resolved_settings.neo4j_database)
        await runner.apply()
        await provision_role_users(
            conn.driver,
            read_user=resolved_settings.neo4j_read_user,
            read_password=resolved_settings.neo4j_read_password,
            write_user=resolved_settings.neo4j_write_user,
            write_password=resolved_settings.neo4j_write_password,
            database=resolved_settings.neo4j_database,
        )
        await load_fixture(
            conn.driver,
            resolved_fixture,
            database=resolved_settings.neo4j_database,
        )


async def run_reference_host_loop(
    *,
    ticks: int = 5,
    seed: int = 42,
    scenario: str = "demo",
    fixture: WorldFixture | Mapping[str, Any] | str | Path | None = None,
    adapter: str | BaseEnvironmentAdapter | object | None = None,
    settings: Settings | None = None,
    trace_path: Path | str | None = None,
    mock: bool = True,
    batch_size: int | None = None,
    depth: int = 2,
    system2_enabled: bool = False,
    system2_every: int = 10,
    session_id: str | None = None,
    initialize_world: bool = False,
) -> list[TickReport]:
    """Reference host loop: create an engine, run ``ticks`` ticks and return the reports.

    With ``initialize_world=True`` the world is first seeded through :func:`seed_world` (reset +
    migrations + provisioning + fixture). This is the documented minimal embedding example.
    """
    resolved_settings = settings if settings is not None else get_settings()
    if initialize_world:
        await seed_world(
            settings=resolved_settings,
            fixture=fixture,
            scenario=scenario,
            seed=seed,
            reset=True,
        )
    engine = await create_engine(
        settings=resolved_settings,
        fixture=fixture,
        adapter=adapter,
        seed=seed,
        session_id=session_id,
        scenario=scenario,
        trace_path=trace_path,
        mock=mock,
        batch_size=batch_size,
        depth=depth,
        system2_enabled=system2_enabled,
        system2_every=system2_every,
    )
    async with engine:
        return await engine.run(ticks)

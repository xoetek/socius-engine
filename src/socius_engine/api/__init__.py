"""Public embedding API for ``socius-engine`` (D53).

This package is the stable, documented host surface over the existing deterministic kernel. It
does not reimplement orchestration: :class:`SociusEngine` wires the same ``TickEngine``,
``GraphRepository``, ``Writer``, gatekeeper, turn pipeline and environment adapter used by
``socius run``, so a mock run driven through the API reproduces the CLI's trace digests.

What is pinned by :data:`__all__`
---------------------------------
- **Construction**: :func:`create_engine` (settings, fixture/scenario, adapter, batching, System 2,
  trace path, mock flag), :class:`SociusEngine`, and :func:`seed_world` for admin-side
  migrations/provisioning/seeding.
- **Tick driving and inspection**: ``SociusEngine.step`` (one host-paced tick, D55),
  ``SociusEngine.run_tick`` / ``run`` / ``close`` and the ``reports``, ``commands`` and
  ``world_commands`` properties; :func:`run_reference_host_loop` is the documented reference host
  loop.
- **Host-paced interactive profile + session save/rewind (D55)**: ``step()`` runs exactly one tick
  at a time, ``submit_external_event(...)`` queues host/player input through the D54 recorded
  ingress, ``interactive=True`` opts into the interactive profile (repair cap 1, System 2 off the
  interactive tick barrier by default), and ``save_session(directory)`` / ``rewind(tick)`` write
  and replay a portable JSON/JSONL bundle with digest-chain verification. :class:`SessionError`
  and :class:`SessionIntegrityError` are the session failures.
- **Adapters**: :data:`ENTRY_POINT_GROUP`, :func:`load_adapter`, :func:`register_adapter`,
  :func:`unregister_adapter`, :func:`available_adapters`, :func:`inspect_adapter`,
  :func:`validate_adapter`, :class:`AdapterInfo`, :class:`AdapterLoadError`.
- **Adapter protocol and handshake**: :data:`ADAPTER_PROTOCOL_VERSION`,
  :class:`AdapterCapabilities`, :class:`AdapterError`, :class:`AdapterProtocolError`,
  :class:`AdapterProtocolVersionMismatch`, :class:`BaseEnvironmentAdapter`,
  :class:`AbstractEnvironmentAdapter`, :class:`NullAdapter`, :class:`ScriptedAdapter`,
  :class:`Observation`, :class:`WorldCommand`, :class:`WorldSnapshot`.
- **Report/decision types**: :class:`TickReport`, :class:`AgentTurnReport`,
  :class:`DispatchCommand`, :class:`AgentDecision`, :class:`ExternalEventRecord`,
  :class:`ExternalEventReceipt`, :class:`AdapterFailure`.
- **Logical clock view (D96)**: :class:`ClockConfig`, :class:`ClockView`, :func:`clock_for`
  and the pure derived calendar/night/age helpers (:func:`year_for`, :func:`day_of_year`,
  :func:`season_for`, :func:`hour_of_day`, :func:`is_night`, :func:`holiday_for`,
  :func:`age_days`, :func:`life_stage_for`, :func:`validate_days_per_year`,
  :func:`validate_night_window`).
- **Multi-client fan-out, ingress, sessions and bindings (D58)**: :class:`TraceView`,
  :class:`TraceCursor`, :class:`TraceViewPage`, :class:`WorldStateSnapshot` and
  :class:`TraceViewError` for the cursor-based read-only view over the session trace JSONL;
  ``submit_external_event`` receipts (:class:`ExternalEventReceipt`, :class:`IngressReason`) and
  :data:`DEFAULT_MAX_PENDING_EXTERNAL_EVENTS`; one-writer driver locks (:class:`DriverLock`,
  :class:`DriverLockError`); client->agent control bindings (:class:`ClientBinding`,
  :class:`ClientBindingRegistry`, :class:`ClientBindingError`); :func:`session_trace_path`.
- **Participant mode (D59)**: :class:`Player` (a bound client identity, never an Agent),
  ``SociusEngine.submit_player_message`` (human dialogue Event with a player actor) and
  ``SociusEngine.submit_player_action`` (possession through the normal validator/gatekeeper),
  typed :class:`PlayerReceipt` outcomes, opt-in private speech (``private=True``) and the
  read-only spectator via :class:`TraceView`.

Quickstart
----------
::

    import asyncio

    from socius_engine.api import create_engine, register_adapter, run_reference_host_loop

    async def main() -> None:
        # Use the built-in deterministic scripted adapter (or register a custom one).
        engine = await create_engine(adapter="scripted", scenario="demo", seed=42, mock=True)
        async with engine:
            report = await engine.run_tick()        # tick 0
            print(report.tick_id, report.deterministic_digest())
            print(len(engine.reports), len(engine.commands), len(engine.world_commands))
            await engine.run(4)                     # ticks 1..4

        # Or use the documented reference host loop.
        reports = await run_reference_host_loop(ticks=5, seed=42)

    asyncio.run(main())
"""

from __future__ import annotations

from ..domain import (
    AdapterFailure,
    AgentDecision,
    AgentTurnReport,
    DispatchCommand,
    ExternalEventReceipt,
    ExternalEventRecord,
    IngressReason,
    IngressStatus,
    PlayerReceipt,
    PlayerTurn,
    TickReport,
)
from ..domain.day_clock import (
    ClockConfig,
    ClockView,
    age_days,
    clock_for,
    day_of_year,
    holiday_for,
    hour_of_day,
    is_night,
    life_stage_for,
    season_for,
    validate_days_per_year,
    validate_night_window,
    year_for,
)
from ..simulation import (
    ADAPTER_PROTOCOL_VERSION,
    AbstractEnvironmentAdapter,
    AdapterCapabilities,
    AdapterError,
    AdapterProtocolError,
    AdapterProtocolVersionMismatch,
    BaseEnvironmentAdapter,
    NullAdapter,
    Observation,
    ScriptedAdapter,
    WorldCommand,
    WorldSnapshot,
)
from .adapter_loading import (
    ENTRY_POINT_GROUP,
    AdapterInfo,
    AdapterLoadError,
    available_adapters,
    inspect_adapter,
    load_adapter,
    register_adapter,
    unregister_adapter,
    validate_adapter,
)
from .binding import ClientBindingError, ClientBindingRegistry, Player
from .driver_lock import DriverLock, DriverLockError, driver_lock_path
from .engine import (
    DEFAULT_MAX_PENDING_EXTERNAL_EVENTS,
    SociusEngine,
    create_engine,
    run_reference_host_loop,
    seed_world,
)
from .session import (
    ClientBinding,
    SessionError,
    SessionIntegrityError,
    session_trace_path,
)
from .view import (
    TraceCursor,
    TraceView,
    TraceViewError,
    TraceViewPage,
    WorldStateSnapshot,
)

__all__ = [
    "SessionError",
    "SessionIntegrityError",
    "SociusEngine",
    "create_engine",
    "seed_world",
    "run_reference_host_loop",
    "DEFAULT_MAX_PENDING_EXTERNAL_EVENTS",
    "TraceCursor",
    "TraceView",
    "TraceViewError",
    "TraceViewPage",
    "WorldStateSnapshot",
    "ClockConfig",
    "ClockView",
    "clock_for",
    "validate_days_per_year",
    "validate_night_window",
    "year_for",
    "day_of_year",
    "season_for",
    "hour_of_day",
    "is_night",
    "holiday_for",
    "age_days",
    "life_stage_for",
    "ExternalEventReceipt",
    "IngressReason",
    "IngressStatus",
    "DriverLock",
    "DriverLockError",
    "driver_lock_path",
    "ClientBinding",
    "ClientBindingError",
    "ClientBindingRegistry",
    "Player",
    "PlayerReceipt",
    "PlayerTurn",
    "session_trace_path",
    "AdapterInfo",
    "AdapterLoadError",
    "ENTRY_POINT_GROUP",
    "available_adapters",
    "inspect_adapter",
    "load_adapter",
    "register_adapter",
    "unregister_adapter",
    "validate_adapter",
    "ADAPTER_PROTOCOL_VERSION",
    "AdapterCapabilities",
    "AdapterError",
    "AdapterProtocolError",
    "AdapterProtocolVersionMismatch",
    "BaseEnvironmentAdapter",
    "AbstractEnvironmentAdapter",
    "NullAdapter",
    "ScriptedAdapter",
    "Observation",
    "WorldCommand",
    "WorldSnapshot",
    "TickReport",
    "AgentTurnReport",
    "DispatchCommand",
    "AgentDecision",
    "ExternalEventRecord",
    "AdapterFailure",
]

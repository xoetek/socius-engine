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
  :class:`AdapterFailure`.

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
    ExternalEventRecord,
    TickReport,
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
from .engine import SociusEngine, create_engine, run_reference_host_loop, seed_world
from .session import SessionError, SessionIntegrityError

__all__ = [
    "SessionError",
    "SessionIntegrityError",
    "SociusEngine",
    "create_engine",
    "seed_world",
    "run_reference_host_loop",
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

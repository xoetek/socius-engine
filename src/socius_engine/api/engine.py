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

from ..config import Settings, get_settings
from ..domain import (
    AgentDecision,
    DispatchCommand,
    ExternalEventRecord,
    TickReport,
    WorldFixture,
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
    BatchCoordinator,
    ContextBuilder,
    EventQueue,
    MemorySynthesizer,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from ..orchestrator.gatekeeper import S2_LEASE_OWNER, S2_TURN_NAMESPACE
from ..simulation import (
    AdapterCapabilities,
    AgentId,
    BaseEnvironmentAdapter,
    Observation,
    Tick,
    WorldCommand,
    WorldSnapshot,
)
from ..telemetry import TraceWriter
from .adapter_loading import AdapterInfo, _load_adapter_with_info
from .mock import AgentMockInference

__all__ = [
    "SociusEngine",
    "create_engine",
    "run_reference_host_loop",
    "seed_world",
]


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

    @property
    def recorded_world_commands(self) -> tuple[WorldCommand, ...]:
        return tuple(self._commands)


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


async def _close_all(resources: Iterable[object | None]) -> None:
    """Close every resource, raising the first error after all have been attempted."""
    first_error: BaseException | None = None
    for resource in resources:
        try:
            await _close_resource(resource)
        except Exception as exc:
            if first_error is None:
                first_error = exc
    if first_error is not None:
        raise first_error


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
        roles: RoleConnections | None = None,
        inference: object | None = None,
        synthesizer: object | None = None,
        system2: object | None = None,
    ) -> None:
        self.settings = settings
        self.fixture = fixture
        self.adapter = adapter
        self.session_id = session_id
        self.next_tick = next_tick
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
        self._closed = False

    @property
    def tick_engine(self) -> TickEngine:
        """The underlying :class:`TickEngine` (read-only access for advanced hosts)."""
        return self._tick_engine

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

    async def run_tick(
        self,
        tick_id: int | None = None,
        *,
        deadline_ms: int = 5000,
        recorded_decisions: Mapping[str, AgentDecision] | None = None,
        recorded_external: Sequence[ExternalEventRecord | Mapping[str, Any]] | None = None,
    ) -> TickReport:
        """Run one tick (defaulting to ``next_tick``), record it and return its report.

        ``recorded_external`` replays recorded external ingress without calling the adapter's
        ``drain_external_events`` (D54-R5); ``None`` keeps the live drain.
        """
        effective_tick = self.next_tick if tick_id is None else tick_id
        report = await self._tick_engine.run_tick(
            effective_tick,
            deadline_ms=deadline_ms,
            recorded_decisions=recorded_decisions,
            recorded_external=recorded_external,
        )
        self._reports.append(report)
        self._commands.extend(report.commands)
        self.next_tick = max(self.next_tick, effective_tick + 1)
        return report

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
) -> SociusEngine:
    """Construct a wired :class:`SociusEngine` (same wiring as ``socius run --mock``).

    The Neo4j role connections (reader ``socius_ro`` / writer ``socius_rw``) are opened and
    verified here and stay open until :meth:`SociusEngine.close`. Any setup failure closes already
    opened connections, trace and inference resources before re-raising.
    """
    resolved_settings = settings if settings is not None else get_settings()
    resolved_fixture = _resolve_fixture(fixture, scenario=scenario, seed=seed)
    adapter_spec: str | BaseEnvironmentAdapter | object = (
        adapter if adapter is not None else "scripted"
    )
    resolved_adapter, adapter_info = _load_adapter_with_info(adapter_spec)

    effective_batch_size = resolved_settings.batch_size if batch_size is None else batch_size
    if effective_batch_size < 1:
        raise ValueError("batch_size must be >= 1 (1 = serial)")

    resolved_session_id = session_id if session_id is not None else f"run:{seed}"
    scenario_name = scenario if scenario in {"demo", "scale"} else Path(scenario).stem
    resolved_trace_path = (
        Path(trace_path)
        if trace_path is not None
        else Path(resolved_settings.trace_dir) / f"{scenario_name}-{seed}" / "trace.jsonl"
    )
    agent_keys = [agent.key for agent in resolved_fixture.agents]

    roles = open_role_connections(
        resolved_settings.neo4j_uri,
        database=resolved_settings.neo4j_database,
        read_user=resolved_settings.neo4j_read_user,
        read_password=resolved_settings.neo4j_read_password,
        write_user=resolved_settings.neo4j_write_user,
        write_password=resolved_settings.neo4j_write_password,
    )
    trace: TraceWriter | None = None
    inference_obj: InferenceClient | MockInference | None = None
    system2_obj: InferenceClient | None = None
    synthesizer_obj: MemorySynthesizer | None = None
    roles_opened = False
    try:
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
                context_builder=ContextBuilder(budget_tokens=S2_BUDGET),
                capture_rejections=resolved_settings.capture_rejections,
                rejection_excerpt_chars=resolved_settings.rejection_excerpt_chars,
            )

        runner = TurnRunner(
            retriever=GraphRAGRetriever(repo),
            inference=inference_obj,
            gatekeeper=TransactionGatekeeper(repo, writer),
            executor=ActionExecutor(),
            context_builder=ContextBuilder(budget_tokens=resolved_settings.max_context_tokens),
            session_id=resolved_session_id,
            depth=depth,
            capture_rejections=resolved_settings.capture_rejections,
            rejection_excerpt_chars=resolved_settings.rejection_excerpt_chars,
        )
        recording_adapter = _RecordingAdapter(resolved_adapter)
        tick_engine = TickEngine(
            adapter=recording_adapter,
            event_queue=EventQueue(),
            trace=trace,
            session_seed=seed,
            agents=agent_keys,
            session_id=resolved_session_id,
            repository=repo,
            writer=writer,
            turn_runner=runner,
            batcher=batcher,
            synthesizer=synthesizer_obj,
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
            roles=roles,
            inference=inference_obj,
            synthesizer=synthesizer_obj,
            system2=system2_obj,
        )
    except BaseException:
        await _cleanup_setup(
            roles=roles if roles_opened else None,
            trace=trace,
            resources=(synthesizer_obj, inference_obj, system2_obj),
            adapter=resolved_adapter,
        )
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

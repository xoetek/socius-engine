# Embedding API, adapters and packaging (D53)

This is the host-facing surface added by D53. The public, pinned exports live in
`socius_engine.api` (`api/__init__.py:__all__`). The API is a facade over the existing
`TickEngine` / `GraphRepository` / `Writer` / environment-adapter seam, not a second engine, so a
mock run driven through it produces the same per-tick deterministic digests as `socius run --mock`.

## Drive the kernel from Python

```python
import asyncio

from socius_engine.api import create_engine, seed_world


async def main() -> None:
    await seed_world(scenario="demo", seed=42, reset=True)
    engine = await create_engine(adapter="scripted", scenario="demo", seed=42, mock=True)
    async with engine:
        report = await engine.run_tick()             # tick 0
        print(report.status, report.deterministic_digest())
        print(engine.reports, engine.commands, engine.world_commands)
        await engine.run(4)                          # ticks 1..4


asyncio.run(main())
```

`create_engine` accepts a `Settings`, a `WorldFixture`/mapping/JSON path/scenario, an adapter
instance/spec, an inference override, batching and optional System 2 settings. `SociusEngine`
exposes `run_tick`/`run`, `reports` (`TickReport`), `commands` (`DispatchCommand`) and
`world_commands` (the `WorldCommand`s actually passed to the adapter's `apply_actions`). The
documented reference host loop is `run_reference_host_loop(ticks=...)`; it drives the same ticks
tick by tick through `SociusEngine`.

## Adapters

`simulation/adapter.py` defines `ADAPTER_PROTOCOL_VERSION = "1.0"`; an adapter declares its
protocol version in `AdapterCapabilities.protocol_version`. Loading validates the
`BaseEnvironmentAdapter` protocol and the capabilities handshake; a mismatched version raises
`AdapterProtocolVersionMismatch` naming expected and actual, and the CLI exits non-zero with that
message.

`load_adapter(spec)` resolves in this order:

1. a non-string adapter instance, class or zero-argument factory;
2. an explicit `module:Class` path (importable without editing `src/`);
3. an in-process name registered with `register_adapter(name, factory)`;
4. an entry point named `<name>` in the `socius_engine.adapters` group;
5. built-ins `scripted` and `null`.

An unknown, unimportable, unconstructible or protocol-incompatible adapter is a typed
`AdapterLoadError`/`AdapterProtocolVersionMismatch`; there is no silent fallback. `socius run
--adapter module:Class` uses the same loader. `inspect_adapter(...)` returns `AdapterInfo`
(name, source, protocol version, capabilities); `available_adapters()` lists resolvable names.

## Packaging

`py.typed`, `LICENSE` (MIT) and project URLs are shipped; the `dev` optional extra mirrors the
PEP 735 dev group while the core runtime dependency set is unchanged. The wheel bundles the
migrations, Cypher templates and `world/demo_v1.json` under `socius_engine/`; runtime code resolves
them through `importlib.resources` (`graph/resources.py`) with a source-checkout fallback. Build a
wheel and sdist with `make build` (or `uv build`).

## Compose (worker-only) and DB roles

`docker compose --profile app up` starts Neo4j plus the headless `worker` service only (no server,
no built-in UI). The worker waits for Neo4j's healthcheck, initialises the demo world, runs ticks
through `python -m socius_engine.api.worker`, publishes a readiness file for its healthcheck and
stops gracefully on SIGTERM/SIGINT (`stop_grace_period: 15s`).

`socius init-world` / `socius db init` provision the least-privilege role credentials
`NEO4J_READ_USER` (`socius_ro`, read) and `NEO4J_WRITE_USER` (`socius_rw`, write) via
`graph.provisioning.provision_role_users`. Product runtime wiring opens the reader connection for
`GraphRepository` (read-only session access mode) and the writer connection for `Writer`; the admin
`neo4j_user` remains the documented migration/seed/provisioning and `run_admin_query` maintenance
path. On Neo4j 5.26 Community the RBAC `GRANT ROLE` statements are unsupported; the reader
connection's `READ_ACCESS` session mode enforces read-only there, while Enterprise additionally
gets the `reader`/`editor` role grants.

## Testing kit and D54 recorded ingress

`socius_engine.testing` is the P3-slice kit for external adapter authors. It exports:

- `run_adapter_conformance(adapter_or_factory, *, name=None)` — async runner wrapping the shared
  adapter contract checks (calls before init, double `initialize_world`, stale tick, ordered
  `apply_actions` ids, idempotent replay) plus the `BaseEnvironmentAdapter` protocol and
  `AdapterCapabilities.protocol_version == ADAPTER_PROTOCOL_VERSION` handshake. It constructs the
  adapter once from an instance, class or zero-arg factory and returns a frozen
  `ConformanceReport(adapter, checks, failures)` with `passed`/`ok` and `raise_for_status()`
  (raises `AdapterConformanceError`, an `AdapterError` carrying the failure tuple). Check errors
  are recorded as `ConformanceFailure(check, message)` instead of propagating.
- `AdapterSkeleton` — minimal conforming adapter (`supports_world_snapshot=True`,
  `supports_external_events=True`) to copy; accepts canned `external_events` rows returned by
  `drain_external_events`.
- `QUICKSTART_SNIPPET` — compile-checked Python example covering conformance, an engine tick with
  `run_tick(deadline_ms=...)`, report inspection and replay.

D54 report fields on `TickReport` (all diagnostics, excluded from `deterministic_digest()`):
`external_events` records adapter-emitted ingress with deterministic `event_id` / `occurred_at`
plus ordinal and payload summary; `adapter_failures` records typed failed adapter calls by
`phase`, `error_type`, bounded `reason` and a `timeout` flag (`deadline_ms` bounds adapter awaits
and a timeout is recorded while the tick still completes). `run_tick(..., recorded_external=...)`
replays recorded ingress without calling the adapter's `drain_external_events`.

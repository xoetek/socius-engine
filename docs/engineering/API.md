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
        report = await engine.run_tick()  # tick 0
        print(report.status, report.deterministic_digest())
        print(engine.reports, engine.commands, engine.world_commands)
        await engine.run(4)  # ticks 1..4


asyncio.run(main())
```

`create_engine` accepts a `Settings`, a `WorldFixture`/mapping/JSON path/scenario, an adapter
instance/spec, an inference override, batching, optional System 2 settings and an optional
`ticks_per_day` day-clock override (default: `Settings.ticks_per_day = 20`). `SociusEngine`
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

## Interactive driver profile and session save/rewind (D55)

**Host-paced ticks.** `await engine.step()` runs exactly one tick at `next_tick` and returns its
`TickReport`; `await engine.run(n)` runs `n` ticks. "Pause" is simply not calling `step()` — the
host chooses when ticks run, never what a tick is. Per-tick reports, `commands` and
`world_commands` stay available on the engine.

**Host/player input through D54 recorded ingress.**
`engine.submit_external_event(event=None, *, summary=None, actor_id=None, target_ids=(),
location_id=None)` queues input for the next live tick (`run_tick`/`step`). It accepts either a
mapping with allowed keys `summary`/`actor_id`/`agent_id`/`target_ids`/`location_id` (unknown keys
are a `ValueError`) or the `summary=` keyword (one is required). The row is normalised to the D54
adapter-row shape and delivered through the same ingestion as adapter rows: deterministic
`event_id` from session/tick/ordinal/canonical payload, tick-derived `occurred_at`, bounded and
redacted payload, ordinals continuing after adapter rows, and still digest-excluded. Pending host
events are refused with `SessionError` when `recorded_external` replay is requested.

**Interactive profile (explicit opt-in, default off).** `interactive=True` (API keyword or
`Settings.interactive`) enables the interactive profile: the repair cap is 1 (2 attempts total,
`INTERACTIVE_MAX_ATTEMPTS` in `orchestrator/turn.py`, vs default `MAX_ATTEMPTS = 3`), and System 2
is off the interactive tick barrier by default (no S2 barrier commit and no S2 spawn on an
interactive tick). `interactive_system2_every=N` (API keyword / `Settings.interactive_system2_every`,
positive int, default `None`) opts into an every-N-ticks S2 throttle; it is off by default.
Non-interactive behaviour, prompts, schemas, dispatch semantics and the deterministic digest are
byte-identical to before (`interactive=False` default).

**Session bundle (`save_session` / `rewind`).** `await engine.save_session(directory)` writes a
plain JSON/JSONL directory (no binary graph format, no retention/pruning):

- `manifest.json` — `bundle_version` (1), canonical `fixture_sha256`, `seed`, `session_id`, profile
  snapshot (`interactive`, `interactive_system2_every`, `batch_size`, `depth`,
  `system2_enabled`, `system2_every`, `max_context_tokens`, `capture_rejections`),
  `prompt_manifest_sha256` (deterministic fingerprint of the S1/S2 prompts, decision/proposal
  schemas, structured hints and repair instruction), `last_tick`, per-tick `tick_digests`, and
  `planner_fixture_refs`;
- `trace.jsonl` — one `TickReport` JSON line per saved tick in tick order;
- `decisions.jsonl` — one line per tick `0..last_tick` with recorded `decisions` and
  `degraded_reports` (empty maps when none);
- `external_events.jsonl` — one line per tick `0..last_tick` with that tick's recorded external
  ingress rows.

`await engine.rewind(tick, session_dir=...)` validates **before** any reset: fixture hash, seed,
session id, profile snapshot and prompt fingerprint; `tick <= manifest.last_tick`; trace and
manifest digest coverage; `report.recorded_digest == report.deterministic_digest() == manifest
digest` for **every** saved tick; and decisions/external lines covering every tick. Any mismatch is
a `SessionError` (metadata/tick bounds) or `SessionIntegrityError` (digest chain, tampered trace or
manifest, missing tick coverage). It then resets the world through the admin Neo4j connection
(`reset_world` → migrations → role provisioning → fixture load), reopens a fresh trace writer on
the same path, clears the recording adapter's command list and resets the built-in adapter's
monotonic tick guard (no adapter method is called anywhere in rewind; custom adapter state is the
host's responsibility), resets the tick engine/caches/turn history and replays ticks `0..tick`
from the recorded decisions/reports and external ingress with **no adapter calls**, verifying each
replayed digest against the manifest. The target `TickReport` is returned and `step()` continues
at `tick + 1`.

```python
import asyncio
from pathlib import Path

from socius_engine.api import create_engine


async def main() -> None:
    engine = await create_engine(
        adapter="scripted", scenario="demo", seed=42, mock=True, interactive=True
    )
    async with engine:
        engine.submit_external_event(summary="A traveller arrives", actor_id="kael")
        first = await engine.step()  # tick 0 (host event delivered via D54)
        second = await engine.step()  # tick 1
        bundle = await engine.save_session(Path("session-bundle"))
        replayed = await engine.rewind(0)  # reset + recorded replay to tick 0, no adapter call
        assert replayed.deterministic_digest() == first.deterministic_digest()
        resumed = await engine.step()  # tick 1 again from recorded replay
        assert resumed.deterministic_digest() == second.deterministic_digest()


asyncio.run(main())
```

**Metrics.** The benchmark/summary metrics block now reports `tick_duration_ms_p50` and
`tick_duration_ms_p95` in addition to the existing `tick_duration_ms_mean` and
`tick_duration_ms_max` (and the unchanged TTFT percentiles).

## Societal scale mode (D56)

**Off-stage routine.** Every deferred agent (ASLEEP, in-transit/cooldown excluded, or fail-closed)
gets exactly one deterministic `RoutineRecord(tick_id, agent_id, routine_kind)` per non-active tick
in `TickReport.routine`; the closed kind set is `ROUTINE_KINDS = ("rest", "keep", "drift", "tend")`
(`domain/routine.py`), chosen from `derive_seed(session_seed, tick, agent_key)` via
`simulation/rng.py`. Active agents emit no routine record. The pass is engine-only: no prompt or
schema change, no provider call and no extra character-state write; routine records are replay
state covered by `deterministic_digest()`.

**Society metrics.** `benchmarks/harness/metrics.py::metrics_from_reports` adds a `society` block
(shared by `socius bench`, `benchmarks/harness/scale.py` and the external-provider probe summary):

- `turns_per_tick` and `task_throughput_per_world_day` (with `task_throughput_detail`; the world-day
  length comes from the run's `TickReport.ticks_per_day`, i.e. `Settings.ticks_per_day`, default 20 —
  configurable per D57);
- `trust_graph` shape (`nodes`, `edges`, `mean_degree`, `density`, `relationship_deltas`) built by
  the harness from the `KNOWS` graph snapshot via `trust_graph_shape`; reports alone carry no graph
  snapshot so the block is explicitly `available: false` when it is not injected;
- `speech` reusing the `degeneracy.by_speaker` data (`utterances`, `distinct_speakers`,
  `by_speaker`);
- `activation_routine` (`mean_activation_ratio`, `routine_per_tick`, `routine_records_total`,
  `routine_agent_share_per_tick`, `routine_kinds`);
- `social_threads` as a pointer to the existing D50 `evaluation` keys (not duplicated).

**Scale fixture and harness.** `scenarios/scale-20.json` is the deterministic 20-agent fixture
(generated from `worldgen.generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)`) with
connected `CONNECTS` routes, items, facts and satisfiable `item_owned` task conditions.
`benchmarks/harness/scale.py --cognitive-budget` and `Settings.cognitive_budget` both feed
`ActivationScheduler(cognitive_budget=...)` (default 160 unchanged). `benchmarks/harness/ab_external.py`
accepts `--scenario` (name or fixture path; the roster is read from the fixture, never hardcoded),
`--batch-size`, and `--budget-tokens` with a hard stop rule and honest `budget_ok` / `incomplete`
fields; its summary records `agents`, `scenario`, `batch_size`, `model_tiers` (s1/s2 resolved ids),
`cost` (token usage + wall, provider monetary cost not reported), `society`, and the standard V5
usage/degradation blocks.

## Day clock granularity (D57)

`Settings.ticks_per_day` (env `TICKS_PER_DAY`, default 20) is the single day-length setting and is
validated fail-closed by `domain/day_clock.validate_ticks_per_day`: integer in `4..240`, divisible
by 4 (one slot per phase). `create_engine(..., ticks_per_day=None)` and `socius run
--ticks-per-day` override the setting; `None` inherits settings. Day and phase stay derived from
the tick (`day = tick // ticks_per_day + 1`) and the phase length is `ticks_per_day // len(PHASES)`
(5 at the default); the default 20 keeps the rendered `DZIEN` line, planner keys/due ticks, S2
horizon/contract hint, ambient cadence and deterministic digests byte-identical. `TickReport`
carries the clock as an additive digest-excluded observability field, and a saved session's
`profile.ticks_per_day` makes `rewind` refuse a bundle from a different clock before any reset.

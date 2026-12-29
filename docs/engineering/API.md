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
instance/spec, an inference override, batching, optional System 2 settings and optional clock
overrides: `ticks_per_day` (default: `Settings.ticks_per_day = 20`) plus the D96
`days_per_year`, `night_start_hour` and `night_end_hour` (defaults `20`, `21`, `5`; all validated
before wiring). `SociusEngine`
exposes `run_tick`/`run`, `reports` (`TickReport`), `commands` (`DispatchCommand`) and
`world_commands` (the `WorldCommand`s actually passed to the adapter's `apply_actions`). The
documented reference host loop is `run_reference_host_loop(ticks=...)`; it drives the same ticks
tick by tick through `SociusEngine`.

`AgentTurnReport` (`domain/decision.py:151-303`) is the frozen per-agent report for one turn inside
a `TickReport`: `agent_id`, `decision_id`, `cognitive_state`, `attempts`, `degraded` /
`fallback_reason`, `errors`, `ttft_ms` / `total_ms`, `context_tokens`, `action_type`,
`structured_mode`, `prompt_hash`, truncation and event accounting (`context_truncated`,
`events_kept`, `events_dropped`), `inference_attempts`, `last_error` and a nested
`diagnostics: TurnDiagnostics`. The legacy flat diagnostic keyword arguments are still accepted and
packed into `diagnostics` by a before-validator, `model_copy(update=...)` accepts them too, and
serialization flattens `diagnostics` back to top-level keys.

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

`ENTRY_POINT_GROUP` (`api/adapter_loading.py:50`) is the entry-point group name
`"socius_engine.adapters"`: `available_adapters()` includes every entry-point name in this group,
and `load_adapter()` / `inspect_adapter()` (for a string spec) resolve the named entry point from
it (step 4 of the order above). `unregister_adapter` (`api/adapter_loading.py:91-93`) has the
signature `unregister_adapter(name) -> bool`, removes a name previously registered with
`register_adapter` and returns whether a registration was removed
(`_REGISTRY.pop(name, None) is not None`); an unknown name is a no-op returning `False`.
`validate_adapter` (`api/adapter_loading.py:173-195`) has the signature
`validate_adapter(adapter, *, name="<adapter>") -> BaseEnvironmentAdapter` and validates an adapter
instance: a class rather than an instance, an object that does not satisfy the runtime-checkable
`BaseEnvironmentAdapter` protocol, or an adapter whose `capabilities` cannot be read or is not an
`AdapterCapabilities` instance (`_read_capabilities`, `api/adapter_loading.py:160-170`) raises
`AdapterLoadError`, and `capabilities.protocol_version` must equal `ADAPTER_PROTOCOL_VERSION` or
`AdapterProtocolVersionMismatch` is raised; it returns the validated adapter.

`AbstractEnvironmentAdapter` (`simulation/adapter.py:171-259`) is the ABC implementing the shared
adapter contract once over abstract `capabilities`, `_initialize`, `_get_observations`,
`_apply_commands` and `_get_snapshot`: the idempotency ledger keyed by
`WorldCommand.idempotency_key` (a repeated key returns the earlier command id and is never
forwarded), the tick monotonicity guard (`StaleTickError` when `tick <= last applied tick`), the
initialization guard (`AdapterNotInitialized` before `initialize_world`, `AlreadyInitialized` on a
second init) and default no-ops for `on_tick_end`, `drain_external_events` and `close`. The built-in
`NullAdapter` (`simulation/adapter.py:262`) and `ScriptedAdapter` (`simulation/scripted.py:146`)
subclass it. `AdapterProtocolError` (`simulation/adapter.py:107-108`) is the base class for adapter
protocol errors; `AdapterProtocolVersionMismatch` (`simulation/adapter.py:111-116`) subclasses it
and carries the expected and actual protocol versions.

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

`AdapterFailure` (`domain/decision.py:472-480`) is the frozen record of one failed adapter call:
`phase` (`AdapterCallPhase`), `error_type`, a bounded `reason` (≤ 400 chars) and a `timeout` flag.
Instances are attached to `TickReport.adapter_failures` and, like all ingress evidence, are
digest-excluded (D54).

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
`benchmarks/harness/scale.py --cognitive-budget` (its CLI default stays 160) and
`Settings.cognitive_budget` both feed `ActivationScheduler(cognitive_budget=...)`; since D75 the
Settings/scheduler default is 8 (see below). `benchmarks/harness/ab_external.py` accepts
`--scenario` (name or fixture path; the roster is read from the fixture, never hardcoded),
`--batch-size`, `--budget-tokens` (with a hard stop rule and honest `budget_ok` / `incomplete`
fields) and `--cognitive-budget`; its summary records `agents`, `scenario`, `batch_size`,
`model_tiers` (s1/s2 resolved ids), `cost` (token usage + wall, provider monetary cost not
reported), `society`, `activation_scheduler`, and the standard V5 usage/degradation blocks.

## Per-tick active budget (D75)

`Settings.cognitive_budget` (default **8**, validated `>= 1`) is the per-tick active-agent cap and
is passed to `ActivationScheduler(cognitive_budget=...)` by `create_engine`, `socius run`,
`socius bench` and `benchmarks/harness/ab_external.py` (`--cognitive-budget N`; `0` = setting).
The default bites at a 20-agent world (`ceil(20 * 0.4) = 8`); the old 160 never bit there, so
15–20 agents woke every tick after the quiet start. The deterministic `activate` order is
unchanged (forced first, score descending, agent key), agents over the cap are deferred with a
`budget_capped(...)` reason, and deferred agents still emit their deterministic D56
`RoutineRecord`. `socius bench`'s `activation` ablation keeps its deliberate over-budget
semantics (`threshold = -1e9`, `cognitive_budget = 10_000`). The knob is part of the D72
`behaviour_sha256` manifest input (the default moved, so the hash moves; prompt hashes do not).
`ab_external`'s summary carries an additive `activation_scheduler` block
(`cognitive_budget`, `per_tick_active`, `active_histogram`, `max_active_observed`,
`ticks_at_cap`), and `--matrix` specs accept `cognitive_budget` per arm.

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
D96 extends this same clock surface with `days_per_year` and the day/night window plus a
read-only derived clock view; see the D96 section below.

## Calendar, clock and day/night cycle (D96)

D96 adds a pure logical calendar on top of the D57 day length: a year of `days_per_year` days
(four equal seasons, spring first), an hour-of-day and night-window derivation, and deterministic
holidays/life stages. Everything is a pure function of the absolute tick plus explicit config
data — no wall clock, no I/O — and is exported from `socius_engine.api`.

Constants (`domain/day_clock.py`): `DAYS_PER_YEAR = 20`, `MIN_DAYS_PER_YEAR = 4`,
`MAX_DAYS_PER_YEAR = 400`, `SEASONS = ("wiosna", "lato", "jesien", "zima")`,
`NIGHT_START_HOUR = 21`, `NIGHT_END_HOUR = 5`, `HOLIDAYS = {"boze_narodzenie": (0, 1)}` (day
offsets counted back from the last day of the year) and `ADULT_AGE_YEARS = 16` /
`ELDER_AGE_YEARS = 55`.

Validators and helpers (keyword-only config arguments with defaults, so the defaults preserve
pre-D96 behaviour):

- `validate_days_per_year(value)` — fail-closed `int` in `4..400`, divisible by 4 (four equal
  seasons); rejects bools/non-ints.
- `validate_night_window(start, end)` — both endpoints `int` hours in `0..23`, `start != end`
  (the window may wrap midnight); returns `(start, end)`.
- `year_for(tick, *, ticks_per_day=20, days_per_year=20)` — 1-based calendar year
  (`(day - 1) // days_per_year + 1`; default year 1 covers ticks 0..399).
- `day_of_year(tick, *, ticks_per_day=20, days_per_year=20)` — 1-based day of the year
  (`1..days_per_year`; tick 400 is day 21, so `day_of_year == 1` in year 2).
- `season_for(tick, *, ticks_per_day=20, days_per_year=20)` — season name from the four equal
  quarters (default: days 1-5 `wiosna`, 6-10 `lato`, 11-15 `jesien`, 16-20 `zima`).
- `hour_of_day(tick, *, ticks_per_day=20)` — clock hour `0..23` via
  `(tick % ticks_per_day) * 24 // ticks_per_day` (floors to whole hours). A full `0..23` range is
  reachable at `ticks_per_day=240`; at the default 20 it yields `0..4`, `6..10`, `12..16`,
  `18..22` (tick offsets 0-4, 5-9, 10-14, 15-19) and never crashes at short day lengths.
- `is_night(tick, *, ticks_per_day=20, night_start_hour=21, night_end_hour=5)` — true when the
  derived hour falls in the half-open window `[start, end)` wrapping midnight. At the default
  20-tick day and 21→5 window, tick offsets 0-4 (hours 0-4) and 18-19 (hours 21-22) are night,
  while ticks 5-17 (hours 6-20) are day.
- `holiday_for(tick, *, ticks_per_day=20, days_per_year=20)` — `"boze_narodzenie"` on the last
  two days of the year (`day_of_year > days_per_year - 2`, i.e. default days 19 and 20 = ticks
  360 and 380), otherwise `None`.
- `age_days(birth_tick, tick, *, ticks_per_day=20)` — whole days elapsed (`(tick - birth_tick)
  // ticks_per_day`); a `birth_tick` greater than `tick` raises.
- `life_stage_for(age_days, *, days_per_year=20)` — `"child"` under `16 * days_per_year` days,
  `"adult"` under `55 * days_per_year`, `"elder"` at or above it (default boundaries: 320 and
  1100 days).

Dataclasses and the clock view: `ClockConfig(ticks_per_day, days_per_year, night_start_hour,
night_end_hour)` is a frozen, validated config record (defaults 20 / 20 / 21 / 5; construction
runs the three validators). `ClockView(day, year, day_of_year, season, holiday, phase,
hour_of_day, is_night)` is a frozen read-only view derived for one tick. `clock_for(tick,
config=None)` returns the `ClockView` for `tick` under `config` (default `ClockConfig()`); it is
the single derivation used by the tick engine and the trace read view.

Settings, CLI and sessions: `Settings` gains `days_per_year=20`, `night_start_hour=21`,
`night_end_hour=5` (env `DAYS_PER_YEAR` / `NIGHT_START_HOUR` / `NIGHT_END_HOUR`, decoded as int
text from env/`.env` before the shared validators run). `create_engine(..., days_per_year=None,
night_start_hour=None, night_end_hour=None)` overrides them (validated before wiring; `None`
inherits settings), `socius run` accepts `--days-per-year` / `--night-start-hour` /
`--night-end-hour`, and a saved session profile pins all three alongside `ticks_per_day` so
`rewind` refuses a mismatching bundle before any reset. `SociusEngine` exposes `clock_config`,
`days_per_year`, `night_start_hour` and `night_end_hour` properties.

Reports and read views: `TickReport` and `WorldStateSnapshot` each carry the same eight additive
clock fields — `day`, `year`, `day_of_year`, `season`, `holiday`, `phase`, `hour_of_day`,
`is_night` — with legacy-safe defaults. They are observability only and excluded from
`TickReport.deterministic_digest()`, so the digest is unchanged by the clock view; the tick
engine populates them from `clock_for`. The D96 clock view itself did not change prompt text; D97
later extended the rendered `DZIEN` line with `godzina`/`noc` and added `plec`/`wiek`/`etap` to the
`AGENT` line. `TraceView(path, session_id=None, clock_config=None)` uses the explicit
`clock_config` when given and otherwise derives `ClockConfig(ticks_per_day=last.ticks_per_day)`
for `world_state()`.

## Multi-client frontends: fan-out, ingress, sessions and bindings (D58)

D58 turns the single host loop into a product surface. The transport is **in-process Python API +
append-only JSONL + CLI only** (D58-D1): there is no HTTP/WebSocket/SSE server and no new
dependency; a wire transport is out of scope.

### One writer: session driver lock and session-scoped traces (D58-D2)

`SociusEngine` (and therefore `create_engine`, `run_reference_host_loop` and the headless `worker`)
and `socius run` take a **session driver lock** anchored to the session trace:

- in-process guard: a module-level registry keyed by the resolved `trace.jsonl.lock` path, guarded
  by a `threading.Lock` (check-and-set is atomic and never awaits, so two concurrent `asyncio`
  drivers in one interpreter cannot both win);
- advisory lock file: `<trace>.lock` next to the trace (`driver_lock_path(trace_path)`), created
  atomically with `O_CREAT | O_EXCL` and carrying `{pid, host, session_id, token, created_at}`.

A second driver fails fast with the typed `DriverLockError` (a `SessionError` subclass; the CLI
prints `driver lock error: …` and exits with code 3 before opening roles/DB). `SociusEngine.close()`
releases the lock (idempotently, only when its own token matches) and `socius run` releases it in a
`finally`.

`DriverLock` (`api/driver_lock.py:150-244`) is the object that holds the lock and enforces **one
writer per session trace**: `DriverLock.acquire(trace_path, *, session_id=...)`
(`api/driver_lock.py:167-168`) checks the in-process registry under a thread guard, then creates the
advisory `<trace>.lock` file atomically with `O_CREAT | O_EXCL` (reclaiming a stale lock per the rule
below, up to 5 attempts) carrying `{pid, host, session_id, token, created_at}`; a second live writer
raises `DriverLockError` (`api/driver_lock.py:58-64`, a `SessionError` subclass carrying `lock_path`
and `session_id`). `release()` (`api/driver_lock.py:225-238`) is idempotent and removes the lock
file only when its own token matches; `__enter__`/`__exit__` (`api/driver_lock.py:240-244`) release
on context exit. `driver_lock_path(trace_path)` (`api/driver_lock.py:67-70`) returns the `<trace>.lock`
path.

**Stale-lock rule (documented contract).** A lock file is stale and reclaimed when its recorded
host is this host and its recorded PID is no longer alive (`ProcessLookupError` / Windows
`OpenProcess` probe failure). A lock held by a live PID is never stale regardless of age (a worker
keeps it for its lifetime). A malformed/empty lock file is reclaimed only after
`MALFORMED_LOCK_STALE_SECONDS = 300` seconds since its mtime (covers a crash between create and
write). A lock file recorded on another host is treated as held — shared filesystems across hosts
are out of scope; the local filesystem is the transport boundary. A lock left behind by a crashed
process is reclaimed by this rule.

**Session trace paths do not collide.** `session_trace_path(base_dir, scenario=…, seed=…,
session_id=…)` resolves every session to
`<base>/<scenario>-<seed>/sessions/<slug>-<sha256[:8]>/trace.jsonl`, so two sessions with the same
scenario+seed never share a `trace.jsonl` or a driver lock. `create_engine(..., session_id=…)`
uses this session-scoped default (the `worker` runs as `worker:<seed>` and therefore gets its own
session-scoped path too). `socius run --session-id …` uses the same scoped path for custom session
ids but passes `legacy_default=True` for its default `run:<seed>` session, preserving the
historical `<out>/<scenario>-<seed>/trace.jsonl` layout of `socius run --out` (and the Makefile
`view`/`replay` paths). `session_id` is validated (`validate_session_id`: non-empty, 1..128 chars,
no surrounding whitespace) at the API/CLI boundary. The JSONL row format is unchanged.

**`INV-04` is honest.** `graph/cypher/write/L5_seal_tick.cypher` guards the tick cursor with
`WHERE w.tick <= $tick` and returns the update count; a lagging writer (for example an idempotent
replayed tick) matches nothing and is a no-op — the world tick can never move backwards.
`domain/invariants.py` states this exact monotonic-cursor invariant (C4 still checks that no entity
tick is ahead of the world tick).

### Many readers: cursor-based read-only view (D58-D3)

`TraceView(path, session_id=None)` in `socius_engine.api` is the public read-only view over a
session's authoritative `trace.jsonl` (bounded/redacted as recorded — no filtered projection, no
private-visibility layer; D59 owns private visibility):

- `TraceCursor(session_id, tick_id)` is the cursor `(session_id, tick_id)`; the row key is
  `TickReport.trace_id == "<session>:tick:<n>"`. `tick_id = -1` is the start cursor.
- `view.read_after(cursor, limit=100) -> TraceViewPage(rows, cursor, has_more, inode, reopened)`
  returns at most `limit` rows with `tick_id > cursor.tick_id` and advances the returned cursor to
  the last returned tick (or keeps the input cursor when empty). `row_keys` exposes the row keys.
  A tuple `(session_id, tick_id)` is accepted as the cursor; a mismatching session, invalid limit
  or corrupt complete line raises `TraceViewError`.
- a tick becomes visible only after its **newline-terminated line is flushed**; a partial trailing
  line is ignored as not-yet-flushed (the trace writer flushes each record).
- reads are bounded and stream line by line; they never load the whole trace into memory.
- **no tick path ever awaits a consumer**: the tick engine writes and flushes its line without
  knowing about readers, so backpressure is structural — a slow, absent or crashed reader cannot
  stall a tick, and concurrent readers get identical rows.
- a reader over a rewrite (`rewind` unlinks and recreates the trace) detects the inode change,
  re-opens the stream (`TraceViewPage.reopened` is true; `reopen_count` increments) and continues
  from the cursor by `tick_id`.
- `view.world_state() -> WorldStateSnapshot` reads the latest visible snapshot (`tick`,
  `graph_version`, `session_id`, `trace_id`) from the trace; an empty/unwritten trace reports
  `tick = -1`, `graph_version = 0`. The snapshot also carries the eight D96 clock fields (`day`,
  `year`, `day_of_year`, `season`, `holiday`, `phase`, `hour_of_day`, `is_night`) derived by
  `clock_for` from the optional `clock_config` parameter of `TraceView` (default:
  `ClockConfig(ticks_per_day=last.ticks_per_day)`).

`socius view` now streams instead of reading the whole file: `--from-tick N` shows ticks
`tick_id >= N` (cursor read) and `--tick N` stops at the matching row. With `--from-tick`,
`--limit M` is a bounded cursor read (at most M rows, reading stops after M rows); without
`--from-tick`, `--limit N` keeps the historical "last N ticks" meaning implemented as a bounded
streaming ring buffer (memory O(N), never a whole-file load). `--limit 0` yields zero rows.
`--json` emits only the selected rows. `load_trace(path)` remains for callers that want the full
list and reads line by line.

Reconnect (D58-D6) is simply resuming the same read view at the last cursor; the manifest/`last_tick`
stay save-from-0 and `rewind` stays a full validated replay from 0 (`socius replay --into-session`
remains refused; partial replay from a cursor is out of scope).

### Client command ingress: identity, idempotency, receipts, bounds (D58-D4)

`SociusEngine.submit_external_event(event=None, *, summary=None, actor_id=None, target_ids=(),
location_id=None, client_id=None, idempotency_key=None) -> ExternalEventReceipt` keeps the D55
behaviour and deterministic digests byte-identical when `client_id`/`idempotency_key` are omitted
(old callers: canonical payload and `event_id` unchanged; the existing host-event pins stay green).
`client_id` and `idempotency_key` are submission attributes, never an `Agent`.

Every submission returns a receipt and appends it to the next tick report's
`TickReport.ingress_outcomes` (digest-excluded diagnostics, like `external_events`). The per-tick
receipt journal is itself bounded (`DEFAULT_MAX_INGRESS_OUTCOME_JOURNAL = 128`, or four times
`max_pending_external_events` if larger); receipts beyond the journal bound are counted in
`TickReport.ingress_outcomes_suppressed` — the receipt is still returned synchronously, so nothing
is silently dropped:

| status | meaning | reason (`IngressReason`) |
|---|---|---|
| `accepted` | queued for the next live tick; `queue_depth` recorded | — |
| `duplicate` | same `(client_id, idempotency_key)` as an accepted submission: no new event; `event_id`/`tick_id` carry the original identity when known | `duplicate_idempotency_key` |
| `rejected` | invalid client identity/key (blank, non-string, >128 chars); nothing queued | `invalid_client_id` / `invalid_idempotency_key` |
| `deferred` | bounded pending queue is full; nothing queued, never a silent drop | `queue_full` |

The receipt's `status` field is typed as `IngressStatus` (`domain/decision.py:440`), the literal
union `"accepted" | "duplicate" | "rejected" | "deferred"` matching the table rows.
`ExternalEventReceipt` (`domain/decision.py:452-469`) is the frozen record returned by every
submission, carrying `status`, the echoed `client_id` / `idempotency_key`, an optional
`IngressReason`, the original `event_id` / `tick_id` for duplicates and the `queue_depth` at
acceptance.

The pending host queue is bounded by `max_pending_external_events` (default
`DEFAULT_MAX_PENDING_EXTERNAL_EVENTS = 64`, positive-int validated in `create_engine` /
`SociusEngine`). Ordering is FIFO in submission order (and therefore per-client FIFO). Accepted
rows carry `client_id`/`idempotency_key` on `ExternalEventRecord`; `client_id` enters the canonical
payload hashed into the deterministic `event_id` **only when present** (new callers), while legacy
rows keep the exact old canonical payload. The D54 id-generation and digest exclusion rules are
unchanged.

Idempotency is durable across ticks and reconnect: the engine rebuilds its `(client_id, key)`
ledger from the existing trace on construction, and `rewind` rebuilds it from the whole saved
bundle (and keeps accepted keys from the pre-rewind ledger, including pending ones), so
resubmitting the same pair after a reconnect or a rewind is always a `duplicate` and never a second
action. A submission accepted but never ticked is not yet part of the trace/bundle (it committed no
action); it lives only in the bounded pending queue and its key is still remembered across a
same-process rewind.

### Client identity ≠ agent identity; one controlling client per agent (D58-D5)

`SociusEngine.bind_client(client_id, agent_id) -> ClientBinding` records a durable one-to-one
control binding: one client per agent and one agent per client (`ClientBindingRegistry`).
Same-pair re-bind is idempotent; conflicts and unknown/invalid ids raise the typed
`ClientBindingError` (`code`: `client_already_bound`, `agent_already_bound`, `unknown_agent`,
`invalid_binding`). `unbind(client_id)` releases a binding (no-op for an unbound client);
`binding_for_client(client_id)` / `client_for_agent(agent_id)` query it; `bindings` returns the
client-sorted registry.

A client that holds no binding is a **spectator**: it may submit events as a `client_id` but holds
no agent binding. `client_id` never becomes an `Agent` node and never bypasses S1 → validator →
gatekeeper: there is no API to puppet an agent, and ingress is still an external observation row.
Shared-graph collaborative write authority, arbitration and per-client permissions are out of
scope (D58 is single-writer per session + many readers + explicit per-agent bindings).

Bindings are persisted in the session manifest (`manifest.json: client_bindings`) and validated at
`rewind` **before any reset**: a bundle with a conflicting (duplicate client/agent) or dangling
(unknown agent) binding raises `ClientBindingError` and never reaches `reset_world`. A valid rewind
restores the saved binding registry.

### Atomic session bundles and recovery (D58-D6)

`save_session(directory)` writes every bundle file (`trace.jsonl`, `decisions.jsonl`,
`external_events.jsonl`, and `manifest.json` last) atomically through a temp file in the same
directory, `flush` + `fsync`, and `os.replace`, so a concurrent reader never observes a partial
JSON/JSONL file; a failed write removes its temp file. This is per-file atomicity, not a single
whole-bundle snapshot: a reader that needs a consistent multi-file view should read/validate the
bundle through `read_session_bundle` (manifest replaced last, digest chain verified). The manifest
keeps recording the cursor `last_tick` it already carried. Rewind remains a full validated replay
from 0 and `socius replay --into-session` remains refused.

**Out of scope (honest reading).** No HTTP/WebSocket/SSE server or new dependency; no D7
conversation threads; D59 participant mode and opt-in private speech are additive on top of D58
and are documented in the D59 section below (not part of D58); no collaborative multi-user
write authority; no D60 geometry; no authentication beyond in-process trust; no partial replay from
a cursor; no change to the default profile or digests.

## Participant mode: human as first-class participant (D59)

D59 lets a bound client talk to an agent as a player identity and possess its bound agent through
the same validated action union. It adds no transport (D58 in-process API + JSONL + CLI only), no
agent prompt text, no `AgentDecision` schema change and no new fixture or budget. D94 extends
participant mode — the human becomes a named, addressable speaker and listener — and does change
the prompt text; see `### D94 extensions` and `### D94 compatibility` below.

### Player identity and authority (D59-D1)

`Player(player_id, agent_id)` (frozen dataclass, exported from `socius_engine.api` and
`api.binding`) is a record derived from a D58 `ClientBinding`: `player_id` is the bound `client_id`
and the binding stays one-to-one via `ClientBindingRegistry` / `engine.bind_client`.
`engine.player_for_client(client_id)` and `engine.players` query it. A player is never an
`:Entity:Agent`, has no admin/god-mode path and no direct graph write. When human speech needs an
actor node it uses the smallest non-Agent node: `:Entity:Player` (labels `Entity`+`Player`,
`visibility='PUBLIC'`), never `:Agent`; the bound agent supplies the location/witness anchor and
the player never appears as an `AGENT a:...` prompt line. `AgentKind.PLAYER` stays an inert,
reserved fixture enum value (no live code gates on it). Bindings persist in the session manifest as
before and `rewind` restores them.

### Talk: human dialogue event through the normal validator path (D59-D2)

`await engine.submit_player_message(client_id, target_agent_id, message, *, private=False) ->
PlayerReceipt`. An unbound or invalid client is a typed `rejected` receipt. The message is
validated through `GrammarValidator` + `SemanticValidator` against the bound agent's snapshot;
accepted input is queued for a tick boundary (the next tick, never mid-tick) and committed through
`gatekeeper.commit_turn` -> `Writer` as `:Event {kind:'dialogue'}` with `actor_key` = the
deterministic player key (`player_key_for(client_id)`, e.g. `player:alice`), the target as
`listener`, `visibility='PUBLIC'` by default, co-located Agent witnesses snapshotted exactly like
agent speech, and a tick-derived location from the bound agent. `decision_id`/`context_id`/turn id/
event key are deterministic; the command is included in `TickReport.commands` (digest-covered) and
replay re-commits it. It renders in the target's prompt as a normal `ZDARZ t=<tick> <player-key>:
"<summary>"` line at that tick, and the target is woken at that tick. Invalid payloads
(empty/blank, >1200 chars, Cypher tokens) are rejected with typed validator/schema codes and write
nothing. D94 extends this method with an optional `introduces_as` name claim and lets an agent
address `player:alice` with `SPEAK_TO` (see `### D94 extensions`).

### Possession: same typed actions for the bound agent (D59-D3)

`await engine.submit_player_action(client_id, action, *, agent_id=None, private=False) ->
PlayerReceipt` where `action` is an ordinary `AgentAction` (or mapping) from the existing action
union (`SPEAK_TO`, `MOVE_TO`, `BEGIN_TASK`, `COMPLETE_TASK`, `INTERACT_WITH`, `PAY_GOLD`,
`IMPROVISE`, `INTENT`, `WAIT`). Binding is enforced: unbound client -> `unbound_client`; an optional
`agent_id` mismatch -> `binding_mismatch`. The action runs the full `GrammarValidator` + intent
resolver + `SemanticValidator` chain (same references, co-location, conditions, affordances,
in-transit rule) and commits through the gatekeeper -> `Writer` with the same static templates and
guards — not the recorded-decision validator-skipping path. It uses a distinct turn namespace
(`player`) and lease owner (`player-worker`) so it cannot silently no-op against the bound agent's
S1 turn; `decision_id`/`context_id`/turn id are deterministic, the command and turn report are
digest-covered and replay re-commits. One actor per agent per tick: an accepted possession action
replaces the bound agent's S1 turn for that tick (no model call for that agent); a second pending
possession action for the same agent/tick is rejected `pending_conflict`; with no submission the
agent turns normally. There is no god mode: the same validators stop a human that would stop an
agent.

### Private speech (D59-D4)

`private=True` before `submit_player_message` or on a `SPEAK_TO` `submit_player_action` writes the
dialogue `:Event` with `visibility='PRIVATE'` and `owner_id` = the listener agent (new
`Visibility.PRIVATE` enum member; the model guard requires `owner_id` and C12 checks it), creates
no witness `PARTICIPATED_IN` edges, and sends the next-tick `AGENT_SPEECH` stimulus to the listener
only. Third-party retrieval and prompts cannot reach the Event (participation-gated +
visibility-owned). **Disclosure (host/GM trust level):** the trace remains the authoritative host
evidence (D58-D3) — a private line's content is visible in `TickReport.commands[*].action.dialogue`,
`socius view` and the JSONL trace; a filtered/redacted spectator projection is out of scope. Human
speech is public by default. Private speech **addressed to a Player** is parked/out of scope
(D94-D9).

### Spectator (D59-D5)

An unbound client is a spectator: no `Player`, no talk or possession
(`submit_player_message`/`submit_player_action` reject with `unbound_client`) and no write
authority (only `Writer` inside a driver is reached via the validated paths; the one client write,
`submit_external_event`, remains D54/D58 ingress with receipts). A spectator reads the session
through `TraceView` / `socius view` / the trace JSONL and sees the full authoritative trace,
private command content included (the D4 disclosure).

### Input timing (D59-D6)

Human input (talk or possession) is queued and drained at the next tick boundary; an in-flight
tick/S1 turn is never interrupted. A submission arriving while a tick is in flight returns status
`queued` with `target_tick = tick+1` (never applied mid-tick); a full pending queue returns
`deferred` (`queue_full`). "The NPC is waiting" (deferred/routine target) is woken at the next tick
by the input; an in-transit agent is still refused by the same in-transit validator (`E_IN_TRANSIT`
for possession) and receives talk after arrival.

### Receipts

`PlayerReceipt` (exported) fields: `kind` (`dialogue`/`action`), `player_id`, `agent_id`, `status`
(`accepted`/`queued`/`rejected`/`deferred`), `queued`, `reason` (validator/error code or
`unbound_client`/`binding_mismatch`/`pending_conflict`/`queue_full`/`duplicate_pending`/
`invalid_client_id`), `detail`, `target_tick`, `decision_id`, `context_id`, `turn_id`, `event_key`.
Final per-tick outcomes are attached to `TickReport.player_outcomes` (digest-excluded diagnostics);
submission-time validation returns a typed `rejected` receipt with the validator code and writes
nothing (accepted input is revalidated against the fresh boundary snapshot). Each per-tick input
is recorded as a `PlayerTurn` in the session bundle.

### D94 extensions: the player as a named, addressable speaker (D94-D2..D94-D8)

D94 keeps D59-D1 unchanged (`Player` is a `:Entity:Player`, never an `:Entity:Agent`, no god mode)
and **extends** D59-D2 rather than replacing it. The human stays a distinct speaker (owner option B,
chosen over speaking in the bound agent's voice) and becomes a participant NPCs can name, address
and reply to; D93's identity rules apply to the player too.

**Named speaker on the prompt path (D94-D2).** A `:Entity:Player` reference renders in an
observer's context as `player:alice (<claim|nieznajomy>)`: the key stays intact, never an
`AGENT a:...` line, never `a:player:*`, and never the Player node's true `name` prop unless the
observer learned a claim. A Player node present in an observation slice renders as its own
`GRACZ <ref>|d=<depth>` line. Names are learned only through introductions:
`submit_player_message(client_id, target_agent_id, message, *, private=False,
introduces_as=None)` accepts an optional `introduces_as` (1..40 chars, validated like dialogue
including the Cypher-token leak check); when present, the same turn commit writes per-observer
`(Agent)-[:CALLS]->(:Player)` name claims (`T27_player_introduce`) for the listener and the
co-located witnesses, `evidence_event_id` = the speech `Event`; a re-introduction supersedes the
claim in place. C15/INV-16 accepts a `:Player` target for `CALLS` (the observer stays an `Agent`).
The deterministic decision/context ids are unchanged when `introduces_as` is `None`; when it is
set, `("introduces_as", str(value))` is appended to the id inputs.

**Addressable listener (D94-D3).** `SPEAK_TO.target_agent_id` may name an existing
`:Entity:Player`: validators allow `Agent` or `Player` for `SPEAK_TO` (`PAY_GOLD` stays
Agent-only). A Player has no `LOCATED_IN`; its location is derived from the bound agent's open
`LOCATED_IN` (`bound_agent_key` stamped by `T23_player_speak`), and co-location is enforced
against that bound-agent location. `T2_speak` MATCHes an existing Agent or Player listener (no
phantom `:Entity:Agent` is ever created); `T26_speak_target_present` enforces the same
co-location at commit. A non-existent `player:*` target is refused typed
(`E_REF_UNKNOWN_NODE`). Public speech to a Player is supported; private speech addressed to a
Player is parked/out of scope.

**Replies and questions close both ways (D94-D4).** `recent_events` collects Player listener
targets, so a player's question addressed to an agent surfaces in that agent's `PYTANIA` and
closes when the agent's later `SPEAK_TO` targets `player:alice`; question candidates addressed to
an agent from the player still work; a witness to a player-to-agent question addressed to someone
else does not see it. The harness answerhood metrics count `player:*` targets like Agent targets.

**Human speech is trust-neutral (D94-D5, closes TD-270).** Player speech (public or private)
writes no `relation_note` and moves no `KNOWS` trust/affinity edge or version: a `:Player` has no
`KNOWS` edge and D91-D5.2 stays Agent-to-Agent. An agent's `SPEAK_TO` with a Player listener also
writes only the speech `Event` (no `relation_note`/`introduce`). This is a recorded design
decision, not a gap: a human's words do not change an NPC's recorded trust or affection.

**Same-tick attribution (D94-D6, TD-273).** Player talk and the bound agent's S1 turn may both
happen in the same tick; they are two distinct actors/`Event`s (`player:alice` vs the bound agent)
in a deterministic order (player talk commits before S1 turns, and player talk commands precede
agent commands in `TickReport.commands`). A player utterance does not suppress the bound agent's
S1 turn (only possession actions replace the turn per D59-D3); a listener sees two distinct named
speakers and a reply addresses the right asker. The society speech chart and the town2d label show
the human as `you (alice)`, never the raw `player:*` key.

**Dispatch contract (D94-D7, TD-265).** Non-Agent actor commands (`player:*`) are excluded from
`adapter.apply_actions` dispatch: they remain in `TickReport.commands` (digest- and
replay-covered), `TickReport.dispatch_failures` stays 0 and a player-dialogue tick is not
degraded. Shared adapter dispatch is per-command fault-isolated:
`AbstractEnvironmentAdapter.apply_actions` dispatches each fresh command separately, raises
`AdapterCommandFailures` (exported from `socius_engine.simulation`, with `.failures` and
`.applied_ids`) when only some commands fail, and re-raises the original exception when every
command fails. Existing session/replay digests are byte-identical when no player input is present.

**Prompt and manifest (D94-D8).** The pinned S1 `SYSTEM_PROMPT` (and `STRUCTURED_HINT_TEXT`) gain
a clause: a human participant with a `player:...` identifier may speak, their name is learned only
when they give it via `SPEAK_TO.introduces_as`, and a human's words do not change the agent's
recorded `KNOWS` trust/affection. The structured hint also lists
`"target_agent_id":"a:...|player:..."` for `SPEAK_TO`. A prompt text change makes the prompt
manifest `pair_required` (a recorded provider pair, D70 V6) with a recorded pair — not a mock-only
re-stamp.

### D94 compatibility

D59's original "no prompt change" claim no longer holds after D94 (the pinned S1 prompt and
structured hint gained the participant clause), so it is replaced by this paragraph. D94 adds no
`AgentDecision` schema change and no new dependency; `AgentKind.PLAYER` is still inert; D59-D1 is
preserved (the Player is never an `:Entity:Agent`, and there is no god mode). Default profiles and
digests are byte-identical when no player input is submitted; session bundle compatibility is
unchanged (the additive `player_turns` field and replay/rewind re-commit of participant turns are
as in D59). Because the prompt text changed, the prompt manifest is `pair_required` with a
recorded pair (mock re-stamp only if the pinned digest moves). Out of scope: filtered spectator
projection, in-flight interrupt/cancellable inference, possession of two agents by one client or
shared control, god-mode/admin/direct writes, HTTP/WS/auth, D7 conversation threads, D60 geometry,
changing the agent-to-agent witness model, player-to-player dialogue, private speech addressed to
a Player, multiple bindings per agent, auth/approval signatures and transport (D94-D9).

### D95 extensions — dialogue on any action

D95 removes the `E_SCHEMA_TYPE: dialogue requires SPEAK_TO` class (91/260 live, 157/526 D93 pair):
the words are spoken alongside the action instead of being discarded.

**Schema (D95-D2.1).** `AgentDecision.dialogue` (the existing optional top-level `str | None`,
max 1200) is legal on **any** action (`domain/decision.py` `_consistency` relaxed). `SPEAK_TO`
keeps its required `action.dialogue` as canonical speech; a differing top-level `dialogue` on a
`SPEAK_TO` decision is normalised to `action.dialogue`. `tone`, `private` and `introduces_as`
remain `SPEAK_TO`-only action fields — an extra key on another action model is still a typed
schema error. No new field on any action model.

**Commit (D95-D2.2/D2.3).** When a non-`SPEAK_TO` decision carries a non-blank top-level
`dialogue`, the gatekeeper (`orchestrator/gatekeeper.py`) appends **one `speak` write to the same
turn commit**, reusing `T2_speak`: public Event key `e_<turn>:speak:<idx>` with `idx` = the action
index in the commit — appended **last** for every action except `MOVE_TO`, where it is emitted
**first** (before `move`) so `T2_speak` still observes the pre-move origin stay at the departure
tick (`PAY_GOLD` speak idx 2, `WAIT` speak idx 1, `MOVE_TO` speak idx 0 before `move`). The
public Event carries the actor, the listener and the co-located witnesses as `PARTICIPATED_IN`,
plus `OCCURRED_AT`. The listener is the action's own target agent when it has one
(`PAY_GOLD.target_agent_id`); otherwise there is **no addressee** (broadcast, the D93
`(do wszystkich)` form). Public only, tone neutral, no `relation_note` — trust/affection changes
only through the action's own effect. For `MOVE_TO` + dialogue that means the speech Event's
`OCCURRED_AT` points at the pre-move origin, the actor + co-located witnesses are
`PARTICIPATED_IN` (broadcast, no listener, no `relation_note`, trust-free), and its next-tick
`AGENT_SPEECH` stimulus targets those witnesses. The stimulus enqueue
(`orchestrator/tick_turns.py`) sees the appended speech write, so its listener and co-located
witnesses are woken on the next tick like a `SPEAK_TO`.

**Validation (D95-D2.4).** A decision-level `dialogue` passes the same length and leak guards as
`SPEAK_TO.dialogue`; a Cypher-token leak is refused with `E_CYPHER_LEAK` at JSON pointer
`/dialogue`. The repeated-dialogue gate (`E_REPEATED_DIALOGUE`) covers decision-level dialogue too.
The action's own validators are untouched.

**Deterministic repair table (D95-D3.1, `orchestrator/turn_envelope.py`).** Applied only to
remaining malformed shapes; every application is counted in `repair_applications` (a *missing*
`action.dialogue` on `SPEAK_TO` stays `E_SCHEMA_MISSING_FIELD`, not repaired):

| Rule | Shape | Action | Counter |
|---|---|---|---|
| R1 | `tone`/`private`/`introduces_as` on a non-`SPEAK_TO` action (action- or decision-level) | field dropped, action committed if it validates without it | dropped-key histogram |
| R3 | `SPEAK_TO` whose present `action.dialogue` is blank | repaired to `WAIT` (`duration_ticks=1`) | `empty_speak_to` |
| R4 | differing non-empty decision-level `dialogue` on `SPEAK_TO` | normalised to `action.dialogue` | `dialogue_overridden` |
| R5 | blank decision-level `dialogue` on a non-`SPEAK_TO` action | dropped | `blank_dialogue_dropped` |

**Unknown-target repair (D95-D3.3).** A `target_agent_id` (`SPEAK_TO`/`PAY_GOLD`) that does not
resolve as a key but matches **unambiguously** the observer-scoped display name/claim of exactly
one prompt-visible `Agent`/`Player` is resolved to that key before validation and counted in
`target_name_repairs`. Ambiguous or unmatched targets stay the typed `E_REF_UNKNOWN_NODE` /
`E_REF_UNKNOWN_AGENT` refusal, whose repair hint lists the visible candidate keys.

**Diagnostics (digest-excluded `TurnDiagnostics`).** `repair_applications: dict[str, int]`,
`target_name_repairs: int`, and `appended_speech: dict[str, str]` (event key → spoken text,
bounded to 400 chars).

**Prompt (D95-D2.5).** The pinned S1 `SYSTEM_PROMPT` and structured hint gain one clause: an
optional `dialogue` may be added to any action and is spoken alongside it publicly, while
`SPEAK_TO` keeps its own `dialogue` and `tone`; the `dialogue requires action SPEAK_TO` rejection
message is gone.

**Demo bridge rider (TD-287, `examples/bridge/server.py`).** `DemoBridge` gains
`--capture-rejections` (off by default) and `--rejection-excerpt-chars` (`0..8192`, default 2048),
which set the engine's `capture_rejections` / `rejection_excerpt_chars` so a live trace records
bounded, redacted rejected-payload excerpts; `/api/health` reports both fields. Both the live and
the replay path resolve these flags through the same `_apply_capture_settings` helper, so an
explicit `--rejection-excerpt-chars 0` is honored on replay too (out-of-range values raise).

## Coordinates and geometry (D60)

D60 adds an optional, adapter-owned geometry seam: the host maps location keys to 3D points and
carries agent positions privately, while the core stays coordinate-free. Nothing here adds a
coordinate to `domain/`, `graph/cypher/**`, prompts, validators, `TickReport` or
`TickReport.deterministic_digest()`.

### Ownership and contract (D60-D1, D60-D2)

- The adapter owns the mapping `Location.key ⇄ (x, y, z)`. Coordinates are **adapter-private
  ephemera**: never persisted, never rendered in prompts, never digested, and never a second source
  of truth — `Location.key` is authoritative.
- `MoveTo` and `AgentDecision` have **no coordinate field**; there are no model-emitted coordinates.
  A schema field would move `action_schema_sha256` and, because pydantic serialises defaults, the
  digest of every future `MOVE_TO` tick at default, so the schema stays untouched.

### Pathing and reconciliation (D60-D3)

The **graph owns topology and time** (`CONNECTS`, `find_route`, `travel_ticks`, arrival ticks,
in-transit isolation, `E_LOCATION_UNREACHABLE`); a coordinate never satisfies or bypasses a route
check. The **adapter owns points in space** (how a location looks and traverses, distances,
animation, per-move points). If geometry disagrees with the route graph, the graph wins and the
adapter handles it.

### Payload seam: host-supplied `target_position`

A host maps the existing `MOVE` `WorldCommand` (`target_id = l:<location>`) and may accept an
optional `target_position` key in `WorldCommand.payload` — **only when the host supplies it**.
Unknown payload keys are tolerated by the reference adapters and are inert to validation and the
digest (`WorldCommand` is not digested; `TickReport` digests `DispatchCommand.action`).
`WorldFixture` remains `extra="forbid"`, so coordinates in a fixture are rejected at load time.
There is no `target_position` on `MoveTo`; a future model-emitted schema variant is parked (it would
need a prompt/schema change plus a recorded provider pair).

### Units, precision and missing coordinates

- A coordinate is three finite floating-point components `(x, y, z)` in adapter-defined units (the
  demo adapter uses abstract world units). The core has no unit or precision policy; equality,
  rounding and nearest matching are entirely the adapter's choice.
- Mapping methods return `None` for an unknown/unmapped key or point. A coordinate is never required
  for movement or validation: `Location.key` still works when no coordinate exists.
- If a host supplies no `target_position`, the adapter may use its own location point. Malformed
  optional values are the adapter's responsibility — the reference adapter falls back to the mapped
  location point (ignoring the malformed value) without aborting the tick.

### Capability and conformance (D60-D5)

`AdapterCapabilities.supports_coordinates: bool = False` is an additive frozen-dataclass field,
default off (`ScriptedAdapter`, `NullAdapter` and `AdapterSkeleton` stay `False`; not part of
`TickReport`, so no digest or prompt impact). `socius_engine.testing.run_adapter_conformance` checks
it: default `False` is valid; `True` requires the adapter to expose the documented mapping contract:

- `location_coordinates(location_key: str) -> tuple[float, float, float] | None` — the mapped point
  for a location key, or `None` for an unknown/unmapped key.
- `location_key_for_position(position: Sequence[float]) -> str | None` — the location key for a
  point, or `None` for an unknown/unmapped point.

Both must be callable on an adapter declaring `supports_coordinates=True`, unknown keys/points must
return `None`, and every `Location` in the adapter's `WorldSnapshot` must have a finite 3-float
coordinate that maps back to the same key.

`socius_engine.simulation` exports the reference demonstration adapter `CoordinateReferenceAdapter`
(and `DEMO_COORDINATES`). It maps demo locations, tracks agent positions privately, handles `MOVE`
against its own points including an optional host-supplied `target_position`, ignores unknown payload
keys, and exposes an optional `agent_position(agent_id)`. Coordinates remain out of observations,
snapshots, checksums and reports.

### Honest limits and parked items (D60-D4, D60-D6)

No line-of-sight or geometric perception in D60; `get_observations()` has no engine consumer today,
so wiring an adapter perception path is out of scope and parked. If a host ever needs LOS, the
adapter computes it and would report it through `Observation.meta`/`visible_agents` (parked).
Also out of scope: geometric validation, a physics engine, rendering, mesh/collision; any change to
route/travel-time semantics; model-emitted `target_position`; and touching the checked-in historical
traces that already fail `socius replay`.

## Courtship and partnership (D99)

D99 adds a relationship layer above `KNOWS`: a symmetric **`PARTNER`** relation reached only
through an agent-driven, two-step courtship handshake. No new external action type, no new
`TickReport` field and no new setting: partnerships are graph edges plus committed `Event` nodes.

**Three typed actions** (`domain/actions.py`, discriminated union `AgentAction`), all with a
single `target_agent_id` (Agent-only) field and the common optional `rationale`/`dialogue`:

- `PROPOSE_PARTNERSHIP { target_agent_id }` — writes a PUBLIC `courtship` proposal `Event`
  (`T30_propose_partnership`, actor + target + co-located witnesses) and **no** `PARTNER` edge.
- `ACCEPT_PARTNERSHIP { target_agent_id }` — accepts a pending proposal from
  `target_agent_id`: writes the symmetric `PARTNER` edges and a `partnership` `Event` in one
  transaction (`T29_partner`, deterministic key order, both agent versions guarded).
- `DECLINE_PARTNERSHIP { target_agent_id }` — writes a PUBLIC `courtship_declined` `Event`
  (`T31_decline_partnership`) and no edge. **A decline is a normal committed outcome**, never an
  `E_*` refusal (degraded-rate and metrics stay clean); only a dead/unknown target or a missing
  proposal refuses it.

The decision envelope (`orchestrator/turn_envelope.py`) knows the three actions in
`_ACTION_FIELDS`, `_TARGET_FIELD_BY_TYPE` and the mechanical `_ALIASES` (`PROPOSE`, `ACCEPT`,
`DECLINE`); a missing target is never invented. The executor maps all three onto the
`OBSERVE` `WorldCommand` channel (`orchestrator/executor.py`), so the closed `ActionType` set is
unchanged.

**Pending-proposal handshake, derived from committed Events.** There is no stored pending node
(same idiom as the D74 question window): `open_courtship_proposal(events, actor_key=...,
target_key=..., tick=..., window=COURTSHIP_WINDOW_TICKS)` in `domain/trust.py` returns the latest
`courtship` `Event` from the target to the actor inside `[tick - window, tick]` that has no later
`partnership` or `courtship_declined` `Event` between the pair (either direction). Constants in
`domain/trust.py` (exported from `socius_engine.domain`): `COURTSHIP_WINDOW_TICKS = 20`,
`PARTNER_MIN_AFFINITY = 0.6`, `PARTNER_MIN_TRUST = 0.1`.
`orchestrator/context_builder.py` re-exports `COURTSHIP_WINDOW_TICKS` beside
`QUESTION_WINDOW_TICKS` (plus the two thresholds) and uses the same helper and gate for the
affordance line.

**Eligibility gates** (`courtship_refusal` in `orchestrator/validators.py`; enforced as
repairable refusals in `SemanticValidator`, re-checked in the gatekeeper as `TurnRejected` with
`guard="courtship:<reason>"`, `node=<target>`, `expected="eligible"`, `actual=<reason>`, and as a
Cypher backstop in T29/T30/T31):

| Condition | Code | Reason token / hint |
|---|---|---|
| unknown or non-Agent target | `E_REF_UNKNOWN_AGENT` | agent repair hint + visible targets |
| self target | `E_SELF_TARGET` | generic self-target rejection |
| dead actor or target | `E_AGENT_DEAD` | `AGENT_DEAD_REPAIR_HINT` |
| not co-located | `E_NOT_CO_LOCATED` | `courtship requires both agents to be at the same location` |
| missing/invalid/future `birth_tick` | `E_COURTSHIP_INELIGIBLE` | `age` (both must be adults, age >= 16) |
| either agent is a child | `E_COURTSHIP_INELIGIBLE` | `child` |
| either agent partnered to a living agent | `E_COURTSHIP_INELIGIBLE` | `already_partnered` |
| propose below affinity / trust | `E_COURTSHIP_INELIGIBLE` | `affinity` (< 0.6), `trust` (< 0.1), or `affinity+trust` |
| accept/decline without an open proposal | `E_NO_PROPOSAL` | `NO_PROPOSAL_REPAIR_HINT` (names the courtship window) |

Thresholds read the actor's active outgoing `KNOWS` edge (`affinity` default 0.5, `trust` default
0.0 — a missing edge therefore fails both). Age uses `age_days(birth_tick, tick)` +
`life_stage_for(...)` (`ADULT_AGE_YEARS = 16`).

**Death and exclusivity (D99-D5).** `T28_death` does not close a `PARTNER` edge, so a dead
partner's edge stays as memory and **does not block** a later living partnership; an endpoint
missing from the snapshot cannot be proven dead and blocks conservatively. One living partner per
living agent; there is no breakup/divorce action.

**Prompt, KRAW and affordance surface.** `PARTNER` joins `HOP1_TYPES` (symmetric traversal, not in
`DIRECTIONAL_TYPES`) and renders as a `KRAW …|PARTNER|…` line; `SYSTEM_PROMPT` lists the three
actions with the Polish handshake clause (thresholds, 20-tick window, decline as a normal outcome,
one living partner, dead-partner memory, no breakup), `STRUCTURED_HINT_TEXT` pins the three action
shapes and the rule sentence, `AFFORDANCE_LEGEND` names the courtship verbs and the `PARTNER`
relation, and `EVENT_SUMMARY_TEMPLATES` gains name-free `courtship_propose` / `courtship_accept` /
`courtship_decline` entries. The `DOSTĘPNE` line for a co-located Agent keeps its base verbs and
appends `PROPOSE_PARTNERSHIP` when `courtship_refusal(..., "PROPOSE_PARTNERSHIP")` is `None`,
`ACCEPT_PARTNERSHIP`/`DECLINE_PARTNERSHIP` when a pending proposal exists and is acceptable, and
the markers `|partner` (active tick-valid `PARTNER` edge either direction) and `|propozycja`
(pending proposal). Affordances are advisory only: validity is enforced by validator, gatekeeper
and template.

**Consistency.** `C19_partner` (`graph/cypher/checks/C19_partner.cypher`, `INV-20`,
`RULES["C19"]` in `orchestrator/consistency.py`) checks that every `PARTNER` edge is symmetric
with the same `since_tick`, has `since_tick <= tick`, connects two `:Entity:Agent` nodes, and that
at most one `PARTNER` edge per living agent leads to another living agent (dead-partner edges may
persist).

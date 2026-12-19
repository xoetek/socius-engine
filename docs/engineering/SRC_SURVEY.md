# Source survey

Architect-owned snapshot of read-only whole-`src` surveys produced by the `src-surveyor` project
agent (`.pi/agents/src-surveyor.md`). This is planning input, not a gate contract and not cleanup
authorization. Cleanup candidates are only *noted for* [`TECH_DEBT.md`](TECH_DEBT.md) (cleaner-owned);
nothing here is approved work.

## Latest survey — 2026-12-19, `main` @ `d369e6e` (no active gate)

Scope: all 75 `.py` files under `src/socius_engine/**` (~10,362 LOC), read-only. The surveyor read
every file plus `tests/**`, `migrations/**`, `world/demo_v1.json`, `graph/cypher/**`, `Makefile`,
`pyproject.toml`. No file was modified. No focus was requested, so the whole tree was covered.

Status legend: `wired` · `partial` · `dead-candidate` · `stub`.

### Top findings

1. **Layer discipline holds, with one documented exception.** `domain/**` has no driver/HTTP import;
   only `graph/` opens sessions; only `Writer` mutates. But `repository.py:84,143,211` and
   `writer.py:80,98,113,131,173` still embed inline Cypher instead of the static
   `graph/cypher/*.cypher` files, contradicting `queries.py:3-7`.
2. **S1 turn path is fully wired and is the only end-to-end product path.** `cli/commands/run.py:96-130`
   → `orchestrator/turn.py:520-914` (retrieve → context → infer → normalize → validate/repair →
   gatekeeper → writer → executor).
3. **Likely live bug: S2 reflections are silent no-ops.** `gatekeeper.py:191` builds
   `turn_id = f"{session}:{tick}:{agent}"`, identical to S1 (`run.py:104,110` share `session_id`).
   `writer.py:96-104` returns `WriteOutcome(replayed=True)`; `synthesizer.py:226-233` ignores
   `replayed`, so the reflection is not written yet counted as `committed`.
4. **Declared-but-unimplemented write surface.** `gatekeeper.py:102` raises `NotImplementedError` for
   `INTERACT_WITH` verbs other than `TAKE`; `writer.py:180-183` raises for
   `promote_fact|retract_fact|create_task|transfer_item` (`domain/writes.py:27-31`); `T3_assert_fact`
   exists but `Writer._params` (`writer.py:207-228`) never binds its required parameters →
   `ParameterMissing`.
5. **`AgentDecision.memory_proposals` is validated but never committed** (`domain/decision.py:232-250`,
   `gatekeeper.py:49-104`) — INV-14 belief writes absent on the runtime path.
6. **Other runtime defects.** `tick_engine.py:96` wraps external adapter events with
   `actor_id=""`, violating `NonEmpty|None` (`decision.py:52`) and raising out of `run_tick`;
   `tick_engine.py:116-119` silently skips all turns in the batched branch when the runner lacks
   `prepare`; `context_builder.py:139-140` `_authorised` returns the full slice when the root agent
   node is missing (silent ACL bypass instead of fail-closed); `T3_assert_fact.cypher:23-27` creates
   an Event without `visibility` (would trip `C12_visibility_null`); `T7_item_claim.cypher` does not
   set `Item.owner_id`.
7. **CLI/Makefile mismatch.** `Makefile:29` passes `--batch-size 16 --scenario scale`, neither
   accepted by `cli/commands/run.py:27-46`; batching (`orchestrator/batching.py`) is never enabled
   from `socius run`; `common.py:29-38` only loads `demo`.
8. **Test gaps.** Zero CLI tests (no `typer.testing` anywhere); zero tests for `graph/dialect.py`,
   migration checksum immutability (`ImmutableMigrationError`), `Writer` T3 params,
   `domain/invariants.py` (`INVARIANTS`/`CHECK_BY_INVARIANT` have no consumer),
   `domain/errors.py` (11+ `ErrorCode`s never raised); `synthesizer.py` commit path is only tested
   against a stub gatekeeper that always raises (`tests/unit/test_synthesizer.py:26-33`).
9. **Migrations/schema.** `Contradiction` has no constraint and no writer (INV-15 vacuous);
   `_Run` constraint targets a node type never written (`Run` model unused); `WorldState.active_tick`
   always `NULL` (`seed.py:253`, `writer.py:80`); `V004` fulltext index `fact_text_ft` never queried;
   `V003` `rel_debt_open` maintained only by seeding; `V006` `agent_activation` index unused by
   `activation_signals.cypher` (`repository.py:196-210`, itself an N+1 read per agent per tick).
10. **Dead/unreferenced candidates** (see cleanup list below): `graph/dialect.py` reachable only via
    `MigrationRunner.for_uri` (`migrations.py:58`), which nothing calls; `inference/grammar.py`
    (no `.gbnf` file exists in the repo); `telemetry/timing.py` (no consumer; real imports use
    `simulation.rng`); `api/__init__.py` (3-line stub); `simulation/adapter.py:146,234` `on_tick_end`
    never invoked by `TickEngine`.

### File inventory (status per file)

`domain/` — `__init__` wired · `actions` wired · `decision` wired · `diagnostics` wired · `enums`
wired (indirect tests) · `errors` wired (11+ unused codes) · `ids` wired · `invariants` **partial**
(registry unused, INV-15 has no writer) · `models` **partial** (`WorldState`, `Migration`, `Run`,
`Contradiction`, `EntityBase` never instantiated in src) · `ontology` wired · `predicates` wired ·
`task_fsm` wired (`assert_transition` tests only) · `validation` wired · `writes` **partial**
(4 kinds without templates/mappers).

`graph/` — `__init__` wired · `budget` wired · `connection` wired · `dialect` **dead-candidate** ·
`maintenance` wired · `migrations` wired (immutability path untested) · `queries` wired (`_load`
returns `{}` on missing dir, `:43-47`) · `repository` wired (inline Cypher, N+1 activation reads) ·
`retriever` wired (`render/render_with_budget` tests only) · `seed` wired (ignores edge types other
than `LOCATED_IN`/`KNOWS`) · `serializer` **partial** (product path uses `ContextBuilder`) ·
`snapshot` wired · `writer` **partial** (unimplemented kinds, T3 params, `active_tick` always NULL,
inline Cypher).

`orchestrator/` — `__init__` wired · `activation` wired · `batching` wired (bench/tests only; docstring
claims duplicate-id fail-closed, dict collapses silently, `:60`) · `conflict_suite` wired ·
`consistency` wired · `context_builder` wired (`_authorised` bypass, dead `out[-1] += ""`, AGENT core
can exceed budget) · `event_queue` wired (docstring vs sort mismatch) · `executor` wired ·
`gatekeeper` **partial** (`NotImplementedError` verbs, `memory_proposals` unmapped, `turn_id`
collision, shared lease owner default) · `synthesizer` **partial** (`replayed` ignored, one `reflect`
node for all proposal kinds, default `strict_graph_version=True` races next tick) · `tick_engine`
**partial** (`actor_id=""`, batched skip, `deadline_ms` unused, `stage_ms/conflicts/commit_tx_id`
never populated, `on_tick_end` never fired) · `turn` wired (`memory_proposals` dropped, `_last_said`
updated pre-commit, `E_CONTEXT_STALE` unreachable on product path, `_fill_task_ref` keeps `Task:`
prefix) · `validators` wired (`expected_graph_version` never passed).

`cli/` — `main`, `commands/{bench,common,conflict_test,consistency,db,gen_world,init_world,replay,run,view}`
all **wired**, zero CLI tests. Notable: `bench.py:269` `consistency_ok` hardcoded `True`,
`scenarios[0]` only (`:243`); `replay.py:79` `--into-session` unimplemented; `view.py:105-110` `--tui`
ignored; `gen_world.py:22` writes JSON to a `*.yaml` default path; `common.py:71` /
`conflict_test.py:52` / `bench.py:182` build `MigrationRunner(driver)` not `for_uri`.

`inference/` — `__init__` wired · `capabilities` wired · `client` wired · `errors` wired ·
`factory` wired (only `run.py` uses it; `bench.py:193-204` bypasses, so S2 key isolation is not
applied in bench) · `grammar` **dead-candidate** · `mock` wired.

`simulation/` — `__init__` wired · `adapter` wired (`on_tick_end` never called) · `rng` wired ·
`scripted` wired (`_event_cursor` write-only, `_events_for` drops scripted `location`,
`world_fixture_payload` no src caller) · `scripted_inference` wired (bench only; hardcoded demo ids) ·
`worldgen` wired.

`telemetry/` — `__init__` wired · `timing` **dead-candidate** · `tracing` wired (no direct test).

`adapters/` — `__init__` wired · `baselines` **partial** (`hashing_embed` stand-in for MiniLM;
`graphrag_tokens` tests only).

`config/` — `__init__` wired · `settings` wired (unused fields: `max_queue_wait_ms`,
`consistency_interval`, `trace_dir`, `run_seed`, `log_level`, `api_cors_origins`).

Top level — `__init__` wired · `api/__init__` **stub**.

### Triage (decided in this pass)

- **No gate promoted.** The only active contract slot is already spoken for: **D30** (ship the D23
  agency capability) is queued in `BACKLOG.md`. Nothing from this survey was added to `TASKS.md`.
- **Backlogged** in [`BACKLOG.md`](BACKLOG.md) § “Source-survey triage (2026-12-19)”:
  - **D34** — S2 reflection turn identity / `replayed=True` counted as `committed` (correctness).
  - **D35** — write/action surface completion + static-query parity (`InteractWith` verbs, missing
    write templates, `T3_assert_fact` params, `memory_proposals`/INV-14, inline Cypher → `cypher/`).
  - **D36** — tick/context defects: external-event `actor_id`, batched-branch silent skip,
    fail-closed `_authorised`, `deadline_ms`/`stage_ms`/`conflicts`/`on_tick_end`,
    `expected_graph_version` wiring, `T3` Event `visibility`, `T7` `owner_id`.
  - **D37** — product-CLI parity + test gap closure: `--batch-size`/scale scenario vs `Makefile:29`,
    `typer.testing` CLI smoke tests, migration-checksum and invariant-registry tests.
- **Cleanup candidates — noted for `TECH_DEBT.md` (cleaner-owned), not authorized here:**
  - `graph/dialect.py` (only reachable via unused `MigrationRunner.for_uri`) — wire or delete.
  - `inference/grammar.py` (no `.gbnf` artefact in the repo) — wire or delete.
  - `telemetry/timing.py` (no consumer) — delete.
  - `api/__init__.py` + `settings.api_cors_origins` — dead stub package.
  - Unused exports/symbols: `GraphRAGRetriever.render*`, `ScriptedAdapter.world_fixture_payload`,
    `baselines.graphrag_tokens`, `task_fsm.assert_transition`, `ontology.normalize_key`,
    `settings.max_queue_wait_ms|consistency_interval|trace_dir|run_seed|log_level`.
  - Never-instantiated `domain/models.py` classes (`WorldState`, `Migration`, `Run`, `Contradiction`,
    `EntityBase`) and the never-invoked `adapter.py on_tick_end` hook.
  - Unused indexes/columns: `V004 fact_text_ft`, `V006 agent_activation`, `WorldState.active_tick`.
  - Inline Cypher strings in `repository.py`/`writer.py` (also D35 scope) and `seed.py` ignoring
    non-`LOCATED_IN`/`KNOWS` edge types.
  - `domain/errors.py` 11+ never-raised `ErrorCode`s; `context_builder.py:340` no-op statement;
    `batching.py:4` docstring vs `:60` dict collapse; `event_queue.py:3` docstring vs `:47` sort.

The cleaner owns `TECH_DEBT.md` and assigns IDs; the architect did not edit it in this pass.

## How to refresh

```text
/survey-src [optional focus]
```

The surveyor is read-only: it inventories every `src/socius_engine/**/*.py` file as
`wired` / `partial` / `dead-candidate` / `stub`, with `file:line` evidence and suggestions.
The architect triages actionable items into `TASKS.md` / `BACKLOG.md`; cleanup candidates are routed
through `TECH_DEBT.md` and the cleaner.

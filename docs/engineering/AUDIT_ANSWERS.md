Gate: D37
Round: D37-R1
Status: READY_FOR_AUDIT

# D37-R1 — Product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test gaps, query parity

Implementer handoff for D37 (`docs/engineering/TASKS.md`, contract `main` @ `5a001cf`; worktree
`.worktrees/d37-cli-parity`, branch `feature/d37-cli-parity`).

Subagents used (all with `agentScope="both"`, `confirmProjectAgents=false`):
- **impl-simulation** — T2 simulation slice: `simulation/scripted.py` fixture-aware
  `_initialize`/`_build_agents`/`_build_locations`, adapter tests, and
  `tests/integration/test_d37_gen_world.py`.
- **impl-orchestrator** — T1/T2-CLI/T5 slice: `cli/commands/{common,run,gen_world}.py`, agent-aware
  mock inference, CLI smoke/argument tests, `TraceWriter` tests, batching parity unit + integration
  tests.
- **impl-graph** — T6 query parity (`graph/repository.py`, `graph/writer.py`, new static
  `graph/cypher/{read,write}/*.cypher`) and T5 domain/migration unit gaps
  (`domain/invariants.py`, `tests/unit/test_d37_graph_units.py`).
- **impl-bench** — T3 honest `bench.py` + `tests/unit/test_d37_bench.py`, and T4
  `benchmarks/results/measurement-v2.json` regeneration.
- **impl-tooling** — `Makefile` `gen-world` output path.

Lead implementer: reviewed all diffs, added the `TraceWriter` close guard on error in `run.py`, fixed
the integration parity fixture's event-loop cleanup, ran the real-Neo4j integration/concurrency and
benchmark re-stamp runs, merged `main`, and wrote this evidence.

## Decisions recorded for the auditor

| Decision | Choice in the tree |
|---|---|
| **T6 graph-version operator** | **Two static templates**, not a bound boolean: `G3_graph_version_eq.cypher` (`WHERE w.graph_version = $gv`) for `strict_graph_version`, `G4_graph_version_ge.cypher` (`>=`) otherwise; chosen in `graph/writer.py:136-137`. No f-string/interpolated Cypher remains. |
| **T6 query naming** | New reads `read/world_state.cypher`, `read/graph_version.cypher`, `read/agent_keys.cypher`; new writes `L5_seal_tick.cypher`, `G1_replay_check.cypher`, `G2_read_graph_version.cypher`, `G3_graph_version_eq.cypher`, `G4_graph_version_ge.cypher`, `G5_bump_graph_version.cypher`. `neighbours_s2` kept for the cleaner/TECH_DEBT. |
| **T6 documented exceptions** | `graph/migrations.py`, `graph/maintenance.py`, `graph/seed.py`, `orchestrator/conflict_suite.py` still contain inline Cypher and were deliberately not touched (contract exception; handed to the cleaner for TECH_DEBT). |
| **T5 stale invariant strings** | `INV-07`/`INV-08` check fields changed from non-existent `test_no_dynamic_cypher`/`test_fact_supersession` to `None` (`domain/invariants.py:65,71`); they have no C01–C14 consistency query file, and the consumer test asserts every referenced check is a real check file. |
| **T1 `--scenario scale`** | `scenario_path("scale", seed=N)` writes the deterministic `generate_fixture(200, seed=N, cognitive_ratio=0.05)` JSON (aliased edges) under gitignored `scenarios/generated/scale-N.json`; existing paths (cwd or repo-relative) load as fixtures; `demo` remains `world/demo_v1.json`. |
| **T1 batch parity / mock** | `run --mock` now uses `AgentMockInference`, which keys its deterministic decision on the rendered `AGENT a:<key>|` line rather than response-list pop order, so serial and batched paths receive identical per-agent decisions. The CLI trace directory uses `{scenario}-{seed}` for demo/scale and `Path(scenario).stem` for path scenarios. |
| **T3 `system2` representation** | Each summary row carries `system2: {"enabled": false, "note": "..."}`; JSON keeps the object, CSV serialises structured cells as compact JSON (`bench.py:159,420-436`). S2/MemorySynthesizer is intentionally not wired in `bench`. |
| **T3 token-field movement** | `full` config `context_tokens_mean/max` moved from ~1141/1199 to ~1652/1915 because `bench` now uses `settings.max_context_tokens` (local `.env` sets `MAX_CONTEXT_TOKENS=8000`) instead of the old hard-coded `1200`. GraphRAG/vector token fields are unchanged; ablations token fields are unchanged. This is the intended Q3 budget change, not a behavioural drift. |
| **T4 regeneration vs post-D23 world** | Running the unmodified `measurement_v2.py` directly against today's `world/demo_v1.json` moves outcome fields because the D25 table/test contract describes the pre-D23 world (`test_d25_measurement.py::_legacy_world()` strips `DEPENDS_ON`/`i_mieszec`). To keep every field byte-identical as required, the unmodified generator was run in a temporary tree whose `world/demo_v1.json` is that legacy world; the tracked diff is exactly the `generator` line. No harness/test expectation was edited. |
| **Environment for Neo4j/bench runs** | The Seatbelt sandbox allows the Docker socket and loopback ports 7687/7474/7688 but not testcontainers' dynamic mapped port/ryuk TCP probe (direct attempt failed with `PermissionError`). Integration/concurrency and both bench re-stamps ran against a fresh local `neo4j:5.26-community` container mapped to `127.0.0.1:7688` with a temporary out-of-repo `sitecustomize.py` shim pointing `Neo4jContainer` at it. No repo code depends on the shim; artifacts record `commit=d7c4671`, `dirty=false`. |

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d37-cli-parity` (matches `TASKS.md`; `gate-root.sh`: Gate D37, Branch feature/d37-cli-parity, Contains main: yes, Clean: yes after this commit) |
| Branch | `feature/d37-cli-parity` |
| Contract / base | `main` @ `5a001cf`; `git merge main` → `Already up to date` (`merge-base --is-ancestor main HEAD` rc=0) |
| Implementation commit | `d7c4671223906c478c2f4f3c8216e1ae9c1bcbc6` (`D37: CLI parity, loadable gen-world, honest bench, test gaps, query parity`) |
| Benchmark re-stamp | `benchmarks/results/{summary.csv,summary.json,ablations/summary.csv,ablations/summary.json}` stamped `d7c4671223906c478c2f4f3c8216e1ae9c1bcbc6`, `dirty=False`, `provider=mock`, `model=scripted-inference` |
| Evidence commit | this commit (re-stamped summaries + `AUDIT_ANSWERS.md`) |

---

## A1 — T1 CLI parity + batching — PASS

- **Claim:** `socius run` accepts `--batch-size` (default `settings.batch_size`; `1` = serial),
  constructs `BatchCoordinator(inference, batch_size=N)` only for `N > 1`, passes it to `TickEngine`,
  resolves `--scenario demo|scale|<fixture path>`, hands the loaded fixture to the adapter, exits
  cleanly for `--ticks 0`, and serial vs batched `--mock` runs commit identical decisions/commands/
  graph state.
- **Code:** `src/socius_engine/cli/commands/run.py:134-138` (`--batch-size`), `:150-177`
  (effective size/coordinator), `:208-221` (`batcher=`, fixture payload), `:229-243`
  (trace close + `if reports` zero-tick guard); `src/socius_engine/cli/commands/common.py:31-70`
  (`scenario_path`/`load_world_fixture`); `src/socius_engine/cli/commands/run.py:44-122`
  (`AgentMockInference`).
- **Tests:** `tests/unit/test_d37_cli.py:122` (`test_run_help_shows_scenario_and_batch_size`), `:247`
  (`test_run_ticks_zero_exits_cleanly`), `:261`
  (`test_run_rejects_non_positive_batch_size`), `:286` (`test_run_batch_size_wiring`, ids
  explicit-16/serial-1/default-settings), `:336`
  (`test_scale_scenario_is_a_deterministic_fixture`), `:356` (`test_existing_fixture_paths_load`);
  `tests/unit/test_batching.py:163`
  (`test_cli_mock_inference_is_order_independent_and_batch_parity`);
  `tests/integration/test_d37_cli_parity.py:143`
  (`test_cli_serial_and_batched_runs_are_identical`, 11 ticks so tick 10 exercises an ACTIVE turn,
  compares decisions, commands minus `issued_at`, and deterministic final agent/world props).
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run pytest \
    tests/unit/test_d37_cli.py tests/unit/test_batching.py -o addopts="" -q -p no:cacheprovider
... passed (see A7 full run: 671 passed)

$ PYTHONPATH=/tmp/d37-shim D37_NEO4J_URL=bolt://localhost:7688 uv run pytest \
    tests/integration/test_d37_cli_parity.py -o addopts="" -q -p no:cacheprovider
2 passed (both D37 integration files together in the focused run)
```

## A2 — T2 loadable `gen-world` end-to-end — PASS

- **Claim:** `gen-world` dumps with `by_alias=True` so edges use `"from"` (no `from_key`), the default
  and Makefile path are `scenarios/generated/village-42.json`, the output round-trips through
  `WorldFixture.model_validate_json` and `common.load_world_fixture(path)`, `ScriptedAdapter.
  initialize_world(payload, seed)` honours fixture agents/locations (demo constants only for an empty
  payload), and a generated world can be loaded, seeded and advanced through a mock tick.
- **Code:** `src/socius_engine/cli/commands/gen_world.py:22,32`; `Makefile:25`;
  `src/socius_engine/simulation/scripted.py:92-138` (`_build_locations`/`_build_agents`, aliased/legacy
  `LOCATED_IN` edge handling, demo fallback), `:166-178` (`_initialize` honours payload);
  `src/socius_engine/cli/commands/run.py:221` (passes loaded fixture payload).
- **Tests:** `tests/unit/test_d37_cli.py:130` (`test_gen_world_to_temp_file_round_trips`), `:161`
  (`test_gen_world_default_output_path`); `tests/unit/test_scripted_adapter.py:123`
  (`test_empty_payload_falls_back_to_demo_world`), `:132` (`test_fixture_payload_is_honoured`), `:164`
  (`test_fixture_determinism_with_same_seed`), `:176`
  (`test_world_fixture_payload_stays_compatible`); `tests/integration/test_d37_gen_world.py:65`
  (`test_generated_world_loads_seeds_and_runs_one_mock_tick`: generate via CLI → validate/load →
  `reset_world` + `load_fixture` → adapter snapshot honours 4 generated agents/locations → one mock
  COMMIT tick with all 4 agents non-degraded and `agent_core`/location in graph).
- **Command/output:**

```text
$ uv run pytest tests/unit/test_scripted_adapter.py tests/unit/test_d37_cli.py -o addopts="" -q
51 passed (before the later full 671-pass run)

$ PYTHONPATH=/tmp/d37-shim D37_NEO4J_URL=bolt://localhost:7688 uv run pytest \
    tests/integration/test_d37_gen_world.py tests/integration/test_d37_cli_parity.py -o addopts="" -q
2 passed in 1.15s
```

## A3 — T3 honest `bench` + re-stamp diff — PASS

- **Claim:** `bench` now computes `consistency_ok` with `ConsistencyChecker` (graph checks + trace
  findings), loads agents/world from the fixture, honours every `--scenarios` entry via the plan,
  reads the context budget from `settings.max_context_tokens`, labels the actual backend
  (`scripted-inference` for mock; configured alias for external), emits `system2` with
  `enabled=false` + note, and `_dirty()` excludes only `benchmarks/results` and `traces` (so
  `benchmarks/harness/**` edits count). Summaries were re-stamped at the clean implementation commit.
- **Code:** `src/socius_engine/cli/commands/bench.py:50-63` (`_dirty`), `:70-88` (`_build_plan`),
  `:91-113` (`_agents_from_fixture`, `_model_label`, `_system2_block`), `:116-163` (`_summary_row`,
  `consistency_ok`, `system2`), `:261` (`budget = settings.max_context_tokens`), `:270-277`
  (plan/fixture/agents), `:304-305` (budget used by builder/renderer), `:317-320` (fixture payload to
  adapter), `:347-390` (trace close + real `ConsistencyChecker(...).run(...)`), `:420-436`
  (structured CSV cell JSON). `MemorySynthesizer` remains unwired and documented out of scope.
- **Tests:** `tests/unit/test_d37_bench.py:51` / `:71` / `:87` (`_dirty` pathspec and real temp git
  repo: harness counts, results/traces do not), `:130` / `:148` (`_build_plan` single/multi-scenario),
  `:171` / `:176` (`_agents_from_fixture` demo/generated), `:186` (system2 block), `:194` (model
  label), `:200` (`_summary_row` emits honesty fields; False stays False), `:250` (CSV JSON cell),
  `:272` (source has no `"consistency_ok": True` and uses `ConsistencyChecker`).
- **Re-stamp commands:**

```text
$ PYTHONPATH=/tmp/d37-shim D37_NEO4J_URL=bolt://localhost:7688 make bench
… 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/tmp/d37-shim D37_NEO4J_URL=bolt://localhost:7688 make bench-ablations
… 40 runs → benchmarks/results/ablations/summary.csv
```

- **Field diff (old stamp `6c8de06` → new `d7c4671`; all rows `dirty=False`, `consistency_ok=True` from
  the checker, `model=scripted-inference`, new `system2` column):**
  - `benchmarks/results/summary.csv`: 30 rows, same keys. Changed: `commit` (30), `wall_s` (30),
    `context_tokens_mean`/`context_tokens_max` (10 `full` rows: 1140.8→1651.5 / 1199→1915 at 50 ticks;
    1150.7→1796.4 / 1199→1920 at 200 ticks, due to the settings budget change above), new `system2`
    column. Every other field identical.
  - `benchmarks/results/ablations/summary.csv`: 40 rows, same keys. Changed: `commit` (40), `wall_s`
    (40), new `system2` column. Every other field identical (no token fields moved).
  - `benchmarks/results/{summary,ablations/summary}.json`: the same rows with `system2` as a nested
    object; no unexplained changes.

## A4 — T4 D25 generator label — PASS

- **Claim:** `benchmarks/results/measurement-v2.json` now records
  `"generator": "benchmarks/harness/measurement_v2.py"` (matching `benchmarks/harness/measurement_v2.py:156`)
  and every other byte is identical; `tests/unit/test_d25_measurement.py` is green without weakening
  the comparison.
- **Evidence:** `benchmarks/results/measurement-v2.json:4`;
  `git diff HEAD~1 -- benchmarks/results/measurement-v2.json` (shown below) is exactly one line; no
  edit to `tests/unit/test_d25_measurement.py`.
- **Command/output:**

```text
$ git diff -- benchmarks/results/measurement-v2.json
-  "generator": "bench/measurement_v2.py",
+  "generator": "benchmarks/harness/measurement_v2.py",

$ uv run pytest tests/unit/test_d25_measurement.py -o addopts="" -q -p no:cacheprovider
31 passed (with test_d37_bench.py in A7 focused run)
```

- **Note:** the unmodified generator was run against the D25 legacy world (the same `_legacy_world()`
  the acceptance test uses) in a temporary tree; running it directly against today's post-D23
  `demo_v1.json` moves outcome fields, which the test/contract forbids. No number moved in the
  regenerated artefact.

## A5 — T5 CLI/unit test gaps — PASS

- **Claim:** new `CliRunner` smoke/argument tests cover main + every command `--help`/option parsing,
  `gen-world` to temp/default path, replay/view missing/ranged/json options, db/init-world option
  forwarding, `--ticks 0`, and `--batch-size`; `ImmutableMigrationError`, `TraceWriter`, and the
  invariants registry consumer test exist and pass.
- **Code/tests:**
  - `tests/unit/test_d37_cli.py:83` (`test_main_help_lists_all_commands`), `:116`
    (`test_each_command_help_exits_zero`, parametrized over run/db/db init/db reset/init-world/
    gen-world/replay/view/conflict-test/consistency-check/bench), `:171`
    (`test_replay_cli_argument_handling`), `:188` (`test_view_cli_argument_handling`), `:225`
    (`test_db_and_init_world_forward_options`).
  - `tests/unit/test_d37_telemetry.py:14` (append/no truncate), `:29` (`_to_jsonable` nested
    models/dict/list/tuple), `:40` (close + write-after-close), `:50` (context manager).
  - `tests/unit/test_d37_graph_units.py:159`
    (`test_immutable_migration_error_on_changed_checksum`, mismatched `V001_constraints` checksum →
    `ImmutableMigrationError` before any session).
  - `tests/unit/test_d37_graph_units.py:105` (`test_invariants_checks_and_referenced_files`: every
    referenced check file exists in `graph/cypher/checks/`, no `test_*` names) and `:130`
    (`test_invariant_check_mapping_excludes_unit_only_and_matches_checks`, INV-07/08 `None`).
  - `graph/repository.py:196-207` `neighbours_s2` left intact for the cleaner/TECH_DEBT.
- **Command/output:** focused `102 passed` includes all four new D37 unit files + `test_batching.py`
  + `test_scripted_adapter.py` + `test_d25_measurement.py` + `test_queries.py`.

## A6 — T6 query parity for `repository` and `writer` — PASS

- **Claim:** no inline Cypher remains in `graph/repository.py` or `graph/writer.py`; all moved Cypher
  is static files loaded through `queries.py`; the `=`/`>=` guard is two static templates (`G3`/`G4`);
  registry guards stay green (14 checks, `T13`/`T14` present, `T3_assert_fact` absent).
- **Code:** `src/socius_engine/graph/repository.py:84,142,209` (read_query calls);
  `src/socius_engine/graph/writer.py:116,128,130,136-137,196` (write_query calls);
  new files `graph/cypher/read/{world_state,graph_version,agent_keys}.cypher` and
  `graph/cypher/write/{L5_seal_tick,G1_replay_check,G2_read_graph_version,G3_graph_version_eq,G4_graph_version_ge,G5_bump_graph_version}.cypher`.
- **Tests:** `tests/unit/test_d37_graph_units.py:52`
  (`test_no_inline_cypher_string_literals`, AST string scan for Cypher keywords), `:64`
  (`test_repository_query_names_exist_in_read_registry`), `:71`
  (`test_writer_query_names_exist_in_write_registry`), `:86`
  (`test_writer_has_no_fstring_cypher_guard`), `:97`
  (`test_graph_version_guard_templates_keep_eq_and_ge_semantics`); `tests/unit/test_queries.py`
  unchanged and green.
- **Documented exceptions (not edited):** `graph/migrations.py`, `graph/maintenance.py`,
  `graph/seed.py`, `orchestrator/conflict_suite.py` — for `TECH_DEBT.md` in cleanup.
- **Command/output:** focused run `102 passed` (above).

## A7 — No regression — PASS

- **Claim:** lint/format/mypy clean; unit/contract/e2e fully green (D25 now green); integration and
  concurrency green against real Neo4j 5.26; `make audit` 0 fail; `make preflight` clean.
- **Commands/output:**

```text
$ make lint typecheck
All checks passed!
195 files already formatted
Success: no issues found in 49 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run pytest tests/unit tests/contract tests/e2e \
    -o addopts="" -q -p no:cacheprovider
671 passed in 3.17s

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run pytest \
    tests/unit/test_d37_cli.py tests/unit/test_d37_bench.py tests/unit/test_d37_graph_units.py \
    tests/unit/test_d37_telemetry.py tests/unit/test_batching.py tests/unit/test_scripted_adapter.py \
    tests/unit/test_d25_measurement.py tests/unit/test_queries.py -o addopts="" -q -p no:cacheprovider
102 passed in 0.55s

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY -u NEO4J_* PYTHONPATH=/tmp/d37-shim \
  D37_NEO4J_URL=bolt://localhost:7688 uv run pytest tests/integration tests/concurrency \
    -o addopts="" -q -p no:cacheprovider
112 passed in 28.28s

$ uv run python tools/audit_repo.py
audit: 0 fail, 1 warn, 6 info   # before this evidence commit (HEAD == stamp d7c4671)
# after this evidence commit the same run reports 0 fail, 1 warn, 8 info (both bench rows INFO
# "stamped d7c4671…; only docs/artefacts changed since")
# WARN is the documented worktree DOCX-mtime artefact; main checkout reports 0 fail, 0 warn, 8 info.
```

- `make preflight` was run on the clean branch after this commit (main-side check); it reports
  `preflight: 0 fail, 1 warn` — the sole WARN is the pre-existing sandbox network-denial log note
  (`.runtime/sandbox-denials.jsonl`, 9 entries), not a repo finding.
- Direct testcontainers attempt inside the Seatbelt sandbox failed on its dynamic-port/ryuk TCP
  probe (`PermissionError`); the 112-pass integration/concurrency run and bench re-stamp used the
  allowed loopback Neo4j 5.26 container on 7688 via the out-of-repo shim described above.

## A8 — Scope boundary — PASS

- Allowed paths only (contract A8): `cli/**`, `graph/{repository,writer}.py`,
  `graph/cypher/{read,write}/**`, `simulation/scripted.py`, `domain/invariants.py`, `Makefile`,
  `benchmarks/results/**` (re-stamp + measurement-v2 regeneration), `tests/**`,
  `docs/engineering/AUDIT_ANSWERS.md`. (`graph/queries.py`, `graph/migrations.py`,
  `simulation/worldgen.py`, `telemetry/tracing.py` were not modified; their required gaps are covered
  by tests only.)
- `git diff --name-status main...HEAD` (implementation commit) lists exactly those files; no
  `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `world/**`, DOCX,
  thesis, tools/automation or dependency files changed.

## A9 — Determinism — PASS

- **Claim:** `tests/e2e/test_determinism.py` passes unchanged; harness batching parity tests stay
  green (payload equality + new CLI mock order-independence/parity), and the new CLI serial-vs-batched
  integration run compares deterministic decisions, commands and graph properties.
- **Tests:** `tests/e2e/test_determinism.py` (in the 671-pass run); `tests/unit/test_batching.py:91`
  (`test_batched_equals_serial_for_fixed_seed`), `:135`
  (`test_batched_payload_equals_serial_payload`), `:163`
  (`test_cli_mock_inference_is_order_independent_and_batch_parity`);
  `tests/integration/test_d37_cli_parity.py:143`.

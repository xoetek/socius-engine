# AUDIT_REPORT

Gate: D37
Commit: 6fb0c7a633a95b2ae96e5e02fcd272af3bbe07e8
Verdict: PASS
Ready for merge: yes
Benchmark: re-stamped at d7c4671223906c478c2f4f3c8216e1ae9c1bcbc6 (dirty=false; only docs/artefacts changed since)
Waiver: none

> Round 81 — independent feature audit of gate **D37** (product-CLI parity, batching, loadable
> `gen-world`, honest `bench`, D25 label fix, test-gap closure, query parity) on
> `feature/d37-cli-parity`. Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D37`,
> `Worktree: .worktrees/d37-cli-parity`, `Branch: feature/d37-cli-parity`, `Lifecycle: feature`,
> decisions Q1–Q6 and A1–A9), resolved with `automation/workflow/gate-root.sh --status`; all
> evidence was read and all commands were run from the recorded worktree, never from `main`'s
> older `AUDIT_REPORT.md`. Read-only audit: only this file was written and committed; no
> `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`, DOCX,
> `docs/thesis/**`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `CLEANUP_ANSWERS.md`, `README.md`
> or `AUDIT_ANSWERS.md` was edited; nothing was merged, pushed or repaired.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d37-cli-parity` (matches `TASKS.md`; resolved by `gate-root.sh --status`) |
| Branch | `feature/d37-cli-parity` (matches `TASKS.md`) |
| Audited commit (branch HEAD before this report) | `6fb0c7a633a95b2ae96e5e02fcd272af3bbe07e8` (`D37: re-stamp mock benchmark summaries and record audit evidence`) |
| Implementation commit | `d7c4671223906c478c2f4f3c8216e1ae9c1bcbc6` (`D37: CLI parity, loadable gen-world, honest bench, test gaps, query parity`) |
| Contract/base (`main` at audit start) | `5a001cf97895e0366c873671eedce3209e912635` |
| Merge base / containment | `git merge-base --is-ancestor main HEAD` → rc=0; `gate-root.sh` `Contains main: yes` |
| Worktree state | clean (`git status --porcelain` empty) before and after all commands |
| Contract header | `Gate: D37`, `Lifecycle: feature` (actual phase: feature audit) |
| Waiver | none |

```text
$ automation/workflow/gate-root.sh --status
Gate: D37
Lifecycle: feature
Branch: feature/d37-cli-parity
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d37-cli-parity
HEAD: 6fb0c7a
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d37-cli-parity

$ git log --oneline main..HEAD
6fb0c7a D37: re-stamp mock benchmark summaries and record audit evidence
d7c4671 D37: CLI parity, loadable gen-world, honest bench, test gaps, query parity

$ git diff --name-status main...HEAD
M	Makefile
M	benchmarks/results/ablations/summary.csv
M	benchmarks/results/ablations/summary.json
M	benchmarks/results/measurement-v2.json
M	benchmarks/results/summary.csv
M	benchmarks/results/summary.json
M	docs/engineering/AUDIT_ANSWERS.md
M	src/socius_engine/cli/commands/bench.py
M	src/socius_engine/cli/commands/common.py
M	src/socius_engine/cli/commands/gen_world.py
M	src/socius_engine/cli/commands/run.py
M	src/socius_engine/domain/invariants.py
A	src/socius_engine/graph/cypher/read/agent_keys.cypher
A	src/socius_engine/graph/cypher/read/graph_version.cypher
A	src/socius_engine/graph/cypher/read/world_state.cypher
A	src/socius_engine/graph/cypher/write/G1_replay_check.cypher
A	src/socius_engine/graph/cypher/write/G2_read_graph_version.cypher
A	src/socius_engine/graph/cypher/write/G3_graph_version_eq.cypher
A	src/socius_engine/graph/cypher/write/G4_graph_version_ge.cypher
A	src/socius_engine/graph/cypher/write/G5_bump_graph_version.cypher
A	src/socius_engine/graph/cypher/write/L5_seal_tick.cypher
M	src/socius_engine/graph/repository.py
M	src/socius_engine/graph/writer.py
M	src/socius_engine/simulation/scripted.py
A	tests/integration/test_d37_cli_parity.py
A	tests/integration/test_d37_gen_world.py
M	tests/unit/test_batching.py
A	tests/unit/test_d37_bench.py
A	tests/unit/test_d37_cli.py
A	tests/unit/test_d37_graph_units.py
A	tests/unit/test_d37_telemetry.py
M	tests/unit/test_scripted_adapter.py
```

---

## 2. Task verification

| Task | Verdict | Evidence (independent check from the worktree) |
|---|---|---|
| **D37-T1 / A1** CLI parity + batching | **PASS** | `src/socius_engine/cli/commands/run.py:134-138` adds `--batch-size` (`None` → `settings.batch_size`), `:151-153` rejects `< 1`, `:173-177` builds `BatchCoordinator(inference, batch_size=effective_batch_size)` only when `> 1` and passes `batcher=batcher` into `TickEngine`; `:221` passes the loaded fixture to `env.initialize_world(...)`; `:240` guards `reports[-1]` for zero ticks. `common.py:31-68`: `demo` → `world/demo_v1.json`, `scale` → deterministic `generate_fixture(200, seed=seed, cognitive_ratio=0.05)` under gitignored `scenarios/generated/scale-<seed>.json`, existing cwd/repo paths load as fixtures. Tests: `test_d37_cli.py:122` (`--batch-size` in help), `:247` (`--ticks 0` clean exit and no `final tick`), `:261` (non-positive rejected), `:286` (wiring 16/serial-1/default-16), `:336` (`scale` deterministic 200/20/10 fixture, aliased edges), `:356` (existing fixture path); `test_batching.py:163` (order-independent mock and batched payload parity); real-Neo4j `test_d37_cli_parity.py:143` (serial vs batch-16 over 11 ticks commits identical decisions, commands minus `issued_at`, and agent/world properties). |
| **D37-T2 / A2** Loadable `gen-world` | **PASS** | `gen_world.py:22,32` defaults to `scenarios/generated/village-42.json` and dumps `by_alias=True`; `Makefile:25` writes the same `.json` path. `simulation/scripted.py:63-138,166-178`: `_payload_rows`/`_located_in_targets`/`_build_locations`/`_build_agents` honour fixture agents/locations and both `from`/`from_key` `LOCATED_IN` edges, falling back to `DEMO_AGENTS`/`DEMO_LOCATIONS` only for an empty payload; `run.py:221` forwards the loaded fixture. Tests: `test_d37_cli.py:130` (temp `gen-world` contains `"from"`, not `"from_key"`, round-trips `WorldFixture` and `load_world_fixture`), `:161` (default path), `test_scripted_adapter.py:123` (empty fallback), `:132` (fixture agents/locations/edges honoured), `:164` (same-seed determinism), `:176` (demo payload compatibility), real-Neo4j `test_d37_gen_world.py:65` (CLI generate → validate/load → reset/seed → adapter snapshot honours 4 generated agents/locations → one mock COMMIT tick with all 4 non-degraded and agent/location in graph). Independently also ran the product CLI path `gen-world → init-world --scenario <generated> → run --scenario <generated> --ticks 1 --mock --batch-size 2` against a local Neo4j 5.26 container: rc=0 with trace written. |
| **D37-T3 / A3** Honest `bench` + re-stamp | **PASS** | `bench.py:50-63` `_dirty()` excludes only `benchmarks/results` and `traces`, so `benchmarks/harness/**` counts; `:70-88` `_build_plan` loops every scenario; `:91-113` fixture-derived agents, mock label `scripted-inference`, and `system2={enabled:false,note:...}`; `:116-163` `_summary_row` takes the caller's real boolean, scenario, agent tick count and structured fields; `:261,304-305` budget from `settings.max_context_tokens`; `:270-277,317-320` fixture/agents/payload wired; `:347-390` real `ConsistencyChecker(...).run(...)` result and trace close; `:420-436` structured CSV cells as compact JSON. Tests: `test_d37_bench.py:51,71,87` (`_dirty` pathspec + real temp git repo: harness marks dirty, results/traces do not), `:130,148` (single/multi-scenario plan), `:171,176` (fixture agents, no hard-coded demo roster), `:186,194,200,250` (system2 block, model label, honesty fields with `False` preserved, CSV JSON cell), `:272` (source has no `"consistency_ok": True` and uses `ConsistencyChecker`). Independent diff of tracked JSON rows vs `main`: `summary.json` 30 rows — 20 changed only `commit/system2/wall_s`, 10 `full` rows also moved `context_tokens_mean/max`; `ablations/summary.json` 40 rows — all changed only `commit/system2/wall_s`; all rows `commit=d7c4671…`, `dirty=false`, `provider=mock`, `model=scripted-inference`, `system2.enabled=false`, `consistency_ok=true`; no unexplained field changes. |
| **D37-T4 / A4** D25 generator label | **PASS** | `git diff main...HEAD -- benchmarks/results/measurement-v2.json` is exactly one line: `"generator": "bench/measurement_v2.py"` → `"benchmarks/harness/measurement_v2.py"`, matching `benchmarks/harness/measurement_v2.py:156`; every other byte identical; `tests/unit/test_d25_measurement.py` untouched (`git diff` empty). `test_tracked_table_is_reproducible_and_labels_indistinguishable` passes (not skipped; stored traces resolved). |
| **D37-T5 / A5** CLI/unit test gaps | **PASS** | `test_d37_cli.py:83` main `--help`, `:116` every command `--help` (run/db/db init/db reset/init-world/gen-world/replay/view/conflict-test/consistency-check/bench), `:130` temp gen-world, `:171` replay argument handling (range/missing/`--into-session` rejection), `:188` view tick/limit/json/missing, `:225` db/init-world option forwarding, `:247` `--ticks 0`. `test_d37_telemetry.py:14,29,40,50` cover `TraceWriter` append/no-truncate, `_to_jsonable` nested models/tuples, close/write-after-close, context manager. `test_d37_graph_units.py:159` raises `ImmutableMigrationError` before any session on changed checksum (`migrations.py:81-83`). `:105` asserts `CHECKS` is C1–C14 and every referenced check file exists; `:130` pins `CHECK_BY_INVARIANT` (unit-only INV-07/08 excluded; stale `test_no_dynamic_cypher`/`test_fact_supersession` removed at `domain/invariants.py:62-71`). `repository.py:194` `neighbours_s2` remains intact for the cleaner/TECH_DEBT as required. |
| **D37-T6 / A6** Query parity for `repository`/`writer` | **PASS** | `repository.py:84,142,209` now call `read_query("world_state"/"graph_version"/"agent_keys")`; `writer.py:116,128,130,136-137,196` call static write templates; new files `graph/cypher/read/{world_state,graph_version,agent_keys}.cypher` and `graph/cypher/write/{L5_seal_tick,G1_replay_check,G2_read_graph_version,G3_graph_version_eq,G4_graph_version_ge,G5_bump_graph_version}.cypher` load through `queries.py`. Operator decision implemented as two static templates (`G3` `=` vs `G4` `>=`; `writer.py:136-137`), no f-string Cypher. Tests: `test_d37_graph_units.py:52` AST string scan finds no inline Cypher keyword strings, `:64,71` registry names valid, `:86` no f-string guard, `:97` eq/ge semantics; `test_queries.py` unchanged and green (14 checks, `T13`/`T14` present, `T3_assert_fact` absent). `migrations.py`, `maintenance.py`, `seed.py`, `conflict_suite.py` remain untouched documented exceptions. |
| **A7** No regression / quality gates | **PASS** | See §3: lint/format/strict mypy clean; unit/contract/e2e `671 passed` (D25 now green, no failures/skips), focused D37 unit `102 passed`; real-Neo4j integration/concurrency `112 passed`, focused D37 integration `2 passed`; `make audit` `0 fail, 1 warn, 8 info` (WARN is the documented fresh-worktree DOCX mtime artefact; `main` reports `0 fail, 0 warn, 8 info`); `make preflight` `0 fail, 1 warn` (only the pre-existing sandbox network-denial log note). |
| **A8** Scope boundary | **PASS** | Diff paths in §1 are all inside the A8 allow-list: `cli/**`, `graph/{repository,writer}.py`, new `graph/cypher/{read,write}/**`, `simulation/scripted.py`, `domain/invariants.py`, `Makefile`, `benchmarks/results/**` (re-stamp + measurement-v2 regeneration), `tests/**`, `docs/engineering/AUDIT_ANSWERS.md`. No `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `world/**`, `benchmarks/harness/**`, thesis/DOCX, `tools/**`, `automation/**`, dependency or CI file changed. No parked work implemented early. |
| **A9** Determinism | **PASS** | `tests/e2e/test_determinism.py` green in the 671-pass run; `test_batching.py:91,135,163` preserve batched=serial payload/result parity and CLI mock order-independence; real-Neo4j `test_d37_cli_parity.py:143` compares serial vs batched decisions/commands/final graph state identically; `test_d37_gen_world.py` and `test_scripted_adapter.py:164` pin generated/fixture determinism. |

---

## 3. Commands run (in `.worktrees/d37-cli-parity` @ `6fb0c7a` unless noted)

| Command | Output |
|---|---|
| `automation/workflow/gate-root.sh --status` | `Gate: D37`, `Lifecycle: feature`, `Branch: feature/d37-cli-parity`, `HEAD: 6fb0c7a`, `Contains main: yes`, `Clean: yes` (rc=0) |
| `git merge-base --is-ancestor main HEAD ; echo rc=$?` | `rc=0` |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (rc=0); WARN is `thesis DOCX is older than its sources` (fresh-worktree checkout mtime); both bench rows `INFO bench stamped d7c4671223906c478c2f4f3c8216e1ae9c1bcbc6; only docs/artefacts changed since ...` |
| `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/audit_repo.py` in the `main` checkout (read-only comparison) | `audit: 0 fail, 0 warn, 8 info` (rc=0) — confirms the worktree WARN is the checkout-mtime artefact |
| `make lint typecheck` | `All checks passed!`; `195 files already formatted`; `Success: no issues found in 49 source files` (rc=0) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `671 passed in 3.18s` (rc=0) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d37_cli.py tests/unit/test_d37_bench.py tests/unit/test_d37_graph_units.py tests/unit/test_d37_telemetry.py tests/unit/test_batching.py tests/unit/test_scripted_adapter.py tests/unit/test_d25_measurement.py tests/unit/test_queries.py -o addopts="" -q -p no:cacheprovider` | `102 passed in 0.50s` (rc=0) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY -u NEO4J_URI -u NEO4J_DATABASE PYTHONPATH=/tmp/d37-shim D37_NEO4J_URL=bolt://localhost:7688 .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider` | `112 passed in 25.54s` (rc=0) against a fresh local `neo4j:5.26-community` container on 127.0.0.1:7688 |
| `… pytest tests/integration/test_d37_cli_parity.py tests/integration/test_d37_gen_world.py …` | `2 passed in 1.37s` (rc=0) |
| `make preflight` | `preflight: 0 fail, 1 warn` (rc=0); sole WARN is the pre-existing 9 headless sandbox network-denial log entries, not a repo finding |
| `git diff --check main...HEAD` | rc=2 only for CRLF `\r` on added lines of the regenerated benchmark CSVs (pre-existing CRLF files on `main`: 31/31 CRLF/LF both before and after; no line-ending change introduced) |

The integration/concurrency run used a temporary out-of-repo `PYTHONPATH=/tmp/d37-shim`
`sitecustomize.py` routing `testcontainers.neo4j.Neo4jContainer` to a local
`neo4j:5.26-community` container on port 7688, because the sandbox blocks testcontainers'
dynamic mapped-port probe. No repository file was changed for the
shim; the temporary container and `/tmp` artefacts were removed after the run.

### Non-blocking observations

- **CRLF benchmark CSVs and `git diff --check`.** Both tracked summary CSVs already used CRLF on
  `main` (31 and 41 lines); every row changed on re-stamp, so `git diff --check` flags the added
  lines' `\r` as trailing whitespace. No line-ending change was introduced.
- **Token-field movement in the re-stamp.** The 10 `full` rows moved `context_tokens_mean/max`
  because `bench` now reads `settings.max_context_tokens` and this worktree's gitignored `.env`
  sets `MAX_CONTEXT_TOKENS=8000` (the previous hard-coded budget was 1200). The movement is
  disclosed in `AUDIT_ANSWERS.md` A3 and is the intended budget-source change; `graphrag`/`vector`
  and all ablation token fields are unchanged, and no behavioural columns moved.
- **D25 regeneration.** The unmodified generator run against the current post-D23 world moves
  outcome fields; the implementer ran it against the `_legacy_world()` world that
  `test_d25_measurement.py` itself uses, yielding the required one-line `generator` diff with every
  number identical. The acceptance test and its expectations were not edited.
- **Generated-world product path.** The committed integration test drives the generated fixture
  through `gen-world` CLI → load → seed → adapter/TickEngine; `run.py:221`'s payload forwarding was
  additionally exercised by an independent CLI run (`gen-world` → `init-world` → `run --mock
  --ticks 1` on a generated fixture), which exited 0 and wrote a trace.

---

## 4. Verdict

**PASS.** D37 implements all six tasks within the recorded Q1–Q6 decisions and A1–A9 evidence
contract: `--batch-size` is wired through `BatchCoordinator` only for `N > 1` with serial parity
proven through the CLI and real Neo4j; `--scenario demo|scale|<path>` and zero-tick runs work;
`gen-world` emits aliased JSON at the recorded default/Makefile path and the scripted adapter and
`run` path honour generated fixtures; `bench` computes real consistency, derives agents/scenario
from fixtures, honours all scenarios, reads the settings budget, labels the real backend, discloses
S2 out of scope, and uses a harness-aware dirty stamp with re-stamped summaries; the D25 tracked
artefact differs only in `generator` and the test is green; CLI/telemetry/migration/invariant tests
close the named gaps; and `repository.py`/`writer.py` contain no inline Cypher, with the `=`/`>=`
guard as static `G3`/`G4` templates. Lint/format/strict mypy are clean; unit/contract/e2e is
`671 passed`; integration/concurrency is `112 passed`; `make audit` is `0 fail, 1 warn, 8 info`
(DOCX checkout-mtime WARN only; `0 warn` on `main`); `make preflight` is `0 fail, 1 warn` (sandbox
log note only); scope stayed within A8. Ready for the architect to request human merge approval;
this verdict is not a merge command.

## Blockers

None.

## Required remediation for this gate

None.

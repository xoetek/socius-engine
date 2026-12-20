# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 open.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** is the open cleanup gate (architect decisions Q1–Q6 under the owner's standing delegation); **one quick provider run** (`BACKLOG.md` § D17) follows cleanup-D37. Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

**Owner standing delegation (2026-12-19):** the owner granted the architect standing permission to close the remaining slide-truth roadmap gates (D35 → D38 → D39 → D37, plus each gate's cleanup) autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option. **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL that needs a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded roadmap, a new owner decision not covered by the recorded recommended options, or a missing-evidence situation.

**Post-roadmap provider check (owner decision 2026-12-19, reaffirmed):** when **D37 and cleanup-D37** close, the next action is **one quick provider run** — a fresh recorded pair on a clean tree (`deepseek-flash`, 80 ticks, seed 42, resolved model id captured, `dirty=false`), an observability check of the gates just shipped, **not** a gate claim (single seed, single provider). Record the pair in `BACKLOG.md` § D17 and in the D37 merge record; do **not** close the roadmap without it.

---

## Slide-truth roadmap (owner decision, 2026-12-19 — top priority)

The owner asked that the claims made on the project slides ("czym ma być / po co / jak działa") become
**true in the tree**, not just designed. The 2026-12-19 source survey ([`SRC_SURVEY.md`](SRC_SURVEY.md))
identified the gaps and they are split into six ordered gates. **One gate is active at a time**; each
feature gate is followed by its cleanup gate; nothing after the active gate is authorized until the
architect promotes it into this file. Briefs for the queued gates live in
[`BACKLOG.md`](BACKLOG.md) § "Slide-truth roadmap".

| Order | Gate | Slide claim it makes true | Brief |
|---|---|---|---|
| 1 | **D34** (merged `749f5ee`; cleanup-D34 merged `9d1067c`) | Slajd 3.5 — System 2 asynchronously tidies memory | S2's commit is real and honestly counted (was a silent no-op: turn-id collision with S1) |
| 2 | **D36** (merged `6832a01`; cleanup-D36 merged `a02cc5c`) | Slajd 2.3 — agent knows only what it saw/heard; Slajd 3.1 — only stimulated agents wake (reworded per D42/B-a: stimulated agents wake first; a silence ceiling guarantees liveness) | knowledge-isolation correctness (fail-closed renderer, belief provenance, `LOCATION` scope, S2 ACL parity) + activation/stimulus correctness |
| 3 | **D35** (merged `cf39936`; cleanup-D35 merged `df286de`) | Slajd 1.3 — subjective memory: facts vs beliefs, mistakes, lies, gossip | belief write surface (`memory_proposals` → `KNOWS_ABOUT`), `evidence_event_id` as graph key, witness-scoped `SPEAK_TO`, explicit `assert_fact` refusal |
| 4 | **D38** (merged `ff357ee`; cleanup-D38 merged `7c1308e`) | Slajd 3.5 — System 2 updates long-term relations; Slajd 1.2 — relations matter | S2 kind dispatch (`RELATIONSHIP_DELTA` → `change_relation`), `T8` hardening, explicit refusals for `TASK_CREATION`/`GLOBAL_EVENT`, relations rendered in the S1 prompt |
| 5 | **D39** (merged `692998b`; cleanup-D39 merged `27da65e`) | Slajd 1.2 — personalities, needs, relations drive decisions | `traits` in the agent context + deterministic per-tick mood/energy dynamics through a static template with a real `mood_delta` |
| 6 | **D37** (merged `9ba5de9`; cleanup-D37 open) | Slajd 2.4 — computational scalability | product-CLI batching parity (`--batch-size`, `--scenario`), loadable `gen-world` (alias dump + adapter honours the fixture), honest `bench` (consistency computed, agents from fixture, harness in the dirty stamp), D25 label fix, CLI/unit test gaps, query parity for `repository`/`writer` |


**Owner decision (2026-12-19):** **D41** (decision-contract robustness — fix the measured degradation classes from the
2026-12-19 probe, with a fresh recorded provider pair) ran **before** the six roadmap gates below; D41 (`e3b646e`) and
cleanup-D41 (`06bdf2e`) are closed and archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). The roadmap
continues in the recorded order (D36 → D35 → D38 → D39 → D37); D41 follow-ups and one slide-wording decision are parked in
[`BACKLOG.md`](BACKLOG.md) (§ D41-a, § D42).
**Known wording exception (not code):** the slide's "Event Sourcing" is not what the tree does — it
records an event log plus deterministic replay from the recorded trace, and state is a mutable
versioned graph, not a fold of events. Recommended: reword the slide to "dziennik zdarzeń +
deterministyczny replay". Optional **D40** in `BACKLOG.md` if proper event sourcing is ever wanted.

---

Gate: D37
Worktree: .worktrees/chore-d37
Branch: chore/d37
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d37 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
Merge commit: 9ba5de9
Closed: 2026-12-20 — D37 accepted and merged (Round 81 PASS); cleanup-D37 now open
ImplementerWrite: —
Baseline: main `9ba5de9` (D37 merged; D39 `692998b` + cleanup-D39 `27da65e` merged; survey 2026-12-20 @ `a1a55e2`)





---

# D37 (active) — Product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test gaps, query parity

**Decisions (architect, 2026-12-20, under the owner's standing delegation — recorded explicitly):**
D37 is slide-truth roadmap position 6 and the **last roadmap gate** (Slajd 2.4 — computational
scalability). **Q1 CLI parity** — `socius run` gains `--batch-size N` (default `settings.batch_size`,
`1` = serial) and wires `BatchCoordinator(inference, batch_size=N)` into `TickEngine` when `N > 1`;
`--scenario` resolves `demo` → `world/demo_v1.json`, `scale` → a deterministic generated fixture
(`generate_fixture(agents=200, seed=<--seed>, cognitive_ratio=0.05)`), or any existing fixture path;
`--ticks 0` must not raise. **Q2 loadable `gen-world`** — `gen_world.py` dumps with `by_alias=True`
(edges as `"from"`), the Makefile/`gen-world` out path is a `.json` under `scenarios/generated/`, and
`ScriptedAdapter.initialize_world(payload, seed)` honours the fixture's agents/locations (falling back
to the demo constants for an empty payload), with `run.py` passing the loaded fixture. **Q3 bench
honesty** — `consistency_ok` is computed by `ConsistencyChecker` (real boolean), agents/scenario come
from the fixture, every `--scenarios` entry is honoured (not just `[0]`), the context budget comes
from `settings.max_context_tokens`, S2 is **documented out of scope** in the summary
(`system2.enabled=false` with a note), the model field records the actual backend (`scripted-inference`
for mock), and `_dirty()` excludes only result paths (`benchmarks/results`, `traces`) so
`benchmarks/harness/**` edits mark a row dirty; tracked summaries are re-stamped. **Q4 D25 label** —
`benchmarks/harness/measurement_v2.py` keeps the full generator path and the tracked
`benchmarks/results/measurement-v2.json` is regenerated so the label matches; every other number must
be identical (else stop and report), so `tests/unit/test_d25_measurement.py` goes green without
weakening the comparison. **Q5 test gaps** — `typer.testing.CliRunner` smoke tests (main + every
command's `--help`/option parsing, `gen-world` into a temp path, `replay`/`view`/`db` argument
handling), unit tests for `ImmutableMigrationError`, `TraceWriter` (append/close/`_to_jsonable`), and a
consumer test for `invariants.CHECKS`/`CHECK_BY_INVARIANT` (every check file exists; fix the two stale
test-name strings). **Q6 query parity** — inline Cypher leaves `graph/repository.py` (`:84,143,211`)
and `graph/writer.py` (`:117,131,134,141-143,205-206`) into `graph/cypher/{read,write}/*.cypher`
(the `=`/`>=` guard becomes two static templates or a bound boolean — implementer states which);
`migrations.py`, `maintenance.py`, `seed.py`, `conflict_suite.py` stay as **documented exceptions**
(recorded as a `TECH_DEBT` candidate by the cleaner, not fixed here).

## Where this gate starts (read from the tree, 2026-12-20, `main` @ `a1a55e2`, survey in [`SRC_SURVEY.md`](SRC_SURVEY.md))

- `Makefile:29` `run-scale` passes `--scenario scale --batch-size 16`; `cli/commands/run.py:39-53` has
  no `--batch-size`; `cli/commands/common.py:30-41` `scenario_path` resolves only `demo`.
- `BatchCoordinator` is never constructed in `run.py`; `TickEngine` batching (`tick_engine.py:177-213`)
  and `settings.batch_size` (`config/settings.py:50`) exist unused by the product path.
- `cli/commands/gen_world.py:31-33` `model_dump(mode="json")` without `by_alias=True` → `from_key`
  instead of `from` (`EdgeSeed` alias `ontology.py:132-135`); out path `scenarios/generated/
  village-42.yaml` holding JSON (`gen_world.py:22`, `Makefile:25`); `simulation/scripted.py:90-101`
  ignores the `world` mapping and always loads `DEMO_AGENTS`/`DEMO_LOCATIONS`; `run.py:122` calls
  `env.initialize_world({}, seed=seed)`.
- `cli/commands/bench.py:285` `"consistency_ok": True` hard-coded; `:243` agents hard-coded; `:155`
  demo path hard-coded; `:268` only `scenarios[0]`; `:287` `"model": "external-model"`; `:200-201`
  budget 1200; `_dirty()` (`:45-51`) excludes all of `benchmarks`; no `MemorySynthesizer` in
  `bench.py`.
- `tests/unit/test_d25_measurement.py:817` fails on `main`: tracked `measurement-v2.json:4`
  `"generator": "bench/measurement_v2.py"` vs `benchmarks/harness/measurement_v2.py:156`.
- No `CliRunner`/`typer.testing` tests; `ImmutableMigrationError` (`migrations.py:28-29,81-83`)
  untested; `domain/invariants.py:119-122` `CHECKS`/`CHECK_BY_INVARIANT` unused + stale strings at
  `:65,71`; `telemetry/tracing.py` untested.
- Inline Cypher: `graph/repository.py:84,143,211`, `graph/writer.py:117,131,134,141-143,205-206`
  (`:141-143` f-string operator), `migrations.py:62,93`, `maintenance.py:20,27`, `seed.py` (~12),
  `conflict_suite.py:92,109,138,191`.
- Constraining tests: `tests/unit/test_queries.py:21-28`, `tests/unit/test_d35_graph.py:26-34,55-69`,
  `tests/unit/test_d25_measurement.py:754-757,791,806-810`, `tests/unit/test_batching.py:134-155`,
  `tools/audit_repo.py:352-364` (stamping pin — `src/**` change forces a re-stamp decision).

## D37-T1. CLI parity: `--batch-size`, scenario resolution, batching wired (`Q1`)

- `cli/commands/run.py`: add `--batch-size` (default `settings.batch_size`), construct
  `BatchCoordinator(inference, batch_size=N)` and pass it into `TickEngine` when `N > 1`; serial path
  unchanged for `N <= 1`; guard `reports[-1]` for `--ticks 0`.
- `cli/commands/common.py` `scenario_path`: `demo` → `world/demo_v1.json`; `scale` → deterministic
  generated fixture (`generate_fixture(agents=200, seed=<--seed>, cognitive_ratio=0.05)`); any existing
  path → loaded as a fixture. Tests: `socius run --help` shows `--batch-size`; `--scenario scale`
  resolves a valid fixture (unit, no provider); `--batch-size 16` on a small mock run produces the
  same committed graph/decisions as the serial run (`tests/unit/test_batching.py` parity idea through
  the CLI path), and `--ticks 0` exits cleanly.

## D37-T2. Loadable `gen-world` (`Q2`)

- `cli/commands/gen_world.py`: `by_alias=True`, JSON extension, default/Makefile out path
  `scenarios/generated/village-42.json`; the generated file round-trips through
  `WorldFixture.model_validate_json` and through `common.load_world_fixture(path)`.
- `simulation/scripted.py`: `initialize_world(payload, seed)` honours the fixture's agents/locations
  when given (demo constants as fallback); `run.py` passes the loaded fixture.
- Tests: generate → load → seed → run a mock tick end-to-end on a generated world; the generated file
  contains `"from"` (not `from_key`); `load_world_fixture("demo")` unchanged.

## D37-T3. Honest `bench` (`Q3`)

- `cli/commands/bench.py`: `consistency_ok` from `ConsistencyChecker` (real result, not `True`);
  agents and world from the loaded fixture; every `--scenarios` name honoured; budget from
  `settings.max_context_tokens`; model label from the actual backend; `system2: {"enabled": false,
  "note": ...}` in the summary; `_dirty()` excludes `benchmarks/results` and `traces` only (harness
  edits count).
- Re-stamp the tracked summaries (`benchmarks/results/summary.{csv,json}`,
  `benchmarks/results/ablations/summary.{csv,json}`) at the implementation commit (`dirty=False`);
  show the field diff — expected: `consistency_ok` computed, `commit`, `wall_s`, and any token fields
  that moved; no unexplained changes.
- Tests: unit tests for `_dirty()` (harness file counts, results file does not), agent derivation from
  the fixture, and the honesty fields in the emitted summary.

## D37-T4. D25 generator label (`Q4`)

- Regenerate `benchmarks/results/measurement-v2.json` with the current generator so `generator` is
  `benchmarks/harness/measurement_v2.py`; every other field must be byte-identical (diff shown in
  `AUDIT_ANSWERS.md`; if a number moves, stop and report BLOCKED instead of editing the test).
- `tests/unit/test_d25_measurement.py` passes (whole unit suite green except nothing — this is the
  last known red unit test).

## D37-T5. Test-gap closure (`Q5`)

- New `tests/unit/test_d37_cli.py`: `typer.testing.CliRunner` smoke tests for `main --help`, each
  command's `--help`/option parsing (`run`, `db`, `init-world`, `gen-world`, `replay`, `view`,
  `conflict-test`, `consistency-check`, `bench`), `gen-world` to a temp file, `--ticks 0` clean exit.
- Unit tests for `ImmutableMigrationError` (`graph/migrations.py:81-83`), `TraceWriter`
  (`telemetry/tracing.py`: append, `_to_jsonable`, `close`), and a consumer test for
  `invariants.CHECKS`/`CHECK_BY_INVARIANT` (every named check file exists in
  `graph/cypher/checks/`; fix the stale `test_no_dynamic_cypher`/`test_fact_supersession` strings).
- `graph/repository.py:196-207` `neighbours_s2` is left for `TECH_DEBT.md` (cleaner), not deleted here.

## D37-T6. Query parity for `repository` and `writer` (`Q6`)

- Move the inline Cypher in `graph/repository.py` (`:84,143,211`) into `graph/cypher/read/*.cypher` and
  in `graph/writer.py` (`:117,131,134,141-143,205-206`) into `graph/cypher/write/*.cypher` (or `_guards`
  namespace), loaded through `queries.py`; the `=`/`>=` graph-version operator becomes two static
  templates or a bound boolean — state which in `AUDIT_ANSWERS.md`.
- Add a test asserting `graph/repository.py` and `graph/writer.py` contain no inline Cypher keywords;
  keep `tests/unit/test_queries.py` registry assertions green (14 checks, `T3_assert_fact` absent,
  `T13`/`T14` present).
- `migrations.py`, `maintenance.py`, `seed.py`, `conflict_suite.py` stay as documented exceptions
  (recorded in the contract and handed to the cleaner for `TECH_DEBT.md`).

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` must answer **A1–A9**: **A1** T1 CLI parity + batching,
**A2** T2 loadable `gen-world` end-to-end, **A3** T3 bench honesty + re-stamp diff, **A4** T4 D25 label
regeneration (byte-identical except `generator`), **A5** T5 CLI/unit test gaps, **A6** T6 query parity
(no inline Cypher in repository/writer; registry guards), **A7** no regression (lint/format/mypy,
unit/contract/e2e — D25 now green, integration/concurrency, `make audit` 0 fail, `make preflight`),
**A8** scope boundary (allowed: `cli/**`, `graph/{repository,writer,queries,migrations}.py`,
`graph/cypher/{read,write}/**`, `simulation/{scripted,worldgen}.py`, `domain/invariants.py`,
`telemetry/tracing.py`, `Makefile`, `benchmarks/harness/measurement_v2.py`, `benchmarks/results/**`
re-stamp, `tests/**`, `docs/engineering/AUDIT_ANSWERS.md`; nothing else), **A9** determinism
(`tests/e2e/test_determinism.py` + harness batching parity unchanged).

**No provider arm**; one quick provider run follows cleanup-D37 (owner decision, `BACKLOG.md` § D17).

## Out of scope

- **D36-a**/`D36-b`/`D41-a`/`D35-a`; `neighbours_s2` deletion; `migrations`/`maintenance`/`seed`/
  `conflict_suite` inline-Cypher migration; `tests/unit/test_d25_measurement.py` expectation edits
  (the artefact is regenerated instead); `worldgen` `traits: []` (not a D37 deliverable — leave);
  `bench` S2 wiring (documented out of scope in the summary); activation/character/relations changes
  beyond not breaking them.
- No provider run; no new benchmark claim; no new agent action type.

## Definition of done

A1–A9 hold; `make run-scale` parses and batches; a generated world is generated, loaded, seeded and
played; `bench` emits honest `consistency_ok`, fixture-derived agents, real budget and a harness-aware
dirty stamp with re-stamped summaries; the D25 generator label matches and the unit suite is green;
CLI smoke tests and the named unit gaps exist; inline Cypher is gone from `repository.py` and
`writer.py`; `make audit` 0 fail; **the quick provider run (`BACKLOG.md` § D17) is executed after the
cleanup and its pair recorded**; the auditor's PASS is the only thing that closes D37.

---

## D37 acceptance and merge record (architect, Round 81)

**Auditor verdict.** `AUDIT_REPORT.md` Round 81 (`Gate: D37`), audited commit
`6fb0c7a633a95b2ae96e5e02fcd272af3bbe07e8`, branch tip `2701c66e84dffea64738f65ce380319c11512da0`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`.
`Benchmark: re-stamped at d7c4671223906c478c2f4f3c8216e1ae9c1bcbc6 (dirty=false; only docs/artefacts
changed since)`. Branch based on `5a001cf`; clean; `contains main=yes`.

**What shipped.** Product-CLI parity, batching, loadable `gen-world`, honest `bench`, the D25 label
fix, test-gap closure, query parity (decisions Q1–Q6):
- **T1 CLI parity + batching** — `cli/commands/run.py:134-138` `--batch-size` (default
  `settings.batch_size`), `:151-153` rejects `< 1`, `:173-177` builds
  `BatchCoordinator(inference, batch_size=…)` only when `> 1` and passes it to `TickEngine`;
  `cli/commands/common.py` `scenario_path` resolves `demo`, `scale` (deterministic
  `generate_fixture(agents=200, seed=<--seed>, cognitive_ratio=0.05)`) and existing fixture paths;
  `--ticks 0` clean.
- **T2 loadable `gen-world`** — `cli/commands/gen_world.py:22,32` defaults to
  `scenarios/generated/village-42.json` and dumps `by_alias=True` (edges as `"from"`);
  `Makefile:25` writes the same path; `simulation/scripted.py:63-138,166-178`
  `initialize_world(payload, seed)` honours the fixture's agents/locations (demo fallback) and
  `run.py` passes the loaded fixture. Integration: generated world → loaded → seeded → played.
- **T3 honest `bench`** — `bench.py:50-63` `_dirty()` excludes only `benchmarks/results` and `traces`
  (harness edits count); `:70-88` `_build_plan` loops every scenario; `:91-113` fixture-derived agents,
  mock label `scripted-inference`, `system2={"enabled": false, "note": …}`, budget from
  `settings.max_context_tokens`; `consistency_ok` computed by `ConsistencyChecker`; tracked summaries
  re-stamped at `d7c4671` (`dirty=false`).
- **T4 D25 generator label** — `benchmarks/results/measurement-v2.json` diff is exactly one line
  (`"bench/measurement_v2.py"` → `"benchmarks/harness/measurement_v2.py"`), every other byte
  identical. **The last red unit test is now green.**
- **T5 test gaps** — `tests/unit/test_d37_cli.py` (`CliRunner`: main + every command `--help`, temp
  `gen-world`, replay argument handling), `tests/unit/test_d37_graph_units.py` +
  `tests/unit/test_d37_telemetry.py` (`ImmutableMigrationError`, `TraceWriter`, `invariants.CHECKS`
  consumer, stale invariant strings fixed).
- **T6 query parity** — `graph/repository.py:84,142,209` use `read_query("world_state"/"graph_version"/
  "agent_keys")`; `graph/writer.py:116,128,130,136-137,196` use static templates; new
  `graph/cypher/read/{world_state,graph_version,agent_keys}.cypher` and
  `graph/cypher/write/{G1_replay_check,G2_read_graph_version,G3_graph_version_eq,
  G4_graph_version_ge,G5_bump_graph_version,L5_seal_tick}.cypher`; the `=`/`>=` guard is two static
  templates (`G3`/`G4`).

Source files: `cli/commands/{bench,common,gen_world,run}.py`, `domain/invariants.py`,
`graph/{repository,writer}.py`, new `graph/cypher/{read,write}/*`, `simulation/scripted.py`,
`Makefile`, `benchmarks/results/**` (re-stamp + `measurement-v2.json` label regeneration). Tests:
`tests/unit/test_d37_{cli,bench,graph_units,telemetry}.py`, `tests/integration/test_d37_{cli_parity,
gen_world}.py`, `tests/unit/test_batching.py`, `tests/unit/test_scripted_adapter.py`. Gate numbers:
unit/contract/e2e **`671 passed`** (no failures — D25 green), focused D37 unit `102 passed`,
integration/concurrency `112 passed` against real Neo4j 5.26 (focused D37 integration `2 passed`),
ruff/format/`mypy --strict` clean, `make audit` `0 fail` (fresh-worktree DOCX WARN only). **No provider
arm.**

**Human approval.** `approvals.mjs merge-approve` record `M-mxv4otx7-5fee` (`--gate D37`), approved by
**human** under the **standing owner delegation of 2026-12-19**, bound to
`feature/d37-cli-parity@2701c66e84dffea64738f65ce380319c11512da0`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `9ba5de96da47a7280519490d1f0c99a1fd058d41`
(`--no-ff` of `feature/d37-cli-parity` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d37-cli-parity^{tree}
35204d8025b5a6392ea2e42a10eda0cda35d4a82  (merge tree == branch tree)
35204d8025b5a6392ea2e42a10eda0cda35d4a82
$ git diff --name-only 6fb0c7a 2701c66
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `5a001cf..9ba5de9`. **Post-merge CI: pending
verification** (owner to supply).

**Post-merge.** `.worktrees/d37-cli-parity` removed; branch `feature/d37-cli-parity` merged and
deleted; `.worktrees/chore-d37` (branch `chore/d37`) created; **cleanup-D37 opened**. D37 closed.
**Next and final roadmap action: cleanup-D37, then the quick provider run** (`BACKLOG.md` § D17,
owner decision 2026-12-19).

---

## Gate history index

Full text (D39/cleanup-D39, D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
D28/cleanup-D28, D27/cleanup-D27, D23, D25, D21, D20, D16, the X2/X1 gates, M9–M4) is in
[`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). This table is the index; it is not a contract.

| Gate | Verdict round | Outcome | Where |
|---|---|---|---|
| M4 inference client (API-only) | Round 10 | accepted | archive |
| M5 turn pipeline, S2 endpoint | Round 13 | accepted | archive |
| M6 activation, batching, scale, CI | Round 16 | accepted | archive |
| M7 replay, view, 50-tick evidence | Round 18 | accepted | archive |
| M8 consistency checker, baselines, matrix | Round 23 | accepted | archive |
| M9 submission readiness | Round 25 | accepted | archive |
| X1 external provider pilot | Round 26 | delivered post-submission; archived | archive |
| X2 narrator + repair A/B | Rounds 30–41 | accepted; merged `5b49a3e` | archive |
| cleanup-X2 | cleanup audits 1–2 | accepted; merged `79374c5` | archive |
| D16 decision-envelope normalisation | Round 44 | accepted; merged `99ef2b2` — no measured improvement | archive |
| D20 technical soundness | Round 46 | accepted; merged `a4c1d2a` — classes classified, degeneracy not improved | archive |
| D21 prompt-contract clarity | Round 48 | accepted; merged `5e1d837` — mechanism confirmed, ambiguity moved | archive |
| D25 measurement honesty | Round 49 | accepted; merged `1bfdbb6` — **no run ever changed the world**; A13 review gap | archive |
| D23 settleable debt | Round 51 | accepted as **negative result; not merged** (A15 `merge nothing`) | archive |
| D27 benchmark/test runtime | Round 52 | accepted; merged `8610093` — one-row bench 5.2 s, re-stamp 8.8 min, 0 diffs | archive |
| cleanup-D27 | cleanup Round 53 | accepted; merged `ce06d95` — docs-only, benchmark-neutral | archive |
| D28 CI green + notification hygiene | Round 54 | accepted; merged `96f0d29` — CI 9/10 (Windows `expand` test) | archive |
| cleanup-D28 | cleanup Round 55 | accepted; merged `753f61a` — docs-only, benchmark-neutral | archive |
| D29 CI Windows green + gate-watch hardening | Round 56 | accepted; merged `da80ce7` — A7 verified run `50518359301` 10/10 | archive |
| cleanup-D29 | cleanup Round 57 | accepted; merged `71d6ef2` — docs-only, benchmark-neutral | archive |
| D31 Docker socket without the TCP relay | Round 58 | accepted; merged `05e2ed8` — A8 RED run `50521434284` 9/10 (Windows `test-workflow.sh`) | archive |
| cleanup-D31 | cleanup Round 59 | accepted; merged `a2e1f02` — docs-only, benchmark-neutral | archive |
| D32 D31 A8 remediation | Rounds 60–61 | accepted; merged `fd5535e` — socket assertions + TD-025; A6 RED again (run `50524046958` 9/10, Windows step 8) | archive |
| cleanup-D32 | cleanup Round 62 | accepted; merged `fae4efb` — docs-only (TD-024/TD-025 done), benchmark-neutral | archive |
| D33 workflow ergonomics + Windows `test-workflow.sh` fix | Rounds 63/64/65 | accepted; merged `f5dbe87` — conductor sync, scope delta, cleanup naming, offline caches, README owner, riders; **A9 10/10 green** run `50527371115` (closes D32 A6) | archive |
| cleanup-D33 | cleanup Round 66 | accepted; merged `3461482` — docs-only (TD-028 done), benchmark-neutral | archive |
| D30 D23 agency capability (payment channel + settlement + handle parity) | Round 67 | accepted; merged `65791a0` — coin + `T10`/`T11`/`T12`, `i:`/`t:` handle parity, one prompt clause, mock re-stamp; **no claim the model pays**; pre-existing D25 generator-string test failure excluded | archive |
| cleanup-D30 | Round 68 | accepted; merged `182d207` — docs-only (TD-030 candidate), benchmark-neutral | archive |
| D34 System 2 reflection identity and honest commit | Round 69 | accepted; merged `749f5ee` — S2 identity (`:s2:`) + lease split, replay not counted as committed, digest S2-independent, mock re-stamp 0 behavioural diff | archive |
| cleanup-D34 | Round 70 | accepted; merged `9d1067c` — docs-only (TD-031 candidate), benchmark-neutral | archive |
| D41 decision-contract robustness | Round 71 | accepted; merged `e3b646e` — alias rename, unambiguous type inference, wrapper unwrap, `tone` coercion, `E_VERB_UNSUPPORTED` guard, provider pair `B_d41_base`/`B_d41`; **no rate-reduction claim** (sample emitted none of the three classes) | archive |
| cleanup-D41 | Round 72 | accepted; merged `06bdf2e` — docs-only (TD-032/TD-033 candidates), benchmark-neutral | archive |
| D36 knowledge isolation and tick correctness | Round 73 | accepted; merged `6832a01` — fail-closed renderer, belief provenance, `LOCATION` scope, S2 ACL parity, fail-closed signal read, real activation state + stimulus to prompt | archive |
| cleanup-D36 | Round 74 | accepted; merged `a02cc5c` — docs-only (TD-034/TD-035/TD-036 candidates), benchmark-neutral | archive |
| D35 subjective memory (belief writes + witness-scoped speech) | Round 75 | accepted; merged `cf39936` — `memory_proposals` → `KNOWS_ABOUT` write, graph-key evidence ids, `PARTICIPATED_IN` witnesses + tightened Event gate, `assert_fact` typed refusal | archive |
| cleanup-D35 | Round 76 | accepted; merged `df286de` — docs-only (TD-037 candidate, TD-030/TD-033 refreshed), benchmark-neutral | archive |
| D38 relationship dynamics + S2 long-term memory | Round 77 | accepted; merged `ff357ee` — per-kind S2 dispatch (no collapse), `RELATIONSHIP_DELTA` → `change_relation` with target/delta guards, explicit refusals, `T8` hardening, outgoing `trust=`/`aff=` in the prompt, S1 never writes `KNOWS` | archive |
| cleanup-D38 | Round 78 | accepted; merged `7c1308e` — docs-only (TD-038/TD-039/TD-040 candidates; TD-031/TD-034/TD-036 refreshed), benchmark-neutral | archive |
| D39 character (traits in context + deterministic mood/energy dynamics) | Round 79 | accepted; merged `692998b` — `traits=` in the AGENT line, pure `character_tick` model, `T14_character_tick.cypher` under version guard, per-tick gatekeeper update for all agents, `mood_delta` live in activation | archive |
| cleanup-D39 | Round 80 | accepted; merged `27da65e` — docs-only (TD-041/TD-042 candidates; TD-005/TD-035 refreshed), benchmark-neutral | archive |
| D37 product-CLI parity, batching, gen-world, bench honesty, D25 label, query parity | Round 81 | accepted; merged `9ba5de9` — `--batch-size` wired, `scale` scenario, loadable `gen-world`, computed `consistency_ok`, D25 generator label fixed (unit suite fully green), CLI smoke tests, no inline Cypher in repository/writer | this file |
| cleanup-D37 | — | open (cleanup gate) | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

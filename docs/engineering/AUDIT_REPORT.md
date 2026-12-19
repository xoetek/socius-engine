# AUDIT_REPORT

Gate: D35
Commit: 7d7497c48ea5668c11c799ef3f0b104b58366d0b
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: mock re-stamp at d7b4ff26ca29de98ad7a5fc33786ad685e0dc092 (no provider arm)

> Round 75 — independent feature audit of gate **D35** (subjective memory: belief/perception write
> surface and witness-scoped speech) on `feature/d35-subjective-memory`. Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D35`, `Worktree: .worktrees/d35-subjective-memory`,
> `Branch: feature/d35-subjective-memory`), resolved with
> `automation/workflow/gate-root.sh --status`; all evidence was read from the recorded worktree,
> never from `main`'s older `AUDIT_REPORT.md`. Read-only audit: only this file was written and
> committed; no `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`,
> `Makefile`, DOCX, thesis, `TASKS.md`, `BACKLOG.md` or `AUDIT_ANSWERS.md` was edited; nothing was
> merged, pushed or repaired.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d35-subjective-memory` (matches `TASKS.md`; resolved by `gate-root.sh --status`) |
| Branch | `feature/d35-subjective-memory` (matches `TASKS.md`) |
| Audited commit (branch HEAD before this report) | `7d7497c48ea5668c11c799ef3f0b104b58366d0b` |
| Implementation commit | `d7b4ff26ca29de98ad7a5fc33786ad685e0dc092` (`D35: belief writes and witness-scoped speech (T1-T4)`) |
| Evidence commit (audited tip) | `7d7497c48ea5668c11c799ef3f0b104b58366d0b` (mock benchmark re-stamp + `AUDIT_ANSWERS.md`) |
| Contract base (`main` at audit start) | `f7d1d2e` (`git merge-base --is-ancestor main HEAD` → rc=0) |
| Contract header | `Gate: D35`, `Lifecycle: feature`, `ImplementerWrite: benchmarks/results` |
| Worktree state | clean (`git status --porcelain` empty) before and after |
| Waiver | none |

```text
$ automation/workflow/gate-root.sh --status
Gate: D35
Lifecycle: feature
Branch: feature/d35-subjective-memory
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d35-subjective-memory
HEAD: 7d7497c
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d35-subjective-memory

$ git log --oneline main..HEAD
7d7497c D35-R1: re-stamp mock benchmarks at d7b4ff2 and record READY evidence
d7b4ff2 D35: belief writes and witness-scoped speech (T1-T4)

$ git merge-base --is-ancestor main HEAD ; echo rc=$?
rc=0
```

---

## 2. Independent task verification

| Task | Verdict | Evidence (read/executed in `.worktrees/d35-subjective-memory` @ `7d7497c`) |
|---|---|---|
| **D35-T1 / A1 — belief write** | **PASS** | `orchestrator/gatekeeper.py:86-112` maps `BELIEF`/`OBSERVATION` + `predicate=="KNOWS_ABOUT"` proposals to `ValidatedAction(kind="knows_about")` in proposal order (`stance=believe|observation`, `source=llm`, `confidence`); `domain/writes.py:26` adds the kind; `graph/writer.py:31-43,46-79,273-290` registers template/guards and advances `expected_version` for multiple same-node guarded actions in one turn; `graph/cypher/write/T13_knows_about.cypher:1-15` MERGEs only `(Agent)-[r:KNOWS_ABOUT]->(target)` (no Fact/Event), sets `learned_tick=$tick`, `source`, `confidence`, `stance`, `valid_from_tick` on create, `version=1`. Tests: `tests/unit/test_d35_graph.py:26,37`, `tests/unit/test_d35_memory.py:198,221`, `tests/integration/test_d35_memory.py:176` (`learned_tick=3`, props, Fact/Event counts unchanged, C11/C13 clean after `seal_tick`), `:226` (re-proposal keeps one edge, `learned_tick=2`, `valid_from_tick=1`). |
| **D35-T1 / A2 — refusals + B1 graph-key evidence** | **PASS** | `domain/actions.py:109` types `evidence_event_id: NonEmpty | None` (no UUID in schema); `orchestrator/validators.py:44-102` `memory_proposal_rejection` returns typed codes for `TRUTH_FACT` (`E_TRUTH_FACT_FORBIDDEN`), unsupported kind (`E_UNSUPPORTED_KIND`), non-`KNOWS_ABOUT` predicate (`E_PREDICATE_NOT_ALLOWED`), unknown target, absent/unknown/non-Event|Fact evidence (`E_REF_UNKNOWN_NODE`). Shared by `SemanticValidator` (`validators.py:326-348`, repairable attempt-loop failure) and `to_validated_actions` (`gatekeeper.py:95-99`, typed `TurnRejected`, never dropped). `validators.py:228-249` maps S1 `TRUTH_FACT` schema refusal to `E_TRUTH_FACT_FORBIDDEN`; `turn.py:744-747` json_object hint says graph key `f_.../e_...`, not UUID. Tests: `tests/unit/test_d35_memory.py:129` (schema has no `uuid`; `f_seed_debt` accepted; exact D41 `not-a-uuid` refused `E_REF_UNKNOWN_NODE` at `/memory_proposals/0/evidence_event_id`), `:146,154,162,177,241,260,337`; `tests/integration/test_d35_memory.py:269` (predicate FEELS, unknown target, TRUTH_FACT, `not-a-uuid`: graph_version and edge/claim counts unchanged, typed code in report/fallback), `:321` (one refused agent still commits the tick; other agent not degraded). |
| **D35-T2 / A3 — witness-scoped speech + tightened Event gate** | **PASS** | Decision D1 recorded: `PARTICIPATED_IN {role:'witness'}`. `graph/cypher/write/T2_speak.cypher:1-38` records actor, listener(s), tick-valid co-located witnesses (excluding speaker and named targets) and `OCCURRED_AT` to the speaker's open `LOCATED_IN` location at `$tick`. `graph/cypher/read/ego_vis_d1.cypher:25-26`, `ego_vis_d2.cypher:21-22,42-43`, `ego_vis_d3.cypher:21-22,42-43,63-64` admit an Event only when `tick <= $tick` and `EXISTS { MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->(n) }`; the old `$allowed_visibility`/`LOCATION` bypass is gone at every hop. `recent_events.cypher` remains participant-scoped. Tests: `tests/unit/test_queries.py:81` (all hops require participation/perception, no visibility/LOCATION bypass), `tests/unit/test_d35_graph.py:46`; `tests/integration/test_d35_witness.py:173` (kael→barris in karczma: kael actor, barris listener, marta witness, dorian absent, `OCCURRED_AT=karczma`; barris+marta retrieve/render in `ZDARZENIA`; dorian cannot), `:213` (dorian enters later with a real depth-2 path to the PUBLIC Event; Event still absent, no witness edge), `:243` (leave/return does not add/remove witness edges). |
| **D35-T3 / A4 — `assert_fact` typed refusal + reconciliation** | **PASS** | Decision C1 recorded: kept in `WriteActionKind`, removed from producer/template surface. `T3_assert_fact.cypher` deleted; `graph/writer.py:31-43,59-67` has no `assert_fact` template/lease/guard; `writer.py:210-216` raises `TurnRejected(E_UNSUPPORTED_KIND)` before `_params` for any template-less kind; `gatekeeper.py:202-204` residual fallback is the same typed error (no escaping `NotImplementedError`; `rg -n "raise NotImplementedError" src` → none). `domain/errors.py:59` adds `E_UNSUPPORTED_KIND`; `domain/invariants.py:29-36,109-116` reconciles INV-02/INV-15 with the tree; stale gatekeeper/writer docstrings updated. Tests: `tests/unit/test_d35_graph.py:55,72`, `tests/unit/test_d35_memory.py:292,315` (`_params` monkeypatched to fail if reached), `tests/integration/test_d35_memory.py:374` (real Writer raises `TurnRejected(E_UNSUPPORTED_KIND)`, not `ParameterMissing`, `origin='llm_claim'` count 0); `tests/unit/test_queries.py:21` (T3 absent). |
| **D35-T4 / A5 — belief rendered to asking agent** | **PASS** | `ContextBuilder._admission_map` keeps D36 PUBLIC precedence (`context_builder.py:227-229` before belief at `:233-236`), `_prov` emits `learn=`/`via=` (`:313-339`). `tests/integration/test_d35_memory.py:433` runs tick 1 through `TurnRunner`, then asserts tick-2 `prepare("kael", 2)`: non-public `f_d35_secret` under `PRZEKONANIA` with `learn=1|via=KNOWS_ABOUT`; `PUBLIC` `f_seed_debt` under `PRAWDA` with `vis=PUBLIC`, `via=PUBLIC`, no `learn=`, and absent from `PRZEKONANIA`; `:463-466` asserts byte-identical re-render text and prompt hash. Removing the write leaves `learn=0` (test fails); removing the renderer link removes `PRZEKONANIA`/`learn=` (test fails). |
| **D35-T5 / A6 — no regression** | **PASS** | See commands/output in §3: lint/format clean; mypy strict clean (48 files); unit/contract/e2e `450 passed, 1 failed` where the sole failure is the known pre-existing D25 generator-string mismatch (`test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable`, `bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`); integration+concurrency `86 passed` against real Neo4j 5.26 (includes 12 D35 integration tests); `make audit` `0 fail, 1 warn, 8 info` (WARN is the documented TD-010 DOCX checkout-mtime artefact). |
| **A7 — scope boundary** | **PASS** | `git diff --name-status main...HEAD` touches only: `benchmarks/results/{summary,ablations/summary}.{csv,json}`, `docs/engineering/AUDIT_ANSWERS.md`, `domain/{actions,errors,invariants,writes}.py`, `graph/cypher/read/ego_vis_d{1,2,3}.cypher`, `graph/cypher/write/{T2_speak,T13_knows_about}.cypher` (+ deleted `T3_assert_fact.cypher`), `graph/writer.py`, `orchestrator/{gatekeeper,turn,validators}.py`, and `tests/**` (6 files). No `automation/**`, `world/**`, `benchmarks/harness/**`, `domain/decision.py`, `context_builder.py`, `TASKS.md`, `BACKLOG.md`, `README.md`, thesis or DOCX change. No parked D36-a/D36-b/D41-a/D38/D39/D37 work implemented early; no provider arm. |
| **A8 — determinism** | **PASS** | `tests/e2e/test_determinism.py` green inside the 450-pass run; T4 integration byte-identical re-render + equal `prompt_hash` (`tests/integration/test_d35_memory.py:463-466`); `tests/unit/test_context_builder.py` green. |
| **A9 — mock re-stamp diff** | **PASS** | Independent structural diff of `main` vs HEAD JSON/CSV: `summary` 30→30 rows, `ablations` 40→40 rows; only `commit` (`4e96f3f…`→`d7b4ff2…`), `wall_s` (timing), and `context_tokens_mean/max` (graphrag rows only) changed; `non-intended` field diffs = 0; all rows `dirty=False`, `provider=mock`, `model=scripted-inference`; external results and `measurement-v2.json` untouched. Stamp commit `d7b4ff2` is an ancestor of HEAD with only docs/benchmark artefacts after it (`make audit` reports both rows `stamped d7b4ff2…; only docs/artefacts changed since`). No provider arm, no new model-behaviour claim. |

---

## 3. Commands and output

All commands run in `.worktrees/d35-subjective-memory` @ `7d7497c` unless noted.

| Command | Output |
|---|---|
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (rc=0); WARN = `thesis DOCX is older than its sources` (documented checkout-mtime artefact, TD-010); both bench rows `INFO bench stamped d7b4ff26ca29de98ad7a5fc33786ad685e0dc092; only docs/artefacts changed since` |
| `make lint` | `All checks passed!` / `180 files already formatted` (rc=0) |
| `make typecheck` | `Success: no issues found in 48 source files` (rc=0) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 450 passed in 2.87s`; sole failure `tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable` — pre-existing generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), same as recorded in prior D36/cleanup-D36 audits, unrelated to D35 |
| Integration/concurrency against Neo4j 5.26 | `86 passed in 18.59s` — including all 12 D35 integration tests (`tests/integration/test_d35_memory.py` 9 + `test_d35_witness.py` 3) |
| `git diff --check main...HEAD` | flags trailing whitespace on changed CSV rows only, because the tracked summary CSV blobs use CRLF identically on `main` and HEAD (`old CRLF 31 / new CRLF 31`); existing format, no content/functional issue (non-blocking) |

**Integration environment note (no repo change).** The worktree's `testcontainers` fixture is blocked
in this role sandbox by the loopback-port policy (`PermissionError: [Errno 1] Operation not permitted`
on the Ryuk reaper port), as the implementer also recorded. To verify the real-Neo4j tests without
editing the worktree, the auditor copied the clean audited tree to `/tmp/d35-audit` (excluding
`.git`, `.venv`, caches) and changed only that copy's `tests/conftest.py` fixture to point at a local
`neo4j:5.26-community` container on `bolt://localhost:7687` (password `testpass`). No file in the
worktree was modified; the worktree stayed clean.

**Non-blocking observations.**

- `make audit` INFO `stub: 2 NotImplementedError src/socius_engine/orchestrator/gatekeeper.py` counts
  textual mentions in the updated docstring/comment; `rg -n "raise NotImplementedError" src` returns
  no matches, so T3's typed-refusal requirement holds.
- `T13_knows_about` refreshes `learned_tick`/`source`/`confidence`/`stance` on re-assertion while
  keeping `valid_from_tick` and a single edge; the contract asks MERGE-on-pair idempotency and the
  integration test pins exactly this behaviour.
- `D35-T4` uses `TurnRunner.run` for turn 1 and `TurnRunner.prepare` for turn 2 (no second model
  decision needed) to assert the rendered prompt line and deterministic re-render.

---

## 4. Verdict

**PASS.** All four D35 tasks are implemented inside the declared scope and pinned by tests that fail
if the behaviour is removed: `memory_proposals` writes a real `KNOWS_ABOUT` edge with `learned_tick`
and refuses every invalid proposal with a typed error; `evidence_event_id` accepts an Event/Fact graph
key validated against the snapshot; `SPEAK_TO` snapshots co-located witnesses and the Event gate in
`ego_vis_d{1,2,3}` is tightened in the same change so a non-witness cannot reach the Event; `assert_fact`
is refused typed before `_params` and its old template is gone with reconciled invariants; the next
prompt renders the belief under `PRZEKONANIA` (`learn=<tick>|via=KNOWS_ABOUT`) while PUBLIC facts stay
`PRAWDA`/`via=PUBLIC`. Lint/format/mypy are clean, unit/contract/e2e is `450 passed` with only the
known pre-existing D25 failure, integration+concurrency is `86 passed` against real Neo4j 5.26, and
`make audit` is `0 fail`. The mock benchmark re-stamp differs only in commit/wall-time/graphrag token
columns with `dirty=False` and no provider arm. Ready for the architect to request human merge
approval; this verdict is not a merge command.

## Blockers

None.

## Required remediation for this gate

None.

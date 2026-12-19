# AUDIT_REPORT

Gate: D38
Commit: 2272eb5756e5ef1e018419bb138be032b591c86f
Verdict: PASS
Ready for merge: yes
Benchmark: mock re-stamp at 21382ca516d2a0ed60819c3e89fe2df32b7e0217 (dirty=False); no provider run
Waiver: none

> Round 77 — independent feature audit of gate **D38** (relationship dynamics and System 2
> long-term memory) on `feature/d38-relationship-dynamics`. Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D38`, `Worktree: .worktrees/d38-relationship-dynamics`,
> `Branch: feature/d38-relationship-dynamics`, `Lifecycle: feature`), resolved with
> `automation/workflow/gate-root.sh --status`. All code, tests, evidence and benchmark artefacts
> were read and executed from the recorded worktree, not from `main`'s older `AUDIT_REPORT.md`.
> Read-only audit: only this file was written and committed; no `src/**`, `tests/**`,
> `benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`, DOCX, `docs/thesis/**`,
> `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `CLEANUP_ANSWERS.md`, `AUDIT_ANSWERS.md` or
> `README.md` was edited; nothing was merged, pushed, repaired or refactored.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d38-relationship-dynamics` (matches `TASKS.md`; resolved by `gate-root.sh --status`) |
| Branch | `feature/d38-relationship-dynamics` (matches `TASKS.md`) |
| Audited branch tip (before this report) | `2272eb5756e5ef1e018419bb138be032b591c86f` (`D38-R1: re-stamp mock benchmarks at 21382ca and record READY evidence`) |
| Implementation commit | `21382ca516d2a0ed60819c3e89fe2df32b7e0217` (`D38: S2 relationship dynamics, T8 hardening and relation rendering (T1-T6)`) |
| Contract/base (`main` at audit start) | `8e9ac0a065581af933f7c2e0cbd670d834772d10` |
| Merge base | `8e9ac0a`; `git merge-base --is-ancestor main HEAD` → rc=0 |
| Worktree state | clean (`git status --porcelain` empty) before writing this report |
| Contract header | `Gate: D38`, `Lifecycle: feature` (advisory; actual phase is feature audit) |
| Waiver | none |
| Benchmark stamp | `21382ca516d2a0ed60819c3e89fe2df32b7e0217`, `dirty=False`, `provider=mock`, `model=scripted-inference` |

```text
$ automation/workflow/gate-root.sh --status
Gate: D38
Lifecycle: feature
Branch: feature/d38-relationship-dynamics
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d38-relationship-dynamics
HEAD: 2272eb5
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d38-relationship-dynamics

$ git diff --name-status main...HEAD
M	benchmarks/results/ablations/summary.csv
M	benchmarks/results/ablations/summary.json
M	benchmarks/results/summary.csv
M	benchmarks/results/summary.json
M	docs/engineering/AUDIT_ANSWERS.md
M	docs/engineering/architecture/part1-data-layer.md
M	src/socius_engine/domain/decision.py
M	src/socius_engine/graph/cypher/write/T8_change_relation.cypher
M	src/socius_engine/graph/writer.py
M	src/socius_engine/orchestrator/context_builder.py
M	src/socius_engine/orchestrator/synthesizer.py
A	tests/integration/test_d38_relationships.py
A	tests/unit/test_d38_graph.py
A	tests/unit/test_d38_render.py
A	tests/unit/test_d38_s2.py
```

---

## 2. Task verification (A1–A9)

| Task | Verdict | Evidence (read from `.worktrees/d38-relationship-dynamics` @ `2272eb5`) |
|---|---|---|
| **A1 / D38-T1** dispatch by kind, `REFLECTION` unchanged, no silent collapse | **PASS** | `orchestrator/synthesizer.py:231-237` dispatches `validated_actions_for(proposal, ctx=ctx, agent_key=agent_key)` before constructing/committing the turn; refusal is `_reject` + `return None`. `:254-261` passes the dispatched action list to `commit_turn`; `:388-421` maps `REFLECTION → reflect` byte-identically, `RELATIONSHIP_DELTA → change_relation`, and refuses unsupported kinds. Tests: `tests/unit/test_d38_s2.py:93` (`test_reflection_action_is_byte_identical`), `:101` (`test_relationship_delta_maps_to_change_relation_not_reflect`), `:128` (`test_task_creation_and_global_event_are_refused_typed`), `:398` (`test_valid_relationship_delta_commits_change_relation` asserting `actions[0].kind == "change_relation"` and `kind=RELATIONSHIP_DELTA` in `last_committed`), `:430` (replay not counted committed). Existing `tests/unit/test_d34_s2_reflection.py` stays green in the unit run. |
| **A2 / D38-T2** `RELATIONSHIP_DELTA` end-to-end (edge values, clamp, `last_reason`, replay) | **PASS** | `orchestrator/synthesizer.py:348-420` validates `{target_key, trust_delta, affinity_delta, reason}` and builds `ValidatedAction(kind="change_relation", params={...})`; `graph/cypher/write/T8_change_relation.cypher:1-14` clamps trust `[-1,1]`, affinity `[0,1]`, sets `r.last_reason = $reason`, `version+1`, `last_interaction_tick`, `valid_to_tick=NULL`, emits no Event and has no `expected_version` guard; `domain/decision.py:116-125` adds `RelationshipDelta.affinity_delta`. Tests: `tests/integration/test_d38_relationships.py:142` (`test_s2_relationship_delta_changes_knows_edge_and_replays_noop`: seeded `0.3/0.4 → 0.55/0.6`, `last_reason`, `version 1→2`, `_TurnAudit +1`, Event count unchanged, `graph_version +1`, then same S2 turn key replays with all unchanged), `:190` (`test_s2_relationship_delta_clamps_to_bounds`, four ticks covering upper/lower clamps and reason per tick). Unit: `tests/unit/test_d38_graph.py:56` and `:207`. |
| **A3 / D38-T2** guards (unknown/out-of-slice/non-Agent/self target, invalid/out-of-range deltas, graph unchanged, no MERGE pair) | **PASS** | `orchestrator/synthesizer.py:348-385` (finite numeric delta in `[-1,1]`, bool/non-number refused, target/reason validation), `:388-403` (`scope`/`agent_id` and kind guards), `:404-420` (`_target_from_payload` checks target is a different `Agent` node in `ctx` before action build). Guards run before `commit_turn`, so nothing is written. Tests: `tests/unit/test_d38_s2.py:165-297` (missing/None fields, bad type/bool/non-finite/±1.5, inclusive bounds, reason length/type, invalid/unknown/out-of-slice/non-Agent/self target, missing ctx), `tests/integration/test_d38_relationships.py:245` (`test_relationship_delta_guard_refusals_leave_graph_unchanged`, six parametrized cases: ghost, unlinked existing Agent `outsider`, self `kael`, non-Agent `f_seed_debt`, `trust_delta=1.5`, `affinity_delta=-1.5`; asserts `KNOWS` props/count, `graph_version`, `_TurnAudit` unchanged), `:266` (`test_unknown_target_never_merges_a_knows_pair`). |
| **A4 / D38-T3** explicit refusals (`TASK_CREATION`, `GLOBAL_EVENT`, `scope=WORLD`, mismatched `agent_id`) counted and never committed | **PASS** | `orchestrator/synthesizer.py:388-420`: `scope != "AGENT"` → `E_UNSUPPORTED_KIND`; mismatched non-None `agent_id` → `E_REF_UNKNOWN_AGENT`; `TASK_CREATION`/`GLOBAL_EVENT` → `E_UNSUPPORTED_KIND`; `TRUTH_FACT` → `E_TRUTH_FACT_FORBIDDEN`; `scope=AGENT` with unset/equal `agent_id` accepted. Refusal path `:231-237` calls `_reject` (updates `rejected`, `rejection_reasons`, `last_error`, `last_rejection`) and returns before turn construction/commit. Gatekeeper `TurnRejected` also recorded with its typed code at `:262-264`. Tests: `tests/unit/test_d38_s2.py:128,134,140,147,155,373,386,450` (`test_unset_or_equal_agent_id_is_accepted`, `test_run_refusal_writes_nothing_and_counts`, `test_gatekeeper_turn_rejected_records_typed_code`, `test_tick_report_counts_refusal_and_never_claims_it_committed` asserting `system2_rejected==1`, `rejection_reasons=={"E_UNSUPPORTED_KIND":1}`, `system2_committed==0`, `last_committed is None`), `tests/integration/test_d38_relationships.py:302` (all six refusal cases write nothing). `tests/unit/test_rejection_diagnostics.py:251-269` remains green (kind tokens still in `S2_CONTRACT_HINT`). |
| **A5 / D38-T4** `T8`/`_params` hardening, C03, architecture reconciliation, no `expected_version` guard | **PASS** | `graph/writer.py:242-271` `_change_relation_params` requires/validates `target_key`, finite `trust_delta`/`affinity_delta` in `[-1,1]`, optional `reason` ≤400, refuses self-loop (`target_key == turn.agent_key`) with `E_SELF_TARGET`; called from `_params` at `:305-309` before any query runs, and `_apply` calls `_params` before `tx.run` (`:211-243`). `_params` also binds `trust_delta`/`affinity_delta`/`reason` in the optional list (`:285-301`), so `ParameterMissing` cannot escape. `change_relation` is lease-guarded but absent from `_VERSION_GUARDED`/`_GUARD_BY_KIND` (`writer.py:59-80`), keeping commutable semantics. Architecture note `docs/engineering/architecture/part1-data-layer.md:375` now matches the tree (clamped commutable `SET`, `last_reason`, `version+1`, self-loop refused, `_TurnAudit.turn_key`, no Event, no `expected_version`). Tests: `tests/unit/test_d38_graph.py:56,71,81,90,112,120,136,145,158,175,182,193`; conflict-suite `tests/concurrency/test_conflict_suite.py::test_race_scenario[trust_delta]` passed in the full integration+concurrency run. |
| **A6 / D38-T5** S1 prompt renders outgoing `KNOWS` `trust`/`aff`, incoming bare, deterministic | **PASS** | `orchestrator/context_builder.py:469-498` `_edge_line` returns the bare raw `KRAW src|type|target` unchanged unless the edge is outgoing `KNOWS` (`edge.source == agent_key`) with a present prop; then renders target Agent as `a:<key>` and appends `trust=<v>` then `aff=<v>` (`_format_relation_value` at `:46-54` trims float noise deterministically). Tests: `tests/unit/test_d38_render.py:50` (outgoing seeded raw `kael→barris` becomes `KRAW kael|KNOWS|a:barris|trust=0.3|aff=0.4`), `:66` (incoming to barris and to kael stay bare with no `trust=`/`aff=`), `:78` (empty props bare), `:92` (single prop), `:117` (deterministic text/hash), `:126` (non-`KNOWS` bare), `:141` (S2 same renderer); `tests/integration/test_d38_relationships.py:323` over real seeded Neo4j; `tests/unit/test_context_builder.py:268` stays green. |
| **A7 / D38-T6** S1 never changes `KNOWS` + no regressions | **PASS** | S1 mapping `orchestrator/gatekeeper.py` is unchanged and has no `KNOWS` writer; the only new `change_relation` producer is the S2 dispatch `orchestrator/synthesizer.py:404-420`. Test: `tests/integration/test_d38_relationships.py:365` (`test_s1_actions_never_change_knows` runs SPEAK_TO, GIVE (transfer), BEGIN_TASK, COMPLETE_TASK, TAKE/get, MOVE_TO and WAIT, asserts no mapped S1 action is `change_relation` and `KNOWS` props/count unchanged). Regression commands below: ruff/format/mypy clean; unit/contract/e2e `557 passed, 1 failed` (sole pre-existing D25 generator-string failure, unchanged by D38); full integration/concurrency `103 passed`; `make audit` `0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN only). |
| **A8 / scope** only declared D38 paths; no `automation/**`, `world/**`, `benchmarks/harness/**`, contract/README edits | **PASS** | `git diff --name-status main...HEAD` (§1) contains only: `domain/decision.py` (allowed `affinity_delta` model change), `graph/writer.py`, `graph/cypher/write/T8_change_relation.cypher`, `orchestrator/{synthesizer,context_builder}.py`, four new `tests/**` files, architecture note line reconciliation, `AUDIT_ANSWERS.md`, and the four declared `benchmarks/results/**` re-stamp files (`ImplementerWrite: benchmarks/results`). No `automation/**`, `world/**`, `benchmarks/harness/**`, `examples`, `orchestrator/{tick_engine,gatekeeper,validators}.py`, `domain/errors.py`, `TASKS.md`, `BACKLOG.md`, `README.md`, thesis/DOCX, `TECH_DEBT.md` or `CLEANUP_ANSWERS.md` change. `git diff --check main...HEAD -- . ':(exclude)benchmarks/results/*.csv'` → rc=0 (the CSV rows are CRLF, matching the base files on `main`; non-blocking). No parked idea from `BACKLOG.md` was implemented. |
| **A9 / mock re-stamp** | **PASS** | Independent comparison of `main` vs `HEAD` `benchmarks/results/{summary,ablations/summary}.{csv,json}`: 30/30 and 40/40 rows, keys/order equal; all rows stamped `21382ca516d2a0ed60819c3e89fe2df32b7e0217`, `dirty=False`, provider `mock`, model `scripted-inference`; only `commit`, `wall_s` and `context_tokens_mean` on graphrag rows changed (`864.9→869.7`, `973.7→978.5` in the matrix; ablations include the same graphrag shift), `context_tokens_max` and every deterministic/behavioural column unchanged; `benchmarks/results/external/**` and `measurement-v2.json` untouched. No provider arm/run; no model-behaviour claim. |

### Commands run (in `.worktrees/d38-relationship-dynamics` @ `2272eb5`)

| Command | Output |
|---|---|
| `.venv/bin/python -m ruff check .` | `All checks passed!` (rc=0) |
| `.venv/bin/python -m ruff format --check .` | `184 files already formatted` (rc=0) |
| `MYPY_CACHE_DIR=/tmp/d38-audit-mypy .venv/bin/python -m mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 48 source files` (rc=0) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 557 passed in 2.97s`; sole failure `tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable` — the recorded pre-existing generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`); neither that test nor either measurement source is in the D38 diff, and the same failure is recorded in the Round-75/76 audits |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d38_graph.py tests/unit/test_d38_render.py tests/unit/test_d38_s2.py -o addopts="" -q -p no:cacheprovider` | `107 passed in 0.10s` (rc=0) |
| `PYTHONPATH=/tmp/d38-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration/test_d38_relationships.py -o addopts="" -q -p no:cacheprovider` (local Neo4j 5.26 community on loopback `127.0.0.1:7688`, temporary out-of-repo testcontainers shim; no repo file changed) | `17 passed in 5.51s` (rc=0) |
| `PYTHONPATH=/tmp/d38-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider` | `103 passed in 17.80s` (rc=0) |
| `make audit UV_CACHE_DIR=$PWD/.venv/.cache/uv RUFF_CACHE_DIR=$PWD/.venv/.cache/ruff MYPY_CACHE_DIR=$PWD/.venv/.cache/mypy` | `audit: 0 fail, 1 warn, 8 info` (rc=0); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 21382ca516d2a0ed60819c3e89fe2df32b7e0217; only docs/artefacts changed since benchmarks/results/{summary,ablations/summary}.csv` |
| `make audit ...` on `main` @ `8e9ac0a` (comparison, no changes) | `audit: 0 fail, 0 warn, 8 info` (rc=0) — confirms the single worktree WARN is the fresh-checkout DOCX mtime artefact, not a repo finding |
| `git merge-base --is-ancestor main HEAD ; echo rc=$?` | `rc=0` |
| `git diff --check main...HEAD -- . ':(exclude)benchmarks/results/*.csv'` | clean (rc=0) |

### Notes / non-blocking observations

- **Integration environment reproduced.** The implementer's `/tmp/d38-shim` routes testcontainers'
  `Neo4jContainer` to a local Neo4j 5.26 community instance (`127.0.0.1:7688`, auth
  `neo4j/testpass`), the same sandbox loopback accommodation recorded in D35/D36/D41. The shim is
  outside the repository; no repository file was modified. All 17 D38 integration tests and the full
  integration/concurrency suite pass against real Neo4j.
- **DOCX WARN.** Reproduced only in the fresh worktree (`0 fail, 1 warn, 8 info`), absent on `main`
  (`0 fail, 0 warn, 8 info`); no thesis/DOCX source changed in the diff.
- **CSV line endings.** `benchmarks/results/**/summary.csv` are CRLF on both `main` and the branch,
  so `git diff --check` flags the re-stamped rows as trailing whitespace; not a D38-introduced
  defect and not a gate criterion (all other paths are check-clean).
- **No waiver / no blocked section.** `TASKS.md` records no waiver for D38; none was needed.

---

## 3. Verdict

**PASS.** All D38 tasks T1–T6 and evidence items A1–A9 hold against the recorded worktree at
`2272eb5` (implementation `21382ca`): dispatch is context- and kind-aware with no silent collapse,
valid `RELATIONSHIP_DELTA` proposals commit clamped `KNOWS.trust`/`affinity`, `last_reason`,
`version+1`, no Event and replay-idempotently through T8; invalid/unknown/self targets and
out-of-range deltas are refused typed before any write and never MERGE-create an edge;
`TASK_CREATION`/`GLOBAL_EVENT`/`scope=WORLD`/mismatched `agent_id` are refused typed, counted and
never reported committed; `T8`/`_params` never leak `ParameterMissing`; the S1 prompt renders
outgoing `KNOWS` `trust`/`aff` with incoming edges bare and deterministic output; S1 never writes
`KNOWS`; scope stayed inside the contract; the mock artefacts were re-stamped at `21382ca`
(`dirty=False`) with only the expected prompt-token/commit/wall diffs; lint/format/mypy are clean,
D38 unit is `107 passed`, D38 integration is `17 passed`, full integration/concurrency is
`103 passed`, unit/contract/e2e is `557 passed, 1 failed` (pre-existing D25 only), and `make audit`
is `0 fail` with only the documented fresh-worktree DOCX mtime WARN. Ready for the architect to
request human merge approval; this verdict is not a merge command.

## Blockers

None.

## Required remediation for this gate

None.

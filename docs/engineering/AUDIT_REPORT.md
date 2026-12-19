# AUDIT_REPORT

Gate: D36
Commit: 687fa064659578d9b3d70a6fa644882910a37dec
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 73 — independent feature audit of gate **D36** (knowledge isolation and tick correctness)
> on `feature/d36-knowledge-isolation`. Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D36`, `Worktree: .worktrees/d36-knowledge-isolation`,
> `Branch: feature/d36-knowledge-isolation`, `Lifecycle: feature`), resolved with
> `automation/workflow/gate-root.sh --status`; all evidence was read from the recorded worktree,
> never from `main`'s older `AUDIT_REPORT.md`. Read-only audit: only this file was written and
> committed; no `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`,
> `Makefile`, DOCX, `docs/thesis/**`, `TASKS.md`, `BACKLOG.md`, `README.md` or
> `AUDIT_ANSWERS.md` was edited; nothing was merged, pushed or repaired.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d36-knowledge-isolation` (matches `TASKS.md`; resolved by `gate-root.sh --status`) |
| Branch | `feature/d36-knowledge-isolation` (matches `TASKS.md`) |
| Audited commit (branch HEAD before this report) | `687fa064659578d9b3d70a6fa644882910a37dec` |
| Implementation commit | `4e96f3f85b9b2008118c5e90ad4c1957de71ff8f` (`D36: knowledge isolation and tick correctness (T1-T6)`) |
| Evidence/stamp commit | `687fa06` (adds re-stamped `benchmarks/results/**` and `AUDIT_ANSWERS.md`; no source/test change) |
| Contract commit (`main` at audit time) | `5ce55bb` (D41 `e3b646e` + cleanup-D41 `06bdf2e` merged; opens D36) |
| Worktree state | clean (`git status --porcelain` empty) before and after |
| Contains `main` | yes (`git merge-base --is-ancestor main HEAD` rc=0) |
| Contract header | `Gate: D36`, `Lifecycle: feature` (matches actual phase: feature audit) |
| Waiver | none |
| Benchmark | mock re-stamp at `4e96f3f` (`dirty=False`), verified below |

```text
$ automation/workflow/gate-root.sh --status
Gate: D36
Lifecycle: feature
Branch: feature/d36-knowledge-isolation
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d36-knowledge-isolation
HEAD: 687fa06
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d36-knowledge-isolation

$ git log --oneline main..HEAD
687fa06 (HEAD -> feature/d36-knowledge-isolation) D36: re-stamp mock benchmarks at 4e96f3f and record D36-R1 evidence
4e96f3f D36: knowledge isolation and tick correctness (T1-T6)

$ git diff --name-status main...HEAD
M	benchmarks/results/ablations/summary.csv
M	benchmarks/results/ablations/summary.json
M	benchmarks/results/summary.csv
M	benchmarks/results/summary.json
M	docs/engineering/AUDIT_ANSWERS.md
M	src/socius_engine/graph/cypher/read/ego_vis_d1.cypher
M	src/socius_engine/graph/cypher/read/ego_vis_d2.cypher
M	src/socius_engine/graph/cypher/read/ego_vis_d3.cypher
M	src/socius_engine/orchestrator/activation.py
M	src/socius_engine/orchestrator/context_builder.py
M	src/socius_engine/orchestrator/synthesizer.py
M	src/socius_engine/orchestrator/tick_engine.py
M	src/socius_engine/orchestrator/turn.py
A	tests/integration/test_d36_location.py
A	tests/integration/test_d36_s2_acl.py
M	tests/unit/test_context_builder.py
A	tests/unit/test_d36_tick.py
M	tests/unit/test_queries.py
M	tests/unit/test_synthesizer.py
M	tests/unit/test_x2_closeout.py
```

---

## 2. Task verification

| Task | Verdict | Evidence (read and re-run independently from the worktree) |
|---|---|---|
| **D36-T1** renderer fails closed | **PASS** | `_admission_map` returns `{}` when the root is absent (`src/socius_engine/orchestrator/context_builder.py:190-193`, replacing the old `list(ctx.nodes)` fallback); `build` uses the admitted keys and filters edges to those whose **both** endpoints are authorised (`:101-109`), and renders KRAW/location/hop-depth from that filtered edge set (`:119`, `:165`). Tests `tests/unit/test_context_builder.py:227` (`test_missing_root_fails_closed_no_node_lines`) and `:254` (`test_edge_to_withheld_node_never_appears_in_raw_text`) assert on the rendered raw text that `f_secret`/`SECRET` and its edge do not appear. Removing either fix fails these tests. |
| **D36-T2** belief split + provenance | **PASS** | Section choice now follows admission (`context_builder.py:131-134`): `PRZEKONANIA` only for `admission.kind == "belief"`, else `PRAWDA`; `fact.truth` is no longer read. Belief admission requires a root `KNOWS_ABOUT`/`PERCEIVED` edge with `learned_tick <= tick`, deterministic lowest `(learned_tick, type)` (`:204-215`), with PUBLIC/OWNER/GROUP/LOCATION taking precedence (`:217-237`). `_prov` emits `vis=|src=|t=|learn=<n>|via=<KNOWS_ABOUT\|PERCEIVED>` for belief admission and `via=PUBLIC\|OWNER\|GROUP\|self` otherwise (`:313-339`). Tests: `tests/unit/test_context_builder.py:340` (`test_believed_secret_fact_is_przekonanie_with_belief_provenance`, also asserts byte-identical re-render), `:365`, `:385`, updated `:84` provenance, and updated `tests/unit/test_x2_closeout.py:287-329`; the legacy truth-split expectation was replaced, not silently weakened. |
| **D36-T3** `LOCATION` scope in Cypher | **PASS** | All three ego queries add the exclusive `LOCATION` branch at every hop: `ego_vis_d1.cypher:11-25` (hop 1), `ego_vis_d2.cypher:8-45` (hops 1–2), `ego_vis_d3.cypher:8-70` (hops 1–3). A `visibility='LOCATION'` node is admitted only through `EXISTS { MATCH (root)-[locN:LOCATED_IN]->(lnodeN:Location) WHERE lnodeN.key = nN.location_key AND coalesce(locN.valid_from_tick, 0) <= $tick AND (locN.valid_to_tick IS NULL OR locN.valid_to_tick > $tick) }`, with the non-LOCATION branch gated by `visibility <> 'LOCATION'` so belief/`allowed_visibility` cannot widen it. `turn.py` keeps `allowed_visibility=("PUBLIC",)` (`turn.py:480`), no `group_keys` plumbing changed. `tests/unit/test_queries.py:61` guards every hop. Real Neo4j 5.26 integration tests `tests/integration/test_d36_location.py:143,159,176,192,203` cover on-location Fact/Item visible in slice and prompt, off-location hidden from both, movement/boundary, missing `LOCATED_IN`, and hop-2 enforcement. |
| **D36-T4** S2 snapshot not wider than agent | **PASS** | `MemorySynthesizer.run` retrieves with `allowed_visibility=("PUBLIC",)`, `group_keys=()` (`synthesizer.py:185-193`), dropping the old `["PUBLIC","LOCATION","GROUP"]` widening. Uncited proposals pass `evidence_keys=claimed` (empty) with no snapshot backfill (`:214-223`), which keeps `validate_system2_proposal` valid. Unit tests `tests/unit/test_synthesizer.py:227` (ACL kwargs) and `:259` (empty evidence, not whole snapshot); existing cited/unresolved evidence tests `:183,:196,:208` stay green. Integration `tests/integration/test_d36_s2_acl.py:65` asserts S2 node keys ⊆ S1 slice on the same real graph, on-location `LOCATION` node present, off-location node absent from both. Note: `group_keys=()` matches the tree's S1 `TurnRunner`, which passes no group keys and has no group-membership source (`turn.py:480,515-517`; `graph/queries.py:70-88`); no plumbing was silently added. |
| **D36-T5** signal read error fails closed | **PASS** | `_signals` returns `None` and records `signal_errors` when a present repository raises (`tick_engine.py:320-332`); `run_tick` then calls `ActivationScheduler.fail_closed_plan` (`tick_engine.py:135-138`; `activation.py:145-164`), producing `active=()`, all agents `ASLEEP`, reason `signal_read_error`, zero turns. `repository is None` still returns `{}` and takes the documented all-ACTIVE harness default (`tick_engine.py:326-327`). Tests `tests/unit/test_d36_tick.py:124` (`test_repository_none_keeps_harness_default_all_active`) and `:137` (`test_signal_read_error_fails_closed_to_zero_turns`) fail if the error path returns `{}`/default plan; existing `tests/e2e/test_determinism.py:45` and `tests/unit/test_activation.py:33-37` remain green. |
| **D36-T6** real activation state + stimulus to prompt | **PASS** | State persists every tick (`tick_engine.py:142`), and `ActivationScheduler.activate` records deferred agents `ASLEEP` (`activation.py:125-129`), making the `ASLEEP` gate live on the next tick while the silence deadline still forces a wake. Adapter rows carry `summary` into `payload`, normalised `target_ids` and `location_id`, and each row is built/ingested inside a per-row `try` so absent/empty `agent_id` or non-mapping rows never abort `run_tick` (`tick_engine.py:32-52,106-131`). Frozen tick events are passed to `prepare`/`run` (`tick_engine.py:158,313`); `TurnRunner.prepare` merges only observations where the agent is actor or target into the prompt `ZDARZENIA` rows with their summary (`turn.py:507-541`). Tests: `tests/unit/test_d36_tick.py:155` (deferred → persisted `ASLEEP` → forced wake at deadline), `:184` (`ROUTINE` branch reached through `run_tick`), `:201` (stimulus/targets/location + malformed rows), `:243` (frozen observations passed to serial run), `:323` (involved-only observation in prompt), `:444` (adapter summary reaches woken actor prompt, not uninvolved agent). |
| **A7** no regression | **PASS** | Ruff/format/mypy clean; unit/contract/e2e `426 passed, 1 failed` with only the pre-existing D25 generator-string failure, independently reproduced on `main`; integration+concurrency against real Neo4j 5.26 `74 passed`; `make audit` `0 fail, 1 warn, 9 info` (DOCX WARN is the fresh-worktree mtime artefact; `main` gives `0 fail, 0 warn, 9 info`). Commands/output in §3. |
| **A8** scope + mock re-stamp | **PASS** | Source diff is exactly the permitted `ego_vis_d{1,2,3}.cypher` and `orchestrator/{context_builder,activation,tick_engine,synthesizer,turn}.py`; no `benchmarks/harness/**`, `automation/**`, `world/**`, `domain/**`, thesis/DOCX, `TASKS.md`, `BACKLOG.md`, `README.md`, `AUDIT_REPORT.md` edit. Prompt/contract text changes are limited to the T2 provenance fields (`learn=`/`via=`) and T6 `ZDARZENIA` observation rows; `turn.py` touches only observation plumbing. Mock re-stamp comparison over tracked JSON rows (30 + 40 rows matched by config/ablation/seed/ticks): `summary.json` changed only `commit` (30), `wall_s` (30), and `context_tokens_mean`/`context_tokens_max` on the 10 `graphrag` rows; `ablations/summary.json` changed only `commit` (40), `wall_s` (39) and `context_tokens_*` on the 40 `graphrag` rows — no other field changed, both stamped `4e96f3f…`, `dirty=False`. |
| **A9** determinism | **PASS** | `tests/e2e/test_determinism.py` green (`test_noop_loop_deterministic` runs seed 42 twice and compares digests), and context-builder determinism tests `test_render_is_deterministic` and the belief-render re-build assert byte-identical text and stable `prompt_hash`. Targeted run `5 passed in 0.07s`. |

---

## 3. Commands run (in `.worktrees/d36-knowledge-isolation`, unless noted)

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (rc=0) |
| `.venv/bin/ruff format --check .` | `176 files already formatted` (rc=0) |
| `MYPY_CACHE_DIR=/tmp/aud-d36-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 48 source files` (rc=0) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 426 passed in 2.89s`; sole failure `tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable` — pre-existing `bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py` generator-string mismatch, reproduced on `main` at `5ce55bb` (`1 failed`) |
| `PYTHONPATH=/tmp/d36-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider` | `74 passed in 10.17s` (rc=0) — run sequentially after starting a real `neo4j:5.26-community` container mapped to loopback `127.0.0.1:7688`; the out-of-repo `/tmp/d36-shim` sitecustomize redirects testcontainers to that container because the Reaper is blocked by the sandbox loopback rule (same limitation recorded in D41). No repository file was changed |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/e2e/test_determinism.py tests/unit/test_context_builder.py::test_believed_secret_fact_is_przekonanie_with_belief_provenance tests/unit/test_context_builder.py::test_render_is_deterministic -o addopts="" -q -p no:cacheprovider` | `5 passed in 0.07s` (rc=0) |
| `make audit UV_CACHE_DIR=/tmp/aud-d36-uv RUFF_CACHE_DIR=/tmp/aud-d36-ruff MYPY_CACHE_DIR=/tmp/aud-d36-mypy` | `audit: 0 fail, 1 warn, 9 info`; WARN = documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 4e96f3f85b9b2008118c5e90ad4c1957de71ff8f; only docs/artefacts changed since` |
| `make audit …` on `main` @ `5ce55bb` (comparison) | `audit: 0 fail, 0 warn, 9 info` — confirms the single WARN is the fresh-worktree DOCX mtime artefact, not a repo finding |
| `git diff --check main...HEAD` | clean (rc=0) |

---

## 4. Non-blocking observations (no remediation required for D36)

- **T4 `group_keys`:** the contract wording mentions "that agent's `group_keys`"; the tree has no
  per-agent group-membership source and S1 `TurnRunner` also passes none, so S2's `group_keys=()`
  is exact S1 parity (S2 ⊆ S1 verified on real Neo4j). No plumbing was added, consistent with
  T3/A8.
- **T6 `ROUTINE` branch:** `ActivationScheduler.activate` now emits `ACTIVE`/`ASLEEP` only (deferred
  agents must be `ASLEEP` per T6), so the `_turn` `ROUTINE` branch is exercised by the injected
  `_RoutineScheduler` plan in `tests/unit/test_d36_tick.py:184` rather than by the default
  scheduler. The branch is covered by a test that reaches it as the contract requires; future
  scheduler semantics could revisit when a real `ROUTINE` producer is desired.
- **Observation tie-break:** `TurnRunner.prepare` keys injected observation rows as
  `obs:<uuid4>` (`turn.py:527`), and `_event_lines` breaks same-tick ties on that key. Rendering
  is deterministic for a fixed snapshot and the e2e determinism path is green, but two same-tick
  adapter rows for one agent in a live run could order by random UUID. Candidate for a later
  cleanup/technical-debt entry, not a D36 acceptance failure.
- **Renderer default `learned_tick`:** the renderer treats a missing `learned_tick` on a belief edge
  as `0` (`context_builder.py:209`, pinned by
  `test_missing_learned_tick_is_zero_and_edge_choice_is_deterministic`), while the Cypher filter
  excludes null `learned_tick`. This is defence-in-depth only for manually supplied slices; the
  product retrieval path remains authoritative.

---

## 5. Verdict

PASS — D36-T1…T6 and A1–A9 hold with `file:line`, tests that fail if the fix is removed, and
independently reproduced command output from the recorded worktree. The renderer fails closed on a
missing root and on edges to withheld nodes; Fact sections follow belief admission with
`learn=`/`via=` provenance; `LOCATION` nodes are scoped by open `LOCATED_IN` at every hop in the
Cypher filter (verified against real Neo4j 5.26); S2's snapshot is no wider than the reflecting
agent's and no longer backfills evidence; a signal read error yields zero turns and records
`signal_errors` while the `repository is None` harness default is pinned; activation state
persists (`ASLEEP` gate live, forced wake at deadline) and adapter stimulus summaries reach only
the involved agent's prompt with malformed rows guarded. Lint/format/mypy are clean, integration +
concurrency are `74 passed`, unit/contract/e2e carry only the pre-existing D25 failure reproduced
on `main`, `make audit` is `0 fail` on both worktree and `main`, and the mock benchmark re-stamp
diff is limited to commit/wall-time plus the intended context-token change. Ready for the
architect to request human merge approval; this verdict is not a merge command.

## Blockers

None.

## Required remediation for this gate

None.

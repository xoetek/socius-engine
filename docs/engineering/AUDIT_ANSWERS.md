Gate: D44
Round: D44-R1
Status: READY_FOR_AUDIT

# D44-R1 — day clock + deterministic daily plans (`T15 create_task`, day-boundary planner, `DZIEN` prompt line)

Implementer handoff for D44 (`docs/engineering/TASKS.md`, contract `main` @ `e6c9f58`; worktree
`.worktrees/d44-day-clock`, branch `feature/d44-day-clock`).

Subagents used (with `agentScope="both"`, `confirmProjectAgents=false`):
- **impl-orchestrator** — read-only verification review of D44-T1/T4, A4/A5 and test coverage
  (`orchestrator/{context_builder,tick_engine}.py`, `graph/writer.py`, `T15_create_task.cypher`,
  `tests/**`); no contract-breaking defect found, no edits.
- **impl-graph** — read-only verification review of D44-T2/T3 (`domain/day_clock.py`,
  `graph/{writer,queries}.py`, `T15_create_task.cypher`, `tests/**`); no contract-breaking defect
  found, no edits.
- Lead implementer: reviewed the implementation commit against A1–A9, re-stamped the missing
  ablation mock matrix at the implementation commit, ran unit/contract/e2e,
  integration/concurrency against real Neo4j 5.26, lint/mypy/audit, merged `main`, and wrote this
  evidence.

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d44-day-clock` (matches `TASKS.md`) |
| Branch | `feature/d44-day-clock` |
| Contract / base (`main`) | `e6c9f586dea6de7d906d227a4ba474a00a15ec7d`; `git merge --no-edit main` → `Already up to date`; `git merge-base --is-ancestor main HEAD` rc=0 |
| Implementation commit | `0b6ac813ec8cd277e8dba1289c1c644b10bb1937` (`D44: day clock + deterministic daily plans (T15 create_task, day-boundary planner, DZIEN prompt line)`) |
| Evidence commit | this D44-R1 commit (`AUDIT_ANSWERS.md` + 2 external `summary.json` + 4 re-stamped mock summaries) |
| Provider base arm | `benchmarks/results/external/ab-armB-d44-base/summary.json` — commit `e6c9f58` (branch base = `main`), `dirty=false` |
| Provider treatment arm | `benchmarks/results/external/ab-armB-d44/summary.json` — commit `0b6ac81`, `dirty=false` |
| Mock re-stamp | `benchmarks/results/{summary,ablations/summary}.{csv,json}` — stamped `0b6ac81`, `dirty=false` |

---

## A1 — T1 day/phase derivation and rendered `DZIEN` line — PASS

- **Claim:** `day_for(tick) = tick // 20 + 1`; `phase_for(tick)` maps each day's 5-tick windows to
  `rano` (0–4), `poludnie` (5–9), `wieczor` (10–14), `noc` (15–19); `phase_window(tick)` returns the
  absolute inclusive window. The S1 prompt renders `DZIEN <n> | faza=<phase>` as line 2, right after
  `SIM …`, in the mandatory `AGENT` core bucket (never budget-truncated; still rendered when the root
  agent is absent), deterministically and byte-identically.
- **Code:** `src/socius_engine/domain/day_clock.py:36-39` constants,
  `:55-83` `day_for`/`phase_for`/`phase_window`; `src/socius_engine/orchestrator/context_builder.py:125-127`
  (`DZIEN` first core entry), `:180` `SIM` header, `:255-289` `_assemble` keeps core before budgeted
  sections.
- **Tests:**
  - `tests/unit/test_d44_day_clock.py:64` `test_day_for_boundaries` (ticks 0, 4, 5, 19, 20, 39, 40).
  - `tests/unit/test_d44_day_clock.py:69` `test_day_phase_window_table`.
  - `tests/unit/test_context_builder.py:481`
    `test_dzien_line_is_second_header_at_day_phase_boundaries` (all boundaries, repeated build is
    byte-identical + same `prompt_hash`).
  - `tests/unit/test_context_builder.py:492`
    `test_dzien_line_is_mandatory_core_and_survives_tiny_budget` (`budget_tokens=1`, line 2 kept).
  - `tests/unit/test_context_builder.py:553` `test_every_rendered_line_prefix_is_allowlisted`
    (`DZIEN` added to the deliberate allowlist).
  - `tests/unit/test_context_builder.py:88,268` existing sections/missing-root tests updated for the
    new mandatory line.
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/e2e/test_determinism.py \
    tests/unit/test_context_builder.py::test_dzien_line_is_second_header_at_day_phase_boundaries \
    tests/unit/test_context_builder.py::test_dzien_line_is_mandatory_core_and_survives_tiny_budget \
    -o addopts="" -q -p no:cacheprovider
11 passed in 0.06s
```

## A2 — T2 deterministic daily plan template — PASS

- **Claim:** `plan_daily_task(session_seed, day, agent, fixture_refs)` is pure (no provider, wall
  clock, or I/O) and uses `derive_seed(session_seed, day, agent)` → `make_rng` to pick one of
  `talk`/`visit`/`free`. `talk` picks a fixture agent excluding self, `visit` a fixture location,
  titles are `Porozmawiaj z <agent>` / `Odwiedź <location>`; `free`, missing targets, an existing
  `daily:<day>:<agent>:0` key, or `≥2` open planner tasks yield `None`. Task key is
  `daily:<day>:<agent>:0`, assignee is the agent, `created_by='planner'`, priority `5`, and
  `due_tick = day_start + 19`. Seeded `world_init`/`narrator` tasks do not count against the cap.
- **Code:** `src/socius_engine/domain/day_clock.py:86-94` `daily_task_key`, `:98-152`
  fixture-ref normalisation, `:155-183` `DailyPlan`/`params`, `:185-242` `plan_daily_task`,
  `:245-261` `is_open_planner_task`.
- **Tests:**
  - `tests/unit/test_d44_day_clock.py:164` `test_same_seed_is_deterministic_across_calls`.
  - `tests/unit/test_d44_day_clock.py:175` `test_archetypes_and_targets_vary_statistically`
    (12 seeds × 5 days × 3 agents: all three archetypes and ≥2 distinct talk/visit targets).
  - `tests/unit/test_d44_day_clock.py:203` `test_generated_targets_exist_in_fixture_refs_and_titles_match`.
  - `tests/unit/test_d44_day_clock.py:234` `test_free_day_creates_nothing`.
  - `tests/unit/test_d44_day_clock.py:249` `test_cap_of_two_open_planner_tasks_returns_none`.
  - `tests/unit/test_d44_day_clock.py:260` `test_plan_is_none_when_no_solvable_target`,
    `:275` `test_talk_never_targets_self`.
  - `tests/unit/test_d44_day_clock.py:288` `test_existing_day_key_is_idempotent_noop`,
    `:298` `test_seeded_and_world_init_tasks_do_not_count`.
  - `tests/unit/test_d44_day_clock.py:142` `test_planner_works_with_mapping_and_world_fixture_like_object`.
  - Real-fixture cap/free checks in `tests/integration/test_d44_planner.py:371`
    `test_planner_seeded_tasks_do_not_count_and_cap_holds`.
- **Note:** the existing `Q-C` read (`graph/cypher/read/tasks.cypher`) returns `.key/.title/.status/
  .priority/.progress/.due_tick/.location_key` but not `.created_by`; `is_open_planner_task` therefore
  falls back to the `daily:` key prefix when `created_by` is absent, so seeded tasks never count and
  planner tasks always do (the read file is outside A8's allowed scope).
- **Command/output:** included in the `815 passed` unit/contract/e2e run below.

## A3 — T3 `create_task` write path — PASS

- **Claim:** `T15_create_task.cypher` MERGE-creates an `:Entity:Task` keyed by `$task_key` with
  `ON CREATE` A3 fields (`status='open'`, `priority`, `due_tick`, `created_by`, `created_tick=$tick`,
  `version=1`, `visibility='PUBLIC'`, `source`, `confidence`) plus a `MERGE`d `ASSIGNED_TO` edge to
  the assignee (`valid_to_tick=NULL`); it writes no Event/Fact and has no optimistic version guard
  (MERGE-create has no prior node version). It is registered in `TEMPLATE_BY_KIND`, `_params`
  validates every field with typed `TurnRejected` (missing → `E_SCHEMA_MISSING_FIELD`, invalid →
  `E_SCHEMA_TYPE`, unknown assignee → `E_REF_UNKNOWN_AGENT`), never `ParameterMissing`. The LLM
  action schema is unchanged (no `create_task`), and S2 `TASK_CREATION` remains refused.
- **Code:** `src/socius_engine/graph/cypher/write/T15_create_task.cypher:1-17`;
  `src/socius_engine/graph/writer.py:47` registry entry, `:238-241` unknown-assignee refusal,
  `:295-379` `_create_task_params`, `:432-433` `_params` hook; no `create_task` in
  `_VERSION_GUARDED`/`_LEASE_GUARDED`/`_GUARD_BY_KIND` (`:53-86`);
  `src/socius_engine/orchestrator/synthesizer.py:402` still refuses `TASK_CREATION`.
- **Tests:**
  - `tests/unit/test_d44_storage.py:79` `test_t15_template_contract`,
    `:121` `test_t15_template_creates_no_event_or_fact`.
  - `tests/unit/test_d44_storage.py:131` `test_template_and_guard_maps_route_create_task_to_t15`.
  - `tests/unit/test_d44_storage.py:140` `test_create_task_is_not_exposed_in_the_llm_action_schema`.
  - `tests/unit/test_d44_storage.py:151,166,185` param normalisation/defaults and every `$` template
    parameter bound.
  - `tests/unit/test_d44_storage.py:210,219,276,284,295` typed missing/type refusals before any
    transaction touch (including all invalid `task_key`/`assignee`/`title`/`priority`/`due_tick`
    cases).
  - `tests/unit/test_queries.py:21` `test_all_query_files_load` includes `T15_create_task`.
- **Command/output:** included in the `815 passed` run below.

## A4 — `create_task` integration against real Neo4j — PASS

- **Claim:** a `create_task` turn through the real `Writer` creates the Task with the A3 fields and
  the `ASSIGNED_TO` edge, creates no Event/Fact, advances `graph_version` once, leaves consistency
  green (`C01`, `C05`, `C07`, `C08`), re-running the same turn replays and a fresh turn with the same
  key creates no duplicate; invalid params / unknown assignee raise typed `TurnRejected` and write
  nothing.
- **Code:** `T15_create_task.cypher:7-17`, `writer.py:238-241,295-379`.
- **Tests:**
  - `tests/integration/test_d44_planner.py:146`
    `test_t15_create_task_writes_fields_assigned_edge_and_no_event_or_fact`.
  - `tests/integration/test_d44_planner.py:222`
    `test_t15_invalid_params_and_unknown_assignee_are_typed_and_write_nothing`.
- **Command/output (real Neo4j 5.26 via the out-of-repo `/tmp/d41-shim` mapping
  testcontainers to the local loopback container on port 7688; no repo file depends on it):**

```text
$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 \
    .venv/bin/python -m pytest tests/integration tests/concurrency \
    -o addopts="" -q -p no:cacheprovider
121 passed in 14.91s
```

## A5 — T4 day-boundary planner hook — PASS

- **Claim:** `TickEngine.run_tick` runs `_daily_plans` only when `tick % 20 == 0`, before batch
  preparation and the turn loop, iterating `sorted(self.agents)`; all created tasks for the day are
  committed in one engine-initiated `TransactionGatekeeper.commit_turn(..., actions=…)` with
  `turn_namespace='planner'`, `lease_owner='planner-worker'`, `strict_graph_version=True`,
  deterministic decision/context ids, and no provider/wall-clock/RNG beyond `derive_seed`. Non-boundary
  ticks and disabled/missing repo/writer are no-ops; per-agent read/plan failures and commit failures
  are recorded in `planner_errors` and never abort the tick; replay writes nothing new; `graph_version`
  advances by exactly the planner commits (plus existing character commits when enabled).
- **Code:** `src/socius_engine/orchestrator/tick_engine.py:64-65` namespace/owner, `:192-193`
  day-boundary call before the turn loop, `:489-586` `_daily_plans` (sorted loop at `:506`, skip
  `None` plans at `:534-535`, typed/generic failure capture at `:583-586`), `:588-606` fixture refs,
  `:608-626` task read, `:628-636` planner gatekeeper.
- **Tests:**
  - `tests/unit/test_d44_tick.py:268` `test_day_boundary_plans_for_all_agents_in_one_planner_turn`.
  - `:342` `test_cap_and_seeded_tasks_are_respected`, `:378`
    `test_free_archetype_creates_no_action`, `:397` `test_non_boundary_ticks_do_not_call_planner`.
  - `:417` `test_replay_same_boundary_tick_is_idempotent_by_existing_key`, `:459`
    `test_replay_same_boundary_tick_replays_identical_turn_id`.
  - `:491,515,536` disabled/missing-repo/missing-writer no-ops.
  - `:563` `test_planner_failure_is_recorded_and_tick_still_commits` (typed + runtime),
    `:587` `test_open_tasks_read_failure_is_recorded_for_that_agent_only`, `:605`
    legacy read signature fallback, `:631,668` snapshot fixture refs / null+failing snapshot.
  - `tests/integration/test_d44_planner.py:268`
    `test_day_boundary_creates_tasks_and_graph_version_increases_by_planner_commits` (ticks 0/20/40;
    planner commit + 3 character commits = `gv_before + 4`; audit row per planner turn; consistency
    C07/C08 green).
  - `tests/integration/test_d44_planner.py:337`
    `test_planner_disabled_and_non_boundary_ticks_behave_as_before`, `:432`
    `test_replay_same_boundary_tick_writes_nothing_new` (no new graph_version/audit/task/edge),
    `:461` `test_repo_backed_planner_determinism_across_reseeds`.
- **Command/output:** last test above explicitly:

```text
$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest \
    tests/integration/test_d44_planner.py::test_repo_backed_planner_determinism_across_reseeds \
    -o addopts="" -q -p no:cacheprovider
1 passed in 0.42s
```

## A6 — mock re-stamp and recorded provider pair — PASS

### Mock summaries re-stamped at implementation commit `0b6ac81` (`dirty=false`)

- All 30 `benchmarks/results/summary.{csv,json}` rows and all 40
  `benchmarks/results/ablations/summary.{csv,json}` rows carry `commit=0b6ac813…`, `dirty=false`.
- The ablation matrix was regenerated at `0b6ac81` in this session with
  `PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 make bench-ablations`
  (`bench complete 40 runs`, all 40 rows stamped `0b6ac81`, `dirty=false`).
- Diff shown (intended prompt/activation change: `DZIEN` line + planned tasks add prompt tokens and
  the `due_tick` activation wakes assignees):
  - `benchmarks/results/summary.csv` sample old→new:
    `-6d4ac90…,False,graphrag,-,demo,1,50,2.663,55,…,877.1,1142,…` →
    `+0b6ac81…,False,graphrag,-,demo,1,50,2.109,57,…,923.9,1238,…`
    (`active_turns 55→57`, `context_tokens_mean 877.1→923.9`, `context_tokens_max 1142→1238`).
  - `git diff --stat`: `summary.csv 30 lines`, `summary.json 210`, `ablations/summary.csv 40`,
    `ablations/summary.json 249` changed; every one of the 30 matrix and 40 ablation rows differs
    in at least one deterministic column (`active_turns`/`context_tokens_*`), with only `wall_s`
    plus the intended prompt/task effects otherwise.

### Fresh recorded provider pair (80 ticks, seed 42, `deepseek-flash`, `--capture-rejections`, clean)

Both arms: `provider=deepseek`, `model=deepseek-flash`, resolved `DeepSeek-V4.1-Flash`, endpoint
`https://api.deepseek.com`, `ticks_completed=80`, `capture_rejections=true`, `dirty=false`. Base arm
`ab-armB-d44-base` at `e6c9f58` (branch base = `main`), treatment arm `ab-armB-d44` at `0b6ac81`
(implementation commit). Traces stay gitignored; only the two `summary.json` files are committed.

| Metric | Base `e6c9f58` | Treatment `0b6ac81` |
|---|---:|---:|
| turns | 25 | 32 |
| non-`WAIT` turns (`turns - actions.WAIT`) | 16 | 25 |
| degraded | 6 | 1 |
| attempts | 32 | 43 |
| multi-attempt turns | 7 (0.28) | 10 (0.3125) |
| action counts (`actions`) | `BEGIN_TASK 2, COMPLETE_TASK 2, INTERACT_WITH 1, SPEAK_TO 11, WAIT 9` | `BEGIN_TASK 9, COMPLETE_TASK 4, INTERACT_WITH 1, SPEAK_TO 11, WAIT 7` |
| task actions committed in trace | `BEGIN_TASK 2, COMPLETE_TASK 0` (the 2 base `COMPLETE_TASK` turns were degraded) | `BEGIN_TASK 9, COMPLETE_TASK 4` (3 `SUCCESS` on daily tasks, 1 `FAILED` on `daily:3:kael:0`) |
| completion claims (`completed_tasks` / `claims_completed_tasks`) | 2 | 4 |
| verified fixture task closures / effects | `0` closures, `1/5` verified effect changes | `1` closure (`t_seed_debt`, settled), `3/5` verified effect changes |
| `verified_task_failures` | 0 | 0 |

- Treatment trace shows planner-created daily tasks being claimed and closed (`daily:1:marta:0`
  completed at tick 16, `daily:2:marta:0` at 33, `daily:2:kael:0` at 44, `daily:3:kael:0` failed at
  59; `daily:4:kael:0`/`daily:3:barris:0` claimed at 62/66). The harness's pure `outcome` replay
  starts from fixture-only task descriptors, so it labels those planner keys `unknown_task` in
  `rejected_task_claims`; this is a descriptor limitation, not an engine refusal (trace reports
  `degraded=false` and committed commands for those turns).
- **Caveats:** single seed (`42`), single provider/model alias (`deepseek-flash` /
  `DeepSeek-V4.1-Flash`, provider-side alias/model behaviour can change; the two arms' reported
  `capabilities.json_object` also differed `false`→`true`) — **not** a distribution claim. Base and
  treatment diverged behaviourally and the treatment produced more active turns/task actions;
  the deterministic unit + real-Neo4j integration tests above establish the mechanism, not this
  pair's sample sizes.

## A7 — T5 no regression — PASS

- **Commands/output (worktree; `git merge main` → `Already up to date`):**

```text
$ .venv/bin/ruff check . && .venv/bin/ruff format --check .
All checks passed!
201 files already formatted

$ MYPY_CACHE_DIR=/tmp/d44-mypy .venv/bin/mypy --strict \
    src/socius_engine/domain src/socius_engine/graph \
    src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 50 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
815 passed in 3.21s

$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 \
    .venv/bin/python -m pytest tests/integration tests/concurrency \
    -o addopts="" -q -p no:cacheprovider
121 passed in 14.91s

$ make audit    # worktree at implementation commit + re-stamped artefacts
audit: 0 fail, 1 warn, 6 info
WARN thesis DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO budget/cli/compose/stub (6 info)

$ UV_CACHE_DIR=/tmp/uvcache-main-audit-d44 make audit   # from main root, for comparison
audit: 0 fail, 0 warn, 8 info
INFO bench stamped 6d4ac90…; only docs/artefacts changed since benchmarks/results/{summary,ablations/summary}.csv
```

- The single worktree `WARN` is the documented fresh-checkout DOCX mtime artefact (TD-010); the same
  auditor on `main` reports `0 fail, 0 warn, 8 info`, confirming no repo finding. After this evidence
  commit, the worktree audit reports `0 fail, 1 warn (DOCX artefact), 8 info`, with both bench rows
  `stamped 0b6ac81…; only docs/artefacts changed since` (only docs/evidence/artefacts changed after
  the implementation commit).
- Count note: unit/contract/e2e is `815 passed` (was `680` before this gate: +135 new D44 tests/
  params); integration/concurrency is `121 passed` (was `112`: +9 new D44 integration tests).

## A8 — Scope boundary — PASS

- **Implementation commit `0b6ac81` changed exactly:**
  - `src/socius_engine/domain/day_clock.py` (new)
  - `src/socius_engine/graph/cypher/write/T15_create_task.cypher` (new)
  - `src/socius_engine/graph/writer.py`
  - `src/socius_engine/orchestrator/context_builder.py`
  - `src/socius_engine/orchestrator/tick_engine.py`
  - `tests/unit/test_d44_day_clock.py`, `tests/unit/test_d44_storage.py`,
    `tests/unit/test_d44_tick.py` (new), `tests/unit/test_context_builder.py`,
    `tests/unit/test_queries.py`, `tests/integration/test_d44_planner.py` (new)
- **Evidence commit (this commit) adds only:**
  - `benchmarks/results/{summary,ablations/summary}.{csv,json}` (mock re-stamp)
  - `benchmarks/results/external/ab-armB-d44-base/summary.json` and
    `benchmarks/results/external/ab-armB-d44/summary.json`
  - `docs/engineering/AUDIT_ANSWERS.md`
- **Untouched:** no `automation/**`, `world/**`, `benchmarks/harness/**`, `migrations/**`,
  `docs/engineering/TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`,
  thesis/DOCX, dependency/config/CI change; no second worktree; no merge/push of `main`; gitignored
  `benchmarks/results/external/ab-armB-d44*/trace.jsonl` not committed.

## A9 — Determinism — PASS

- **Claim:** the no-op tick loop is deterministic (`tests/e2e/test_determinism.py`), the
  repo-backed planner produces identical digests and Task rows across reseeded runs, and context
  re-render is byte-identical with the `DZIEN` line.
- **Tests:**
  - `tests/e2e/test_determinism.py:30` `test_noop_loop_deterministic`,
    `:34` `test_different_seed_differs`, `:38` `test_trace_is_valid_jsonl_with_ten_ticks`.
  - `tests/integration/test_d44_planner.py:461`
    `test_repo_backed_planner_determinism_across_reseeds` (two reseeded runs: equal
    `deterministic_digest()`, equal task rows, keys `daily:1:barris:0`/`daily:1:marta:0`).
  - `tests/unit/test_context_builder.py:481` repeated build asserts identical `text` and
    `prompt_hash`; `tests/unit/test_context_builder.py:83` `test_render_is_deterministic`.
- **Command/output:** targeted run shown in A1 (`11 passed in 0.06s`) and A5
  (`1 passed in 0.42s`); full `815 passed` and `121 passed` runs above.

## Open questions

None.

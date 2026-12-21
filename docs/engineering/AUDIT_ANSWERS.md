Gate: D47
Round: D47-R2
Status: READY_FOR_AUDIT

# D47-R2 — narrator-authored plans, D11/D15 riders, CI cost hygiene

Implementer handoff for D47 in worktree `.worktrees/d47-narrator-plans`, branch
`feature/d47-narrator-plans`.

R2 resolves both R1 blockers per the architect triage in `TASKS.md` (`D47-R1 triage — BLOCKED
resolved by architect`):

- **B1 (policy) — D11 wording sites.** The architect applied the README/thesis wording patch and
  rebuilt the DOCX on `main` at `3591f08`; it is merged into this branch at `1ef47b1`. A5 below
  verifies every N3 site, including the concatenated retired-phrase grep pin. The implementer did
  not edit `README.md`, `docs/thesis/**` or the DOCX.
- **B2 (external) — recorded `--s2` provider pair.** Both committed summaries now exist:
  `benchmarks/results/external/ab-armB-d47-base/summary.json` (base `f063a15`, produced by the
  architect outside the role sandbox) and
  `benchmarks/results/external/ab-armB-d47/summary.json` (treatment at this gate tip `768ae64`,
  run in this session). Both are 80/80 ticks, seed 42, `deepseek-flash`,
  `DeepSeek-V4.1-Flash`, `--s2 --capture-rejections`, `dirty=false`, `reset_verified=true`.

No code, test, harness, workflow or benchmark-stamp change was needed in R2; the code is identical
to the R1 implementation commit `6c26b1190d3da20209e8f25eb287d8f8153e1ecd`. The mock benchmark stamp
remains `6c26b1190d3da20209e8f25eb287d8f8153e1ecd` (`16c7277`; no prompt content moved).

**Commits on this branch:**

- `6c26b11` — `D47: narrator TASK_CREATION, S2 barrier commits, CI on-demand, metrics aggregation,
  D11 wording (partial)` (implementation).
- `16c7277` — `D47: re-stamp mock benchmark summaries at 6c26b11`.
- `1ef47b1` — merge `main` (includes architect `3591f08` B1 wording + DOCX).
- `768ae64` — architect triage header in this file (treatment commit; code identical to `6c26b11`).
- R2 evidence commit — this file plus
  `benchmarks/results/external/ab-armB-d47-base/summary.json` and
  `benchmarks/results/external/ab-armB-d47/summary.json`.

**Subagents used:** R1 dispatched `impl-tooling` (CI on-demand/concurrency and `ab_external.py`
degraded-code aggregation + test) and `impl-docs` (D11 wording in `src/__init__.py` and architecture
parts 2/3/4; the sandbox blocked README/thesis and returned exact patches instead), both with
`agentScope="both"`, `confirmProjectAgents=false`. R2 used no subagents: the lead verified the
architect-applied wording, ran the treatment arm, and ran the suites/lint/mypy/audit.

---

## A1 — T1 payload validation + mapping (N1/N6) — PASS

- **Claim:** `System2Proposal(kind="TASK_CREATION")` validates
  `payload={"title","assignee","priority","due_tick"}` with typed refusals; maps to
  `ValidatedAction(kind="create_task", params={task_key, assignee, title, priority, due_tick,
  created_by:"narrator", source:"system"})` with key `narrator:<tick>:<assignee>`; `created_by`
  is always `"narrator"`; `GLOBAL_EVENT` remains a typed `E_UNSUPPORTED_KIND` and is no longer
  advertised in `S2_CONTRACT_HINT`.
- **Code:** `src/socius_engine/orchestrator/synthesizer.py:50-61` (`S2_CONTRACT_HINT`),
  `:510-566` (`_task_creation_params`), `:569-596` (`validated_actions_for`);
  `src/socius_engine/domain/errors.py:86` (`E_TASK_CAP_EXCEEDED`).
- **Tests:** `tests/unit/test_d47_narrator_plans.py:97`
  `test_task_creation_maps_to_create_task_with_exact_params`, `:118`
  `test_task_creation_accepts_agent_handle_and_normalises_to_key`, `:128`
  `test_missing_or_none_task_creation_field_is_refused`, `:141`
  `test_invalid_task_title_is_refused_typed`, `:157`
  `test_invalid_assignee_type_is_refused_typed`, `:166`
  `test_unknown_or_non_agent_assignee_is_refused_typed`, `:174`
  `test_missing_context_treats_assignee_as_unknown`, `:181`
  `test_invalid_priority_is_refused_typed`, `:201`
  `test_due_tick_must_be_in_bounded_horizon`, `:217`
  `test_global_event_stays_refused_and_hint_is_truthful`;
  `tests/unit/test_rejection_diagnostics.py:250-271`
  `test_s2_contract_hint_lists_required_fields_and_forbids_puppeteering` (deliberately updated
  for N6).
- **Command/output:** full unit/contract/e2e run `963 passed in 3.45s` (see A8).

## A2 — T1 cap (narrator ≤1, planner ≤2 unaffected) + `tasks.cypher` `created_by` — PASS

- **Claim:** at most one open narrator-authored task per agent is allowed; the S2 validator
  counts it from the agent's open tasks read from the repository (a read failure refuses with
  `E_COMMIT_REJECTED`, never a silent cap bypass); `tasks.cypher` returns `created_by` and both
  `is_open_planner_task` and `is_open_narrator_task` use the stored value (planner cap still 2
  and ignores narrator tasks).
- **Code:** `src/socius_engine/domain/day_clock.py:46-49,259-282`
  (`NARRATOR_CREATED_BY`, `NARRATOR_MAX_OPEN`, stored-`created_by` helpers);
  `src/socius_engine/graph/cypher/read/tasks.cypher:4` (adds `.created_by`);
  `src/socius_engine/orchestrator/synthesizer.py:268-276,309-335,554-556`.
- **Tests:** `tests/unit/test_d47_narrator_plans.py:228`
  `test_open_narrator_task_counts_against_the_cap`, `:249`
  `test_non_open_planner_seeded_or_terminal_tasks_do_not_count`, `:258`
  `test_cap_uses_stored_created_by_not_the_key_prefix`, `:268`
  `test_tasks_cypher_returns_created_by`, `:345`
  `test_run_refuses_task_creation_when_assignee_has_open_narrator_task`, `:356`
  `test_task_read_failure_is_a_typed_refusal_not_a_cap_bypass`;
  `tests/integration/test_d47_narrator_plans.py:162`
  `test_narrator_cap_is_one_open_task_per_agent_and_second_is_refused`, `:201`
  `test_planner_cap_is_unaffected_by_an_open_narrator_task`.
- **Command/output:** integration run `138 passed in 15.90s` (see A8).

## A3 — T1 integration (real Neo4j) + truthful hint — PASS

- **Claim:** through the real gatekeeper/Writer at the barrier, `TASK_CREATION` creates a real
  `Task` node with `created_by='narrator'`, `ASSIGNED_TO` edge to the assignee, exact params and
  key `narrator:<tick>:<assignee>`, **no new Event/Fact**, and replay/idempotency intact; the
  hint advertises only `REFLECTION|RELATIONSHIP_DELTA|TASK_CREATION`.
- **Code:** `src/socius_engine/orchestrator/synthesizer.py:50-61,558-566,587-596`;
  existing write path `src/socius_engine/graph/cypher/write/T15_create_task.cypher`;
  `src/socius_engine/orchestrator/tick_engine.py:228-233,430-445`.
- **Tests:** `tests/integration/test_d47_narrator_plans.py:104`
  `test_narrator_task_creation_writes_task_assigned_edge_and_no_event_or_fact`;
  `tests/unit/test_d47_narrator_plans.py:217`
  `test_global_event_stays_refused_and_hint_is_truthful`.
- **Command/output:**

```text
$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 \
    .venv/bin/python -m pytest tests/integration/test_d47_narrator_plans.py \
    tests/integration/test_d34_s2_reflection.py -o addopts="" -q -p no:cacheprovider
```

Both files are included in the full integration run in A8 (`138 passed in 15.90s`); the
real-Neo4j test asserts the `Task` node, `ASSIGNED_TO` edge, no Event/Fact, cap refusals and
planner-cap independence.

## A4 — T2 barrier commit (order, skips, rewritten test, planner race) — PASS

- **Claim:** `MemorySynthesizer.run` only infers/validates and stages proposal→actions→decision
  identity; `TickEngine.run_tick` commits the staged action first at the tick barrier (before the
  day planner and the turn loop) with `strict_graph_version=False` and unchanged
  `s2`/`s2-worker`; an absent or unfinished stage increments `synthesizer.barrier_skipped` which
  is folded into `TickReport.system2_skipped`, and a failure is recorded without aborting the
  tick. The old post-hoc S2 commit test is rewritten to the barrier ordering (not deleted); an
  S1 turn in the same tick keeps its strict guard green; the planner's strict commit no longer
  races a staged/trailing S2 write.
- **Code:** `src/socius_engine/orchestrator/synthesizer.py:118-125,215-307,337-403`;
  `src/socius_engine/orchestrator/tick_engine.py:228-233,390-401,430-445`.
- **Tests:** `tests/integration/test_d34_s2_reflection.py:194`
  `test_s2_commit_happens_at_the_next_tick_barrier_before_the_s1_turn` (rewritten);
  `:107` `test_s2_reflection_commits_with_distinct_identity_and_replays`;
  `tests/integration/test_d47_narrator_plans.py:245`
  `test_staged_s2_commits_before_the_strict_planner_commit`;
  `tests/unit/test_d47_narrator_plans.py:386`
  `test_barrier_commits_before_the_turn_and_counts_skips`, `:437`
  `test_unfinished_s2_is_skipped_at_the_barrier_and_committed_later`;
  `tests/unit/test_d34_s2_reflection.py` updated replay/commit tests.
- **Command/output:** full integration+concurrency `138 passed in 15.90s`, unit `963 passed`.

## A5 — T3 D11 wording sites (architect-applied + verified) — PASS

- **Claim:** every N3 claim site now uses the contract language: the orchestrator is deterministic
  given world state, events and seed; agent decisions are sampled; a run is reproducible from the
  recorded decision log; byte-identical replay/mock only. No retired
  "deterministic simulation/agents/multi-agent" or "same seed ⇒ same run" phrasing remains at the
  listed sites. No behaviour change.
- **Applied by the architect on `main` (`3591f08`, merged at `1ef47b1`)**, per the N3 split:
  - `README.md:3-7` (lead paragraph now "Headless multi-agent orchestration core … deterministic
    orchestrator … sampled agent decisions … recorded decision log") and `:18-22` (core-library
    bullet with the same contract language).
  - `docs/thesis/ch3.md:19` ("orkiestrator jest deterministyczny przy ustalonym stanie świata,
    zdarzeniach i ziarnie … decyzje agentów są próbkowane … odtwarzalny z zapisanego dziennika
    decyzji … wierne bajtowo … wyłącznie profil replay/mock") and `:63` (determinism no longer
    attributed to model output; same contract wording).
  - `docs/thesis/ch5.md:31` (API determinism claim replaced with state+events+seed orchestrator
    determinism, sampled decisions and decision-log reproducibility).
  - DOCX rebuilt by the architect from the edited `.md` sources with `tools/pages_to_docx.py`
    (`3591f08`); implementer edited neither the DOCX nor the thesis markdown.
- **Applied by the implementer in `6c26b11`** (R1):
  - `docs/engineering/architecture/part2-orchestrator.md:267,593`
  - `docs/engineering/architecture/part3-inference-ft.md:418,517`
  - `docs/engineering/architecture/part4-sim-eval.md:160`
  - `src/socius_engine/__init__.py:1-5`
- **Verification:** per-site line dump plus concatenated retired-phrase grep pin over all nine
  paths (`README.md`, `docs/thesis/ch3.md`, `docs/thesis/ch5.md`, the three architecture parts,
  and `src/socius_engine/__init__.py`) returned no retired hits: `GREP_PIN_OK`.

## A6 — T4 CI cost-hygiene rider — PASS

- **Claim:** `.github/workflows/ci.yml` triggers on `workflow_dispatch` only, has workflow-level
  concurrency `group: ci-${{ github.ref }}` / `cancel-in-progress: true`, and keeps all jobs
  including the 3-OS `workflow-scripts` matrix unchanged. `WORKFLOW.md` records the architect's
  one-dispatch-per-merge rule (landed in opening commit `7ab33b4`).
- **Code:** `.github/workflows/ci.yml:3-8`; `docs/engineering/WORKFLOW.md:429-439`.
- **Command/output:** `git diff main...HEAD -- .github/workflows/ci.yml` shows only the trigger
  and concurrency changes; no job matrix edits. `.github/workflows/ci.yml:3-8` reads:
  `on: workflow_dispatch:`, `concurrency: group: ci-${{ github.ref }}`,
  `cancel-in-progress: true`.

## A7 — T5 provider pair + `metrics.errors` fix — PASS

- **Metrics aggregation fix:** summary metric blocks merge turn-level degraded reasons (e.g.
  `E_STALE_SNAPSHOT`, absent from `rejected_attempts`) into `metrics.errors`, using
  `max(existing, degraded_count)` per code so a code present in both views is not double counted.
  Implemented in `benchmarks/harness/ab_external.py:127-140` and used by `_run` (`:384`),
  `_recompute_arm_metrics` (`:468`) and arm-A assembly (`:911`). Test:
  `tests/unit/test_ab_external.py:95`
  `test_summary_metrics_merges_degraded_reasons_without_double_counting`.
- **Recorded provider pair (both committed below):**

```text
base:      benchmarks/results/external/ab-armB-d47-base/summary.json
           commit f063a15a87cb6aaaa0c42f6a273676ba76b5996f  dirty=false  80/80 ticks
treatment: benchmarks/results/external/ab-armB-d47/summary.json
           commit 768ae64e5fb33f5660e165af20c17ace6b190559  dirty=false  80/80 ticks
both:      seed 42, model deepseek-flash -> DeepSeek-V4.1-Flash, --s2 --capture-rejections,
           reset_verified=true; treatment code identical to implementation 6c26b11
```

| Metric | `B_d47_base` (`f063a15`) | `B_d47` (`768ae64`) |
|---|---|---|
| ticks / wall_s | 80/80, 1056.88 | 80/80, 693.42 |
| turns | 65 | 75 |
| degraded | 5 | 2 |
| multi-attempt turns | 26 | 19 |
| attempts | 97 | 97 |
| `system2_calls` | 8 | 8 |
| `system2_committed` | 0 | 0 |
| `system2_rejected` | 8 | 8 |
| S2 rejection reasons | `E_EVIDENCE_UNRESOLVED:5`, `E_REF_UNKNOWN_AGENT:2`, `InferenceClientError:1` | `E_EVIDENCE_UNRESOLVED:6`, `E_REF_UNKNOWN_AGENT:2` |
| narrator `create_task` tasks created | 0 | 0 |
| `E_STALE_SNAPSHOT` in `metrics.errors` | 1 | 1 |
| S2-vs-turn staleness | 0 | 0 |

- **`E_STALE_SNAPSHOT` / narrator-task reading (honest):** the treatment's single
  `E_STALE_SNAPSHOT` is at tick 20 in S1 agent `barris` (attempt 1 `E_TRUNCATED`, attempt 2
  `E_STALE_SNAPSHOT`); that tick has `system2_committed=0`, and the treatment run committed zero
  S2 actions overall (`system2_committed=0` at tick 79, `system2_committed` deltas empty), so
  **S2-vs-turn staleness is 0 as targeted**. Likewise, all 8 treatment S2 proposals were rejected,
  so no S2 `create_task` and no `narrator:<tick>:<assignee>` task were created in this provider
  sample (the Neo4j `created_by='narrator'` node is the fixture seed `t_seed_roof`; S2 task
  creation/cap/barrier behaviour is covered deterministically by the A1–A4 tests).
- **Caveat:** single seed (42), single provider alias (`DeepSeek-V4.1-Flash`), one sample; the
  treatment's lower degraded/multi counts are directional, not statistical claims, and the
  provider sample did not exercise a successfully committed S2 `TASK_CREATION`.
- **Command/output:** treatment run:

```text
$ NEO4J_DATABASE=neo4j .venv/bin/python benchmarks/harness/ab_external.py \
    --arm B_d47 --ticks 80 --seed 42 --s2 --capture-rejections \
    --out benchmarks/results/external/ab-armB-d47
attempt 1 rc=0  TREATMENT_OK
treatment: B_d47 768ae64e5fb33f5660e165af20c17ace6b190559 dirty= False ticks= 80
model_resolved= {'id': 'deepseek-flash', 'name': 'DeepSeek-V4.1-Flash', 'owned_by': 'deepseek'}
```

## A8 — no regression — PASS

- **Lint/format:** `.venv/bin/ruff check .` → `All checks passed!`;
  `.venv/bin/ruff format --check .` → `214 files already formatted`.
- **Typed check:** `MYPY_CACHE_DIR=/tmp/d47-r2-mypy .venv/bin/mypy --strict
  src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator
  src/socius_engine/inference` → `Success: no issues found in 50 source files`.
- **Unit/contract/e2e:** `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest
  tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` →
  `963 passed in 3.45s` (913 before gate; +50 new/updated tests).
- **Integration/concurrency (real Neo4j 5.26, port 7688):**
  `PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest
  tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider` →
  `138 passed in 15.90s`. (A first invocation hit a leftover `ambient:42` node in the shared test
  container; after the fixture cleanup confirmed 0 nodes, the clean rerun above passed 138.)
  Note: the D46-introduced `tests/integration/test_d39_character.py:88-91` deterministic
  `uuid5` fixture fix from R1 remains in place; production code unchanged, TD-035 still open.
- **Mock re-stamp:** unchanged from R1 — `socius bench` (30 runs) + ablations (40 runs) at
  `6c26b11`, `dirty=False`, stamp `6c26b1190d3da20209e8f25eb287d8f8153e1ecd`, committed in
  `16c7277`; no prompt content moved (D47 S2/S1 prompt edits stayed within R1 code; R2 is
  docs/evidence only).
- **`make audit` (worktree):** `audit: 0 fail, 0 warn, 8 info`; both bench rows `INFO bench
  stamped 6c26b11...; only docs/artefacts changed since`. The DOCX warning is gone because the
  architect rebuilt it on `main` (`3591f08`) and the branch merged `main`.

## A9 — scope boundary — PASS

Changed paths vs `main` (`git diff --name-status main...HEAD`), plus the two new summaries and
this evidence file in the R2 commit:

- `.github/workflows/ci.yml`
- `benchmarks/harness/ab_external.py` (aggregation only)
- `benchmarks/results/{summary,ablations/summary}.{csv,json}` (R1 mock re-stamp `16c7277`)
- `benchmarks/results/external/ab-armB-d47-base/summary.json`,
  `benchmarks/results/external/ab-armB-d47/summary.json` (new)
- `docs/engineering/architecture/{part2-orchestrator,part3-inference-ft,part4-sim-eval}.md`
- `docs/engineering/AUDIT_ANSWERS.md`
- `src/socius_engine/__init__.py`
- `src/socius_engine/domain/{day_clock,errors}.py`
- `src/socius_engine/graph/cypher/read/tasks.cypher`
- `src/socius_engine/orchestrator/{synthesizer,tick_engine}.py`
- `tests/**` (unit/contract/integration updates + new `test_d47_*`).

Boundary notes:

- Architect-applied `README.md`, `docs/thesis/ch3.md`, `docs/thesis/ch5.md` and the rebuilt DOCX
  live on `main` (`3591f08`, merged at `1ef47b1`), per the N3 split; the implementer did not edit
  them or `docs/engineering/WORKFLOW.md` (architect edit in opening commit `7ab33b4`).
- No `automation/**`, `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `world/**`,
  `benchmarks/evidence/**` or `benchmarks/results/external/ab-summary.json` edit.
- `domain/day_clock.py` is not enumerated in A9's original path list, but T1 explicitly requires
  extending `is_open_planner_task` and adding the narrator cap helper beside it; the edit is
  limited to those helpers/constants (as noted in R1).

## A10 — determinism (S2 turn identity, digest exclusion, replay) — PASS

- S2 turn identity/lease unchanged (`session:s2:<tick>:<agent>`, `s2-worker`) and the barrier
  commit uses `strict_graph_version=False` (`synthesizer.py:372-379`); replay of the same S2 turn
  is still a no-op counted in `replayed`, and the reflection Event is written once
  (`tests/integration/test_d34_s2_reflection.py:107`).
- `system2_*` counters (including the new barrier skips folded into `system2_skipped`) remain
  excluded from `TickReport.deterministic_digest()`; the digest timing test still passes with one
  session committing at the next barrier and one held/later
  (`tests/unit/test_d34_s2_reflection.py::test_digest_is_independent_of_s2_task_completion_timing`,
  `:343`).
- Unit replay/refusal accounting updated and green in
  `tests/unit/test_d34_s2_reflection.py` and `tests/unit/test_d38_s2.py`.

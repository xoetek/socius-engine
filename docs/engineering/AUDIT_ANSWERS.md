Gate: D47
Round: D47-R1
Status: BLOCKED_RESOLVED_BY_ARCHITECT — both R1 blockers triaged in `TASKS.md` (D47-R1 triage) and
resolved: **B1** README/thesis D11 wording applied by the architect (commit `3591f08` on main, merged
here at `1ef47b1`; DOCX rebuilt) — verify against A5; **B2** `--s2` provider pair: architect ran the
base arm `B_d47_base` at `f063a15` (80/80 ticks, `dirty=false`, turns 65, degraded 5, `E_STALE_SNAPSHOT`
1, wall 1057 s) — the partial/trace lives at `/private/tmp/d47-base-r2/benchmarks/results/external/ab-armB-d47-base/`;
re-run the pair (retry on proxy SSL/502 up to 3x; not a code failure), commit both summaries under
`benchmarks/results/external/ab-armB-d47-base/` and `ab-armB-d47/`, rewrite this file to READY_FOR_AUDIT.

# D47-R1 — narrator-authored plans, D11/D15 riders, CI cost hygiene

Implementer handoff for D47 in worktree `.worktrees/d47-narrator-plans`, branch
`feature/d47-narrator-plans`.

R1 is **BLOCKED** on two items, one policy and one external/environment; all code, tests, lint,
typecheck, mock re-stamp, CI and metrics-aggregation work is committed and green:

1. **Policy blocker — D47-T3/N3 wording sites in `README.md` and `docs/thesis/**`.** The gate
   contract (N3, A9) explicitly assigns `README.md:3,16`, `docs/thesis/ch3.md:19,63` and
   `docs/thesis/ch5.md:31` to the implementer, but `.pi/local-sandbox.json` still has
   `denyWrite` entries `README.md` and `docs/thesis`, and the D47 header has only
   `ImplementerWrite: benchmarks/results`. Both the lead and the `impl-docs` subagent were
   refused (`local-sandbox: write blocked ... denied by denyWrite`). Exact patches are supplied
   in the BLOCKED section below. The three in-scope engineering/doc/code sites
   (`part2-orchestrator.md:267,593`, `part3-inference-ft.md:418,517`,
   `part4-sim-eval.md:160`, `src/socius_engine/__init__.py:1`) are applied and tested.
2. **External/environment blocker — recorded `--s2` provider pair (N5/A7).** Two attempts at the
   base arm on a clean checkout of `f063a15` both aborted inside the provider stream with
   `ssl.SSLError: [SSL] record layer failure (_ssl.c:2590)` after 68 and 54 recorded ticks
   respectively (not a code failure; the proxy resolves `api.deepseek.com`, direct DNS is
   unavailable in the sandbox). The treatment arm was not started because the base pair is
   incomplete; no provider `summary.json` is committed yet. The exact commands/outputs are in
   the BLOCKED section.

The approval queue request could not be written either: `approvals.mjs request ...` fails with
`EPERM: operation not permitted, open .../.runtime/approvals/D47.jsonl` (the queue lives in
main's gitignored `.runtime`, outside the worktree allowWrite). Please add
`README.md, docs/thesis/ch3.md, docs/thesis/ch5.md` to `ImplementerWrite` (or grant write), and
answer/requeue the provider rerun if the proxy stabilises.

**Commits on this branch (base `d173c8e`, which contains the D47 opening commits on top of
`f063a15`):**

- `6c26b1190d3da20209e8f25eb287d8f8153e1ecd` — `D47: narrator TASK_CREATION, S2 barrier commits,
  CI on-demand, metrics aggregation, D11 wording (partial)` (implementation commit).
- `16c7277` — `D47: re-stamp mock benchmark summaries at 6c26b11`.

**Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`):** `impl-tooling`
(CI workflow on-demand + concurrency, `ab_external.py` degraded-code aggregation + test),
`impl-docs` (D11 wording in `src/__init__.py` and architecture parts 2/3/4; blocked by the
sandbox on README/thesis and returned exact patches, applied nowhere). All other edits and all
test/benchmark runs were done by the lead.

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
  `test_unknown_or_non_agent_assignee_is_refused_typed`, `:181`
  `test_invalid_priority_is_refused_typed`, `:201`
  `test_due_tick_must_be_in_bounded_horizon`, `:217`
  `test_global_event_stays_refused_and_hint_is_truthful`;
  `tests/unit/test_rejection_diagnostics.py:250-271`
  `test_s2_contract_hint_lists_required_fields_and_forbids_puppeteering` (deliberately updated
  for N6).
- **Command/output:** full unit/contract/e2e run `963 passed in 3.46s` (see A8).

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
- **Command/output:** integration run `138 passed in 15.37s` (see A8).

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
6 passed in 0.61s
```

## A4 — T2 barrier commit (order, skips, rewritten test, planner race) — PASS

- **Claim:** `MemorySynthesizer.run` only infers/validates and stages
  proposal→actions→decision identity; `TickEngine.run_tick` commits the staged action first at
  the tick barrier (before OBSERVE/planner/turn loop) with `strict_graph_version=False` and
  unchanged `s2`/`s2-worker`; an absent or unfinished stage increments
  `synthesizer.barrier_skipped` which is folded into `TickReport.system2_skipped`, and a failure
  is recorded without aborting the tick. The old post-hoc S2 commit test is rewritten to the
  barrier ordering (not deleted); an S1 turn in the same tick keeps its strict guard green; the
  planner's strict commit no longer races a staged/trailing S2 write.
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
- **Command/output:** same integration command as A3 (`6 passed`), full integration+concurrency
  `138 passed in 15.37s`, unit `963 passed`.

## A5 — T3 D11 wording sites — BLOCKED (partial)

- **Applied and verified (contract language: orchestrator deterministic given state+events+seed,
  agents sampled, run reproducible from recorded decision log, byte-identical replay only
  replay/mock profile):**
  - `docs/engineering/architecture/part2-orchestrator.md:267,593`
  - `docs/engineering/architecture/part3-inference-ft.md:418,517`
  - `docs/engineering/architecture/part4-sim-eval.md:160`
  - `src/socius_engine/__init__.py:1-5`
- **Blocked (sandbox `denyWrite`):** `README.md:3,16`, `docs/thesis/ch3.md:19,63`,
  `docs/thesis/ch5.md:31`. Exact intended edits:

```diff
--- a/README.md
+++ b/README.md
@@ -1,8 +1,10 @@
 # socius-engine

-Headless, deterministic multi-agent orchestration core built on a graph database as the
-**single source of truth** (SSoT), with topology- and visibility-scoped **GraphRAG** context
-injection and a **hybrid (System 1 / System 2)** inference split.
+Headless multi-agent orchestration core built on a graph database as the
+**single source of truth** (SSoT), with a deterministic orchestrator (given world state, events
+and seed) and sampled agent decisions (a run is reproducible from its recorded decision log),
+topology- and visibility-scoped **GraphRAG** context injection and a **hybrid (System 1 /
+System 2)** inference split.
@@ -13,7 +15,9 @@
 ## What this is (and is not)

-- **Core library** (`socius_engine`): implemented — deterministic orchestrator skeleton, graph
+- **Core library** (`socius_engine`): implemented — orchestrator skeleton (deterministic given
+  world state, events and seed; agent decisions sampled; a run is reproducible from its recorded
+  decision log; byte-identical replay only in the replay/mock profile), graph
   repository, GraphRAG retrieval, domain contracts, validators, gatekeeper, executor,
--- a/docs/thesis/ch3.md
+++ b/docs/thesis/ch3.md
@@ -16,7 +16,7 @@
 - **jeden zapisujący** — wyłącznie brama transakcyjna rdzenia wykonuje operacje mutujące w grafie; model językowy formułuje wyłącznie propozycję, która nie ma dostępu do sterownika bazy;
-- **determinizm w miejscach krytycznych** — kolejność agentów, kolejność zapisów, ziarna losowania i temperatura modelu są ustalone, dzięki czemu przebieg można odtworzyć;
+- **determinizm w miejscach krytycznych** — orkiestrator jest deterministyczny przy ustalonym stanie świata, zdarzeniach i ziarnie (kolejność agentów, kolejność zapisów, ziarna losowania), natomiast decyzje agentów są próbkowane przez model; przebieg jest odtwarzalny z zapisanego dziennika decyzji, a wierne bajtowo odtworzenie gwarantuje wyłącznie profil replay/mock;
@@ -60,7 +60,7 @@
-Warstwa wnioskowania została zaprojektowana jako niezależna od dostawcy modelu. Wybór między modelem lokalnym a API należy do integratora i jest wyłącznie kwestią konfiguracji: oba warianty korzystają z tego samego kontraktu, a różnią się konsekwencjami w zakresie opóźnienia, determinizmu, prywatności i kosztu. ...
+Warstwa wnioskowania została zaprojektowana jako niezależna od dostawcy modelu. Wybór między modelem lokalnym a API należy do integratora i jest wyłącznie kwestią konfiguracji: oba warianty korzystają z tego samego kontraktu, a różnią się konsekwencjami w zakresie opóźnienia, prywatności i kosztu. Determinizm nie dotyczy przy tym wyjścia modelu: orkiestrator jest deterministyczny przy ustalonym stanie świata, zdarzeniach i ziarnie, decyzje agentów są próbkowane, a przebieg jest odtwarzalny z zapisanego dziennika decyzji (wierność bajtowa wyłącznie w profilu replay/mock). ...
--- a/docs/thesis/ch5.md
+++ b/docs/thesis/ch5.md
@@ -28,7 +28,7 @@
-Podobnie tryb API nie został objęty pomiarami porównawczymi: jego opóźnienie, koszt i determinizm zależą od dostawcy, więc wymagałyby odrębnego eksperymentu.
+Podobnie tryb API nie został objęty pomiarami porównawczymi: jego opóźnienie i koszt zależą od dostawcy, więc wymagałyby odrębnego eksperymentu. Odtwarzalność przebiegu nie opiera się przy tym na determinizmie wyjścia modelu: orkiestrator jest deterministyczny przy ustalonym stanie świata, zdarzeniach i ziarnie, decyzje agentów są próbkowane, a przebieg odtwarza się z zapisanego dziennika decyzji (wierność bajtowa wyłącznie w profilu replay/mock).
```

(Same exact patch is saved at `/tmp/d47-t3-blocked.patch` in this environment; not committed.)

## A6 — T4 CI cost-hygiene rider — PASS

- **Claim:** `.github/workflows/ci.yml` triggers on `workflow_dispatch` only, has workflow-level
  concurrency `group: ci-${{ github.ref }}` / `cancel-in-progress: true`, and keeps all jobs
  including the 3-OS `workflow-scripts` matrix unchanged. `WORKFLOW.md` records the architect's
  one-dispatch-per-merge rule (landed in opening commit `7ab33b4`).
- **Code:** `.github/workflows/ci.yml:3-8`; `docs/engineering/WORKFLOW.md:429-439`.
- **Command/output:** `git diff main...HEAD -- .github/workflows/ci.yml` shows only the trigger
  and concurrency changes; no job matrix edits.

## A7 — T5 provider pair + `metrics.errors` fix — BLOCKED (fix PASS, pair BLOCKED)

- **Metrics aggregation fix (PASS):** summary metric blocks now merge turn-level degraded reasons
  (e.g. `E_STALE_SNAPSHOT`, absent from `rejected_attempts`) into `metrics.errors`, using
  `max(existing, degraded_count)` per code so a code present in both views is not double counted.
  Implemented in `benchmarks/harness/ab_external.py:127-140` and used by `_run` (`:384`),
  `_recompute_arm_metrics` (`:468`) and arm-A assembly (`:911`); `benchmarks/harness/metrics.py`
  is untouched (per A9). Test:
  `tests/unit/test_ab_external.py:95`
  `test_summary_metrics_merges_degraded_reasons_without_double_counting`.
- **Provider pair (BLOCKED, external):** exact commands and results:

```text
# Base checkout: /tmp/d47-base-repo (git clone --shared ., checkout f063a15)
$ cd /tmp/d47-base-repo && NEO4J_DATABASE=neo4j PYTHONPATH=/tmp/d47-base-repo/src \
    <worktree>/.venv/bin/python benchmarks/harness/ab_external.py \
    --arm B_d47_base --ticks 80 --seed 42 --s2 --capture-rejections \
    --out benchmarks/results/external/ab-armB-d47-base
attempt 1: aborted at tick 67/68 of 80 with ssl.SSLError: [SSL] record layer failure
           (_ssl.c:2590) during the S1 provider stream; trace had 68 records.
attempt 2 (clean out dir): aborted at tick 53/54 of 80 with the same SSL error;
           trace had 54 records.

$ curl https://api.deepseek.com/v1/models -H "Authorization: Bearer $LLM_API_KEY"
200 (through the sandbox proxy); direct (NO_PROXY) resolution fails (expected sandbox policy).
```

- **Missing evidence:** base `benchmarks/results/external/ab-armB-d47-base/summary.json` and
  treatment `benchmarks/results/external/ab-armB-d47/summary.json`, and the N5 table
  (turns/degraded/multi-attempt, `system2_calls|committed|rejected`, narrator tasks created,
  `E_STALE_SNAPSHOT` count, single-seed caveat). Treatment was not started on `6c26b11` because
  the base arm could not complete. Rerun the pair after the header fix/network stabilises; no
  code change is expected.

## A8 — no regression — PASS

- **Lint/format:** `.venv/bin/ruff check .` → `All checks passed!`;
  `.venv/bin/ruff format --check .` → `214 files already formatted`.
- **Typed check:** `mypy --strict src/socius_engine/domain src/socius_engine/graph
  src/socius_engine/orchestrator src/socius_engine/inference` →
  `Success: no issues found in 50 source files`.
- **Unit/contract/e2e:** `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest
  tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` →
  `963 passed in 3.46s` (913 before gate; +50 new/updated tests).
- **Integration/concurrency (real Neo4j 5.26, port 7688):**
  `PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest
  tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider` →
  `138 passed in 15.37s`.
  Note: a D46-introduced test-input flake surfaced while running D39's repo-determinism test
  (`tests/integration/test_d39_character.py:88-91` used random `uuid4()` for an ObservationEvent
  key that TD-035 records as a prompt tie-break). The test fixture was made deterministic with
  `uuid5(NAMESPACE_URL, f"{SESSION}:{agent}:{tick}")`; production code was not changed and
  TD-035 remains a future code gate.
- **Mock re-stamp:** `socius bench` (30 runs) + ablations (40 runs) at clean implementation
  commit `6c26b11`, both `dirty=False`, stamped `6c26b1190d3da20209e8f25eb287d8f8153e1ecd`;
  numbers match D46 (S1 prompt unchanged; only wall/timestamps moved). Committed in `16c7277`.
- **`make audit` (worktree):** `audit: 0 fail, 1 warn, 8 info`; both bench rows `INFO bench
  stamped 6c26b11...; only docs/artefacts changed since`. The single WARN is the documented
  fresh-worktree DOCX mtime artefact; `python3 -B tools/audit_repo.py` on `main` reports
  `0 fail, 0 warn, 8 info`.

## A9 — scope boundary — PASS (with policy note)

Changed paths vs `main`: `.github/workflows/ci.yml`, `benchmarks/harness/ab_external.py`,
`benchmarks/results/{summary,ablations/summary}.{csv,json}`,
`docs/engineering/architecture/{part2-orchestrator,part3-inference-ft,part4-sim-eval}.md`,
`src/socius_engine/__init__.py`, `src/socius_engine/domain/{day_clock,errors}.py`,
`src/socius_engine/graph/cypher/read/tasks.cypher`,
`src/socius_engine/orchestrator/{synthesizer,tick_engine}.py`, `tests/**`.

- No `automation/**`, `TASKS.md`, `BACKLOG.md`, `docs/thesis/**` (blocked), `README.md` (blocked),
  DOCX, `world/**`, `benchmarks/evidence/**` edit.
- Policy note: `domain/day_clock.py` is not enumerated in A9's path list, but T1 explicitly
  requires extending `is_open_planner_task` and adding the narrator cap helper beside it; the
  edit is limited to those helpers/constants.

## A10 — determinism (S2 turn identity, digest exclusion, replay) — PASS

- S2 turn identity/lease unchanged (`session:s2:<tick>:<agent>`, `s2-worker`) and the
  barrier commit uses `strict_graph_version=False` (`synthesizer.py:372-379`); replay of the same
  S2 turn is still a no-op counted in `replayed`, and the reflection Event is written once
  (`tests/integration/test_d34_s2_reflection.py:107`).
- `system2_*` counters (including the new barrier skips folded into `system2_skipped`) remain
  excluded from `TickReport.deterministic_digest()`; the digest timing test still passes with
  one session committing at the next barrier and one held/later
  (`tests/unit/test_d34_s2_reflection.py::test_digest_is_independent_of_s2_task_completion_timing`).
- Unit replay/refusal accounting updated and green in
  `tests/unit/test_d34_s2_reflection.py` and `tests/unit/test_d38_s2.py`.

---

## BLOCKED — details for the architect

### B1 (policy) D11 wording files

- **Requirement:** `TASKS.md` N3/A9 (`README.md:3,16`, `docs/thesis/ch3.md:19,63`,
  `docs/thesis/ch5.md:31`).
- **Affected files:** `README.md`, `docs/thesis/ch3.md`, `docs/thesis/ch5.md` (currently
  unmodified from `main`).
- **Exact commands/errors:**

```text
subagent impl-docs:
  local-sandbox write blocked (README.md) — denied by denyWrite
  local-sandbox write blocked (docs/thesis/ch3.md) — denied by denyWrite
  local-sandbox write blocked (docs/thesis/ch5.md) — denied by denyWrite

lead edit tool:
  local-sandbox: write blocked (README.md) — denied by denyWrite
  local-sandbox: write blocked (docs/thesis/ch3.md) — denied by denyWrite
  local-sandbox: write blocked (docs/thesis/ch5.md) — denied by denyWrite
```

- **Affected config:** `.pi/local-sandbox.json` `filesystem.denyWrite` contains `README.md` and
  `docs/thesis`; gate header has `ImplementerWrite: benchmarks/results`.
- **Missing evidence:** A5 complete; any grep-pin test over those files (not added because the
  files are still unchanged).
- **Requested decision:** add the three paths to the gate's `ImplementerWrite` header (same
  pattern as D46 triage for `world/demo_v1.json`) and re-run the implementer; the supplied
  patches are ready to apply verbatim.

### B2 (external) recorded provider pair with `--s2`

- **Requirement:** `TASKS.md` N5/D47-T5/A7.
- **Affected files (missing):**
  `benchmarks/results/external/ab-armB-d47-base/summary.json`,
  `benchmarks/results/external/ab-armB-d47/summary.json`.
- **Exact commands/outputs:** see A7 above; both base attempts aborted with
  `ssl.SSLError: [SSL] record layer failure (_ssl.c:2590)` from the sandbox proxy stream after
  68/54 ticks. Partial traces lived in `/tmp/d47-base-repo/...` (outside the worktree, not
  committed).
- **Missing evidence:** the recorded pair numbers and single-seed caveat; `E_STALE_SNAPSHOT`
  target check for treatment.
- **Requested decision:** allow a rerun when the proxy/provider connection completes (no code
  change expected; treatment commit is `6c26b11`).

### Approval queue

`node automation/workflow/approvals.mjs request --role implementer --blocking ...` failed with
`EPERM` writing `/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D47.jsonl`; this file
is the handoff record instead.

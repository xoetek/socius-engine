# AUDIT_REPORT

Gate: D50
Commit: 686a1101e0793decce42ce1ffa73f479c22677e7
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 101 — independent audit of **D50** (living-simulation evaluation + dialogue quality;
> autonomy roadmap #7) on `feature/d50-living-sim-evaluation`. Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D50`, `Worktree:
> .worktrees/d50-living-sim-evaluation`, `Branch: feature/d50-living-sim-evaluation`,
> `Lifecycle: feature`), resolved with `automation/workflow/gate-root.sh --status`. All evidence
> was read and all commands run in the recorded worktree, never from `main`'s older
> `AUDIT_REPORT.md`. Read-only audit: only this report was written and committed; no source,
> tests, benchmarks, world, automation, tools, Makefile, DOCX, README, TASKS, BACKLOG, TECH_DEBT
> or AUDIT_ANSWERS was edited; nothing was merged or pushed.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d50-living-sim-evaluation` (matches `TASKS.md`) |
| Branch | `feature/d50-living-sim-evaluation` (matches `TASKS.md`) |
| Audited commit (HEAD before this report) | `686a1101e0793decce42ce1ffa73f479c22677e7` (`D50-T5: 12-arm evidence, manifests, mock re-stamp and D50-R1 answers`) |
| Implementation commit | `7dfd6a2605691d3b93d03e5f58e8a26567d85e42` (`D50-T1..T4: evaluation metric block, four-arm matrix wiring, D22/D21-a dialogue policy, degradation report`) |
| Contract base / V3 pre-run commit | `37641322699983e2dc0710d4076210b91f41c644` (`main` at gate open; ancestor of HEAD) |
| Current `main` | `624ca0b` (`gate: default VS Code worktree -> d50-living-sim-evaluation`; ancestor of HEAD) |
| Worktree state | clean (`git status --porcelain` empty) before and after all audit commands |
| `TASKS.md` header | `Gate: D50`, `Lifecycle: feature`, `Worktree: .worktrees/d50-living-sim-evaluation`, `Branch: feature/d50-living-sim-evaluation` |
| Waiver | none recorded in `TASKS.md` for D50 |

```text
$ automation/workflow/gate-root.sh --status
Gate: D50
Lifecycle: feature
Branch: feature/d50-living-sim-evaluation
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d50-living-sim-evaluation
HEAD: 686a110
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d50-living-sim-evaluation (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)

$ git merge-base --is-ancestor main HEAD && echo rc=0
rc=0
$ git diff --stat main...HEAD
32 files changed, 23389 insertions(+), 680 deletions(-)
```

Changed files vs `main`: `benchmarks/harness/{metrics,ab_external}.py`,
`src/socius_engine/orchestrator/turn.py`, D50 unit tests + existing repeat-policy test updates,
`benchmarks/results/**` (mock re-stamp CSVs/JSON, 12 arm summaries, base summary, matrix
spec/summary, manifest pair/eligibility), and `docs/engineering/AUDIT_ANSWERS.md`. No edit to
`tick_engine.py` (it already accepted `enable_planner`), `world/**`, `docs/thesis/**`, DOCX,
`README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `CLEANUP_ANSWERS.md`, `Makefile`,
`automation/**`, `tools/**`, or migrations.

---

## 2. Task-by-task verification

### D50-T1 / A1 — evaluation metric block (PASS)

- Implementation: `benchmarks/harness/metrics.py:1524` `evaluation_from_reports` (pure,
  additive, docstring definitions `:1531-1605`), helpers `_transit_at_horizon` `:1360`,
  `_stimulus_followups` `:1438`, `_social_threads` `:1477`, `scenario_movement` `:882`,
  `metrics_from_reports` wiring `:1917,1958-2066`; `benchmarks/harness/ab_external.py:461`
  summary `evaluation` key and `:145-155` movement descriptor attached next to (not inside)
  `scenario_effects`.
- Definitions match the contract: task closures/claims/precision from the outcome block;
  non-WAIT non-ROUTINE turns/rate; `MOVE_TO` commits, max cumulative `arrival_errors`, transit
  replay from committed commands via `RouteEdge`/`find_route`; `SPEAK_TO` commits;
  `verified_effect_changes` (gold transfers, item placement/claim, task closures) plus
  next-tick named-target wake (`stimulus_followups`); unordered-pair speech runs with gap ≤ 5
  inclusive spans; existing `degeneracy` fields copied unchanged. Without a movement/effects
  descriptor the corresponding fields are `None` (never invented zeros).
- Tests (`tests/unit/test_d50_evaluation.py`): `test_evaluation_task_precision_and_non_wait_counts`
  asserts `turns == 3`, `verified_task_closures == 2`, precision `1.0`/`2.0`, non-wait rate
  `0.6667`, and `None` without effects; `test_evaluation_movement_replay_transit_and_cumulative_arrival_errors`
  asserts move commits 3, max-not-sum arrival errors 2, in-transit `["barris"]`, `None` without
  movement; `test_evaluation_speech_and_stimulus_followups` asserts 4 speaks and 1 named-target
  wake (self/ROUTINE excluded); `test_evaluation_social_threads_gap_rule_and_two_way_counts`
  asserts 5 threads, longest 6, 2 two-way; `test_evaluation_reuses_outcome_degeneracy_and_keeps_metrics_keys`
  asserts equality with existing `outcome`/`degeneracy` and all legacy keys retained;
  `test_scenario_movement_reads_fixture_without_touching_scenario_effects` pins fixture movement
  and that `scenario_effects` stays movement-free. These fail if the block/helpers are removed or
  change counts.

### D50-T2 / A2 — four-arm matrix wiring + 12-arm budget (PASS)

- Implementation: `benchmarks/harness/ab_external.py:688` `_MATRIX_SPEC_KEYS` includes
  `planner`; `:785` validates bool; `:841` merges over CLI defaults; `:2323` adds
  `--planner/--no-planner` (default on); `:585` passes `enable_planner=bool(...)` into
  `TickEngine`; `:454` records `planner`/`evaluation`/`degradation` in summaries; `:1098`
  `matrix_evaluation_aggregate` (deterministic rows/per-arm median/min-max/pooled counts);
  `:1215` `run_matrix` and `:1300` `assemble_matrix` write sorted, deterministic
  `matrix-summary.json`; `:1398` `_matrix_block` forwards `planner` and new aggregates; missing
  or unreadable summaries are recorded `failed`/`incomplete` with a reason.
- Tests (`tests/unit/test_d50_evaluation.py`):
  `test_matrix_spec_validates_planner_bool_and_propagates_namespace`,
  `test_run_matrix_evaluation_and_degradation_aggregate_deterministic` (serial vs parallel
  equality except `workers`; medians/min-max/pooled counts),
  `test_assemble_matrix_records_missing_and_completed_deterministically` (missing = failed with
  reason), `test_assemble_matrix_matches_run_matrix_bytes_for_identical_summaries` (byte
  equality), `test_assemble_includes_matrix_evaluation_and_degradation_blocks`,
  `test_summary_result_planner_evaluation_and_degradation_keys`;
  `tests/unit/test_ab_external.py::test_matrix_retry_recovers_from_real_run_mid_run_429` now
  pins `enable_planner == [False, False]`.
- Recorded artefacts: `matrix-spec.json` is 4 arms × seeds 42/43/44 × 80 ticks (12 specs);
  all 12 `summary.json` files verified directly: `commit=7dfd6a2`, `dirty=False`,
  `reset_verified=True`, `ticks_completed=80`, `incomplete=False`, resolved model
  `DeepSeek-V4.1-Flash`, planner/S2 flags exactly per arm (`A_none` F/F, `B_det` T/F,
  `C_narr` F/T, `D_both` T/T), all 17 evaluation keys and degradation block present.
  `matrix-summary.json` has `completed: 12, failed: 0`, all four logical arms with
  `seeds: [42,43,44]`. Recomputing both aggregates directly from the 12 committed summaries
  with `degradation_from_summaries` and `matrix_evaluation_aggregate` reproduced the committed
  `degradation` and `evaluation` blocks exactly (`deg_equal True`, `eval_equal True`).

### D50-T3 / A3 + A4 — D22 prompt clause + D21-a repeat gate (PASS, negative result reported)

- Implementation: `src/socius_engine/orchestrator/turn.py:197` appends the single Polish clause
  capping `dialogue` to one short sentence and forbidding restatement of one's own earlier line
  to `SYSTEM_PROMPT`; `SpeakTo` schema/fields/length unchanged (`minLength 1`, `maxLength 1200`).
  `turn.py:72-73` pins `_REPEAT_WINDOW_TICKS = 18` and `DIALOGUE_SIMILARITY_THRESHOLD = 0.65`;
  `:636-662` implements the 18-tick window; `:1078-1109` keeps a blocked line as a repairable
  rejection counted in `repetitions_blocked`, not an immediate degradation.
- Tests (`tests/unit/test_d50_dialogue.py`):
  `test_repeat_gate_constants_are_pinned_to_the_d50_policy`,
  `test_older_937_similarity_pair_is_blocked_inside_the_window` (0.937 at gap 12 blocked),
  `test_b_d20_barris_t59_t71_pair_is_blocked` (0.746 at gap 12 blocked),
  `test_b_d20_kael_escalation_t64_t67_t70_is_not_blocked` (all pair ratios < 0.65 pass),
  `test_blocked_repeat_is_one_repairable_rejection_not_a_degradation` (attempts 2,
  `repetitions_blocked == 1`, `degraded is False`, admissible line commits),
  `test_d22_clause_is_in_the_system_prompt_and_schema_is_unchanged`.
  Existing repeat-gate tests updated to the new policy
  (`tests/unit/test_d20_repair.py`, `test_prompt_fixes.py`, `test_scripted_inference.py`).
- Falsifiable prediction verdict checked against the committed V3 base summary and treatment
  summaries: base `B_d50_base` s42 `six_gram_reuse=0.1138`, `truncated=8`, `events_kept=890`
  (12.71/turn), TTFT p50/p95 `3146/8171 ms`; treatment `B_det_s42` `0.0`, `truncated=20`,
  `events_kept=1279` (14.70/turn), `2341/5873 ms`; pooled `B_det` `truncated=81/355` and
  `six_gram_reuse` max `0.0354`. The failed truncated-turns prediction and the large decision-level
  `dialogue` schema-rejection increase (base `Value error, dialogue requires action SPEAK_TO`
  10 attempts → `B_det_s42` 104; seeds 43/44 171/209 in answers) are reported as negative results,
  not hidden and not iterated mid-gate, as M5 requires. `repetitions_blocked` pooled 17
  (`A_none 5, B_det 4, C_narr 1, D_both 7`) matches the committed matrix summary.

### D50-T4 / A5 — degradation reporting rule (PASS)

- Implementation: `benchmarks/harness/metrics.py:125-128` records D70 baseline `0.2188`, margin
  `0.05` and `TRANSPORT_DEGRADED_REASONS = {InferenceClientError, CapabilityError,
  E_EMPTY_RESPONSE}`; `:1736` `_degradation_entry` splits reducible vs transport reasons;
  `:1787` `_pool_degradation` sums counts and recomputes rates from sums (never averaged);
  `:1818` `degradation_from_summaries` reports per-arm×seed and per-arm/pooled rates/reasons,
  copies transport failures/causes separately, sets `pooled_above_threshold`/`must_name_cause`
  only when pooled reducible rate > baseline + 5 points, and exposes
  `threshold_policy: reported, never enforced; no numeric per-run threshold fails a run`;
  `:1907` `assert_deterministic_zero` asserts 0 degraded for deterministic/scripted runs.
  Summary/matrix wiring at `ab_external.py:462-464`, `:1280-1291`, `:1378-1389`.
- Tests: `test_degradation_split_pooling_order_and_baseline_report` asserts exact transport
  split, sorted pooling, exact `0.2688` not above / `0.2689` above boundary, `must_name_cause`,
  and no pass/fail field; `test_assert_deterministic_zero` asserts zero pass and non-zero
  `AssertionError` with reason histogram.
- Recorded 12-arm report verified against `matrix-summary.json`: pooled `turns=1442`,
  `degraded=770` (0.5340), `reducible=768` (0.5326), `transport_degraded=2` (`E_EMPTY_RESPONSE`
  in `D_both_s43/s44`), `transport_failures=0`; pooled delta `0.3138` above baseline,
  `pooled_above_threshold=true`, `must_name_cause=true`; each logical arm's pooled reducible
  rate matches the A5 table (`A_none 0.6345`, `B_det 0.5211`, `C_narr 0.5411`, `D_both 0.4464`)
  and each > baseline+5 points has its dominant cause named in the evidence. Per-arm×seed
  reason histograms sum exactly to each run's `degraded` count. No per-run threshold is
  enforced. Mock scripted re-stamp verified: `summary.csv` 30/30 rows `degraded=0`; the 10
  pre-existing `activation` ablation rows with `degraded=1` are byte-identical to `main` in
  every non-stamp column (`nonstamp diffs 0` for both CSVs), so this is not a D50 regression.

### D50-T5 / A6–A10 — runs, manifests, mock re-stamp, reading, scope (PASS)

- V1 manifest pair regenerated independently: extracted base `3764132` with `git archive` to
  `/tmp/audit-d50-base`, ran `tools/prompt_manifest.py manifest --s2 --fixture
  /tmp/audit-d50-base/world/demo_v1.json` with `PYTHONPATH=/tmp/audit-d50-base/src` → exact
  match to committed `base.json` (`BASE_MATCH`); current worktree → `NEW_MATCH`; eligibility
  replay with `--activation-count 0 --measurement-gate` → `ELIG_MATCH` (`verdict:
  pair_required`, `pair_required: true`, reasons `manifest_hash_changed`, `measurement_gate`,
  `no_prior_activation`, `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`).
  Zero activation count is explicitly reported as a negative result.
- V3 base pre-run: `benchmarks/results/external/ab-armB-d50-base/summary.json` verified
  `commit=3764132`, `arm=B_d50_base`, `seed=42`, `dirty=false`, `reset_verified=true`,
  `ticks=80/80`, `s2.enabled=false` (planner on by base default = `B_det` config),
  `model_resolved.name=DeepSeek-V4.1-Flash`, `turns=70`, `degraded=19` (0.2714, reasons
  `E_SCHEMA_TYPE 2`, `E_STALE_SNAPSHOT 2`, `E_TASK_REQUIREMENT_UNMET 15`), `incomplete=false`,
  and the recorded V3 command in the summary.
- All 12 arm summaries verified as above; `matrix-summary.json` recomputed equal; A7
  per-arm medians/min–max and pooled evaluation counts verified from the committed aggregate
  (`non_wait_turns=866/0.6006`, `move_commits=35`, `arrival_errors=0`,
  `agents_in_transit_at_horizon=0`, `speak_commits=446`, `effect_changes=6`,
  `stimulus_followups=438`, `thread_count=80`, `threads_with_both_speakers=45`,
  `verified_task_closures=2`, `claims_completed_tasks=122`, precision `0.0164`).
- A8 honest reading covers the D22 negative result (truncated rose, schema rejections/degraded
  above baseline), near-zero task closure precision, live-but-sparse movement, high speech
  follow-through, and no clear arm winner on a single-provider 3-seed sample; it does not
  claim more than the numbers show.
- Mock re-stamp: both CSVs stamped `7dfd6a2605691d3b93d03e5f58e8a26567d85e42`, `dirty=False`,
  `0` behavioural diffs vs `main` excluding stamp columns; `make audit` reports both bench rows
  `INFO bench stamped 7dfd6a2...; only docs/artefacts changed since`.
- A10 scope boundary: every changed path is inside `TASKS.md` `ImplementerWrite`
  (`benchmarks/harness`, `benchmarks/results`, `src/socius_engine/orchestrator/turn.py`,
  `tests/`, `docs/engineering/AUDIT_ANSWERS.md`); no forbidden path changed; no D51/D52/D53+
  feature, no digest-contract or dispatch change, no schema/field change, no world/fixture edit.
  `bash automation/workflow/check-role-scope.sh implementer main` → `OK (implementer, base=main)`.

```text
$ git diff --name-only main...HEAD | reject-allowed-patterns
ALL_IN_SCOPE
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
$ .venv/bin/python - (verify 12 summaries + aggregates + manifest replay)
BASE_MATCH
NEW_MATCH
ELIG_MATCH
deg_equal True
eval_equal True
```

---

## 3. Commands run in the recorded worktree

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `223 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d50-audit-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 50 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1075 passed in 4.10s` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d70-shim .venv/bin/python -m pytest tests/integration -o addopts="" -q -p no:cacheprovider` | `152 passed in 12.64s` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d70-shim .venv/bin/python -m pytest tests/concurrency -o addopts="" -q -p no:cacheprovider` | `6 passed in 3.39s` (`rc=0`) |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped 7dfd6a2...; only docs/artefacts changed since` |
| `automation/workflow/gate-root.sh --status` | `Gate: D50`, `Lifecycle: feature`, `Branch: feature/d50-living-sim-evaluation`, `Contains main: yes`, `Clean: yes` |
| `git merge-base --is-ancestor main HEAD` | `rc=0` |
| `bash automation/workflow/check-role-scope.sh implementer main` | `check-role-scope: OK (implementer, base=main)` |
| Output checks against `main` | mock CSV `nonstamp diffs 0` both files; DOCX blob hash identical to `main`; no `docs/thesis/**`/`tools/**` diff |

Environment note: integration and concurrency were run sequentially against the standard
`seeded` fixture via the environment-only `/tmp/d70-shim` pointing at local container
`socius-d43-neo4j-test` (port 7688), with the container cleared before each suite (the first
parallel attempt interfered via the shared test DB and was discarded; sequential runs are the
verified results). No repo file changed for this.

---

## 4. Non-blocking observations (no gate action required)

- The 12 provider arms were executed as single-arm commands on exclusive Neo4j containers and
  assembled deterministically with `--assemble-matrix` because Neo4j Community has one user DB
  per container (`neo4j__<arm>` does not exist); this is disclosed in `AUDIT_ANSWERS.md` and
  `matrix-summary.json` records `workers: 1` for assembly. All 12 final summaries are clean
  (`dirty=false`, `reset_verified=true`, 80/80 ticks), failed partial attempts and replacements
  are documented, and no arm was silently mapped or re-run twice.
- `docs/engineering/AUDIT_ANSWERS.md` A10 says `git diff --check` is clean; `git diff --check`
  is clean for the code/evidence commit and for all non-CSV files, but the changed generated
  benchmark CSV lines carry the repo's existing CRLF endings (also present in `main`), so a
  whole-branch `git diff --check` flags those generated lines as trailing whitespace. This is a
  pre-existing CSV format property, not a source finding.
- The worktree `make audit` DOCX WARN is the documented fresh-checkout mtime artefact (all
  tracked files extracted in the same second ordering `tools/pages_to_docx.py` after the DOCX);
  the DOCX blob is byte-identical to `main` (`5fa6d684...`) and no `docs/thesis/**` or
  `tools/pages_to_docx.py` file changed. Not a repo finding.
- D22's negative result (truncated turns rose; decision-level `dialogue` schema rejections
  dominate `E_SCHEMA_TYPE`, pushing every pooled arm above the D70 baseline + 5 points) is
  correctly reported rather than iterated mid-gate; the gate requires honest reporting, not
  improvement.

---

## Verdict

PASS

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| T1 evaluation metric block | PASS | `benchmarks/harness/metrics.py:882,1360,1438,1477,1524,1917,2062`; `ab_external.py:145-155,461`; 6 targeted tests in `tests/unit/test_d50_evaluation.py`; full unit/contract/e2e `1075 passed` |
| T2 four-arm matrix + 12-arm budget | PASS | `ab_external.py:585,688,785,841,1098,1215,1300,2323`; 7 targeted tests incl. byte-equal assembly and `enable_planner` retry pin; 12 summaries verified `dirty=false/reset_verified=true/80 ticks/7dfd6a2` with exact planner/S2 flags; `matrix-summary.json completed=12 failed=0`, aggregates recomputed equal |
| T3 D22 clause + D21-a repeat gate | PASS | `turn.py:72-73,197,636-662,1078-1109`; constants + three pinned cases + repairable-rejection + schema-unchanged tests in `tests/unit/test_d50_dialogue.py`; updated legacy repeat tests pass; negative result (truncation/schema rejection/degradation) reported with numbers matching summaries |
| T4 degradation reporting rule | PASS | `metrics.py:125-128,1736,1787,1818,1907`; `test_degradation_split_pooling_order_and_baseline_report`, `test_assert_deterministic_zero`; 12-arm pooled/per-arm/per-seed values match matrix summary; transport split (`E_EMPTY_RESPONSE` 2, excluded); deterministic mock `degraded=0` 30/30, ablation diffs vs `main` 0; no per-run threshold enforced |
| T5 evidence, manifests, re-stamp, reading | PASS | `BASE_MATCH`/`NEW_MATCH`/`ELIG_MATCH` replay; base summary `3764132` seed 42 `B_det` `dirty=false/reset_verified=true/80 ticks/degraded 19`; all artefacts committed; mock CSVs stamped `7dfd6a2` `dirty=False` with 0 behavioural diffs; A7/A8 tables verified against matrix summary; A8 reports D22 negative result and sparse closures honestly |
| Regression commands | PASS | ruff check `All checks passed!`; ruff format `223 files already formatted`; mypy strict `50 source files` clean; pytest unit/contract/e2e `1075 passed`; integration `152 passed`; concurrency `6 passed`; `make audit` `0 fail, 1 warn, 8 info` (WARN = TD-010 checkout-mtime artefact, DOCX blob identical to main) |
| Scope / no parked work | PASS | all changed paths inside `ImplementerWrite`; `check-role-scope.sh implementer main` `OK`; no `TASKS.md`/`BACKLOG.md`/`README.md`/thesis/DOCX/world/tools/automation edit; no D51/D52/D53+ feature |
| Worktree/branch preconditions | PASS | `gate-root.sh --status`: `Gate: D50`, correct worktree/branch, `Clean: yes`, `Contains main: yes`; `git merge-base --is-ancestor main HEAD` rc=0; clean tree before/after audit |

## Blockers

None.

## Required remediation for this gate

None.

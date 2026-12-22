# AUDIT_ANSWERS

Gate: D50
Round: D50-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d50-living-sim-evaluation`
Branch: `feature/d50-living-sim-evaluation`
Implementation commit: `7dfd6a2605691d3b93d03e5f58e8a26567d85e42` (`D50-T1..T4: evaluation metric block, four-arm matrix wiring, D22/D21-a dialogue policy, degradation report`)
Branch base / `main` at gate open: `624ca0ba118e715689f40edaaeadfa52b2ca7a60`; contract code baseline / V3 pre-run commit: `37641322699983e2dc0710d4076210b91f41c644`
`main` merged before the final run/commit: `624ca0ba118e715689f40edaaeadfa52b2ca7a60` (already an ancestor; `git merge main` = `Already up to date.`)
Evidence commit: the branch tip containing this file, the committed arm summaries/manifests/`matrix-summary.json`, and the mock re-stamp CSVs (implementation code is unchanged since `7dfd6a2`)

Subagents used (routing table, `agentScope="both"`, `confirmProjectAgents=false`):
**impl-orchestrator** — D50-T3 (`src/socius_engine/orchestrator/turn.py`, `tests/unit/test_d50_dialogue.py`, existing repeat-gate tests).
**impl-bench** — D50-T1/T2/T4 (`benchmarks/harness/{metrics,ab_external}.py`, `tests/unit/test_d50_evaluation.py`, D70 test compatibility edits).
The lead implemented the measurement runs/reruns, matrix assembly, mock re-stamp, integration/concurrency verification and this evidence file. No built-in `worker` or `tester` was used.

Environment notes (transparent):
- `uv run` / the worktree `.venv` (bundled CPython 3.11.17); `ruff`, `mypy`, `pytest`, `socius` run directly from `.venv/bin` (or `make audit`).
- Provider: `https://api.deepseek.com`, `deepseek-flash`, resolved `DeepSeek-V4.1-Flash` in every committed arm; `curl -sS -m 8 -o /dev/null -w '%{http_code}\n' https://api.deepseek.com/v1/models` → `401` (reachable) before each rerun.
- Neo4j: two separate local Neo4j 5.26 Community containers, one per lane — `socius-d43-neo4j` (`bolt://127.0.0.1:7687`, auth `neo4j/sociusengine`) and `socius-d43-neo4j-test` (`bolt://127.0.0.1:7688`, auth `neo4j/testpass`); no container ever ran two arms at once. Neo4j Community has one user database per container (`SHOW DATABASES` → `neo4j`, `system` only), so the V4 matrix per-arm database (`neo4j__<arm>`) does not exist; arms were run as single-arm commands with explicit `--database neo4j` on exclusive containers (never two arms on one database), and the deterministic `--assemble-matrix` path produced `matrix-summary.json` from the 12 finished summaries (its `workers: 1` records assembly; actual execution used two isolated containers).
- Integration/concurrency tests used the repo's standard `seeded` fixture with the environment-only `/tmp/d70-shim/testcontainers/neo4j.py` shim pointing at the allowed loopback container `7688` (random testcontainers ports are blocked by the role sandbox); tests were not modified. The 7688 container was cleared once with `cypher-shell` before the integration run (stale data left by the mock benchmark), after which all 152 integration tests passed; no repo file changed for it.

---

## Runs, budget and external transient failures (M3/M4/M8)

Matrix sized up front in `benchmarks/results/external/ab-armB-d50/matrix-spec.json`: **4 arms × 3 seeds × 80 ticks × 3 agents = 12 arms**, `deepseek-flash`, `--capture-rejections`, planner/S2 flags per arm:
- `A_none` — `--no-planner` (S2 off) — seeds `42,43,44`
- `B_det` — planner on (default/`--planner`), S2 off — seeds `42,43,44`
- `C_narr` — `--no-planner --s2` — seeds `42,43,44`
- `D_both` — `--planner --s2` — seeds `42,43,44`

World effects and movement were on in every arm (D48/D49 shipped and are never disabled by the harness); the effects dimension was not re-run. The recorded provider pairs that bracket it remain `benchmarks/results/external/ab-armB-d47{,-base}/summary.json` (turns 65→75, degraded 5→2), `ab-armB-d48{,-base}/summary.json` (turns 82→90, degraded 4→24) and `ab-armB-d49{,-base}/summary.json` (turns 129→73, degraded 49→30).

**Documented replacement attempts for external transport failures** (not silent; identical command/config/seed, no code or setting changed, no extra seeds added):
1. `A_none_s43` attempt 1 started `04:26:17`, aborted at tick 79/80 (`04:50:14`, `rc=1`) with raw `ssl.SSLError: [SSL] record layer failure (_ssl.c:2590)` inside `inference/client.py:_stream_once`; single-arm `_run` exited before writing `summary.json`. Replacement attempt ran `05:01:33–05:28:08`, `rc=0`, 80/80 ticks, `dirty=false`, `reset_verified=true`.
2. `D_both_s43` attempt 1 started `04:50:39`, aborted at tick 34/80 (`04:58:42`, `rc=1`) with `httpx.ProxyError: 502 Bad Gateway` from the local network proxy. Replacement ran `05:01:33–05:39:47`, `rc=0`, 80/80.
3. `D_both_s44` attempt 1 started `04:50:14`, aborted at tick 51/80 (`04:58:42`, `rc=1`) with the same `httpx.ProxyError: 502 Bad Gateway`. Replacement ran `05:28:08–06:01:37`, `rc=0`, 80/80.
   Provider probe returned `401` immediately after the outages; the failed partial traces were removed (gitignored traces) and only the clean completed summaries are committed. These two transient reasons were transport/proxy faults, not code failures; no arm failed twice. Exact logs are in `/tmp/d50-logs/failed1-{A_none_s43,D_both_s43,D_both_s44}.log`.

Final validation across all 12 committed summaries (script compares `arm`, `seed`, `ticks_completed=80`, `planner`, `s2.enabled`, `commit=7dfd6a2`, `dirty=False`, `reset_verified=True`, `incomplete=False`, resolved model name `DeepSeek-V4.1-Flash`, and presence of `usage`/`degradation`/`evaluation`):
```
$ python3 /tmp/d50_report.py | sed -n '1,15p'
missing: []
A_none_s42 OK turns 117 deg 91 rate 0.7778 usage_calls 263 db neo4j cmd uv run python benchmarks/harness/ab_external.py --arm A_none_s42 --ticks 80 --seed 42 --capture-rejections --out benchmarks/results/external/ab-armB-d50/A_none_s42 --database neo4j --no-planner
A_none_s43 OK turns 123 deg 66 rate 0.5366 usage_calls 250 db neo4j cmd ... --arm A_none_s43 --seed 43 ... --no-planner
A_none_s44 OK turns 102 deg 60 rate 0.5882 usage_calls 206 db neo4j cmd ... --arm A_none_s44 --seed 44 ... --no-planner
B_det_s42 OK turns 87 deg 44 rate 0.5057 usage_calls 195 db neo4j cmd ... --arm B_det_s42 --seed 42 ... --planner
B_det_s43 OK turns 132 deg 63 rate 0.4773 usage_calls 296 db neo4j cmd ... --arm B_det_s43 --seed 43 ... --planner
B_det_s44 OK turns 136 deg 78 rate 0.5735 usage_calls 311 db neo4j cmd ... --arm B_det_s44 --seed 44 ... --planner
C_narr_s42 OK turns 124 deg 65 rate 0.5242 usage_calls 246 db neo4j cmd ... --arm C_narr_s42 --seed 42 ... --no-planner --s2
C_narr_s43 OK turns 132 deg 89 rate 0.6742 usage_calls 287 db neo4j cmd ... --arm C_narr_s43 --seed 43 ... --no-planner --s2
C_narr_s44 OK turns 97 deg 37 rate 0.3814 usage_calls 172 db neo4j cmd ... --arm C_narr_s44 --seed 44 ... --no-planner --s2
D_both_s42 OK turns 133 deg 56 rate 0.4211 usage_calls 285 db neo4j cmd ... --arm D_both_s42 --seed 42 ... --planner --s2
D_both_s43 OK turns 140 deg 65 rate 0.4643 usage_calls 307 db neo4j cmd ... --arm D_both_s43 --seed 43 ... --planner --s2
D_both_s44 OK turns 119 deg 56 rate 0.4706 usage_calls 268 db neo4j cmd ... --arm D_both_s44 --seed 44 ... --planner --s2
```

---

## A1 — Evaluation metric block (D50-T1)

**Claim.** `evaluation_from_reports` is pure, deterministic, additive and reuses the existing `outcome`/`degeneracy` blocks; it emits task completion, engagement, movement, speech, consequence chains, social-thread survival and dialogue degeneracy. `metrics_from_reports` keeps every existing key/meaning and adds `evaluation`; `scenario_movement` is read from the fixture without changing the legacy `scenario_effects` golden output.

**Where.** `benchmarks/harness/metrics.py:1524` (`evaluation_from_reports`, full definitions in docstring `:1531-1605`), `:1360` (`_transit_at_horizon`), `:1438` (`_stimulus_followups`), `:1477` (`_social_threads`), `:882` (`scenario_movement`), `:2062` (`metrics_from_reports` wiring), `:1958-1960` (`outcome`/`degeneracy` computed once and reused) and `benchmarks/harness/ab_external.py:461` (`summary["evaluation"]`) + `:145-155` (movement descriptor attached next to, not inside, `scenario_effects`).

**Emitted fields.** `turns`, `verified_task_closures`, `claims_completed_tasks`, `task_claim_precision`, `non_wait_turns`, `non_wait_rate`, `move_commits`, `arrival_errors`, `agents_in_transit_at_horizon`, `in_transit_agents`, `speak_commits`, `effect_changes`, `stimulus_followups`, `thread_count`, `longest_thread_ticks`, `threads_with_both_speakers`, `dialogue_degeneracy` (`six_gram_reuse`, `distinct_opener_ratio`, `engine_vocabulary`). `agents_in_transit_at_horizon` is `None` without a movement descriptor (never an invented zero); `verified_task_closures`/`effect_changes` are `None` without effects. Definitions: maximal pair-runs with gap ≤ 5 ticks, inclusive span; `arrival_errors` is max cumulative (not summed); transit replays committed `MOVE_TO` against `CONNECTS`/`find_route`.

**Tests.** `tests/unit/test_d50_evaluation.py`:
`test_evaluation_task_precision_and_non_wait_counts`,
`test_evaluation_movement_replay_transit_and_cumulative_arrival_errors`,
`test_evaluation_speech_and_stimulus_followups`,
`test_evaluation_social_threads_gap_rule_and_two_way_counts`,
`test_evaluation_reuses_outcome_degeneracy_and_keeps_metrics_keys`,
`test_scenario_movement_reads_fixture_without_touching_scenario_effects`.

**Command + output.**
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d50_evaluation.py tests/unit/test_d50_dialogue.py tests/unit/test_ab_external.py tests/unit/test_ab_metrics.py tests/unit/test_d20_repair.py tests/unit/test_prompt_fixes.py -o addopts="" -q -p no:cacheprovider
88 passed in 0.49s
```

---

## A2 — Four-arm matrix wiring + 12-arm budget (D50-T2)

**Claim.** `--planner`/`--no-planner` toggles `TickEngine(enable_planner=…)`; matrix spec accepts optional boolean `planner`; `_validate_matrix_specs` rejects non-bools; `_matrix_entries` merges over CLI defaults; summary records `planner`, `evaluation`, `degradation`; matrix aggregation is deterministic, arm/seed sorted, with per-arm median/min-max and pooled counts/rates; failed/missing arms are recorded `incomplete`/`failed` with a reason instead of dropped; `--assemble-matrix` builds the same deterministic `matrix-summary.json` from existing summaries with no provider/database.

**Where.** `benchmarks/harness/ab_external.py:688` (`_MATRIX_SPEC_KEYS` includes `planner`), `:785` (`_validate_matrix_specs` bool check), `:841` (`_matrix_entries`), `:879`/`:943`/`:956` (`_execute_arm` record includes `planner` and incomplete reason), `:1098` (`matrix_evaluation_aggregate`), `:1215` (`run_matrix`), `:1300` (`assemble_matrix`), `:2323` (`--planner/--no-planner`, default on), `:585` (`TickEngine(..., enable_planner=…)`); `src/socius_engine/orchestrator/tick_engine.py:189,212,914-919` already accepts `enable_planner` (no edit needed).

**Tests.** `tests/unit/test_d50_evaluation.py`:
`test_matrix_spec_validates_planner_bool_and_propagates_namespace`,
`test_run_matrix_evaluation_and_degradation_aggregate_deterministic`,
`test_assemble_matrix_records_missing_and_completed_deterministically`,
`test_assemble_matrix_matches_run_matrix_bytes_for_identical_summaries`,
`test_assemble_includes_matrix_evaluation_and_degradation_blocks`,
`test_summary_result_planner_evaluation_and_degradation_keys`;
`tests/unit/test_ab_external.py::test_matrix_retry_recovers_from_real_run_mid_run_429` pins `enable_planner` propagation.

**Recorded artefacts.** 12 arm summaries `benchmarks/results/external/ab-armB-d50/{A_none,B_det,C_narr,D_both}_s{42,43,44}/summary.json`, spec `benchmarks/results/external/ab-armB-d50/matrix-spec.json`, deterministic aggregate `benchmarks/results/external/ab-armB-d50/matrix-summary.json` (`completed: 12, failed: 0`; all 4 logical arms have `seeds: [42,43,44]`). The summaries carry the full V5 block (`usage` with calls/attempts/provider tokens/wall_s, `incomplete=false`, `degraded`, `turns`, `degraded_rate`, `degraded_reasons`, `conflict_retry`, `database`) plus `evaluation` and per-run `degradation`.

**Command + output (deterministic assembly).**
```
$ .venv/bin/python benchmarks/harness/ab_external.py --assemble-matrix benchmarks/results/external/ab-armB-d50/matrix-spec.json --matrix-out benchmarks/results/external/ab-armB-d50 --database neo4j
rc=0
$ python3 -c "...matrix-summary.json..."
arms 12 completed 12 failed 0 workers 1
arm names ['A_none_s42','A_none_s43','A_none_s44','B_det_s42','B_det_s43','B_det_s44','C_narr_s42','C_narr_s43','C_narr_s44','D_both_s42','D_both_s43','D_both_s44']
statuses {'completed'} incomplete []
eval per_arm keys ['A_none','B_det','C_narr','D_both'] pooled runs 12
deg per_arm keys ['A_none','B_det','C_narr','D_both'] pooled runs 12
```

---

## A3 — D22 prompt clause, manifest movement and falsifiable prediction verdict (M5)

**Claim.** The S1 prompt gains one clause capping `dialogue` to one short sentence and forbidding restating one's own earlier line; no schema/field/length change. The V1 manifest moved (`system_prompt_sha256` and mock S1 contexts changed; action/schema/S2/repair-text/fixture hashes did not).

**Where.** `src/socius_engine/orchestrator/turn.py:197` (`" Pole dialogue ogranicz do jednego krótkiego zdania i nie powtarzaj własnej wcześniejszej wypowiedzi."`), no change to `SpeakTo` (`dialogue` schema still `minLength 1`, `maxLength 1200`); prompt-manifest evidence `benchmarks/results/external/ab-d50-manifests/{base,new,eligibility}.json`; manifest tool `tools/prompt_manifest.py:444` (unchanged).

**Tests.** `tests/unit/test_d50_dialogue.py::test_d22_clause_is_in_the_system_prompt_and_schema_is_unchanged`.

**Prediction verdict vs the V3 base pre-run (`B_det`, seed 42, base `3764132` → treatment `7dfd6a2`; base summary had no `evaluation` block because it predates D50, so raw `metrics`/`degeneracy` are compared):**

| Predicted effect | Base `B_d50_base` s42 | Treatment `B_det_s42` | Pooled `B_det` (3 seeds) | Verdict |
|---|---|---|---|---|
| `six_gram_reuse` falls | `0.1138` | **`0.0`** | median `0.0` (min `0.0`, max `0.0354`) | **confirmed** (also below 10 % on every seed) |
| `truncated` turns fall | `8` (of 70 turns = 0.1143) | **`20`** (of 87 = 0.2299) | `81/355 = 0.2282` | **FAILED — rose** |
| events kept per turn rises | `12.71` (`890/70`) | **`14.70`** (`1279/87`) | `18.75` (`6655/355`) | **confirmed** |
| TTFT falls | p50 `3146` / p95 `8171` ms | **p50 `2341` / p95 `5873`** ms | median p50 `2886` / p95 `7331` ms | **confirmed** |

**Negative result / side effect (recorded, not hidden).** The clause is **not a clean win**: the truncated-turns prediction failed, and the prompt-side change is accompanied by a large increase in decision-level `dialogue` schema rejections (`Value error, dialogue requires action SPEAK_TO`: base 10 attempts → treatment seed42 `104`, seed43 `171`, seed44 `209`) and in degraded turns (`19/70 = 0.2714` base → `44/87 = 0.5057` seed42; pooled `B_det` `185/355 = 0.5211`). Per the gate rule I did **not** iterate the prompt mid-gate; the hypothesis that the single-sentence clause reduces truncation is falsified for this sample. `six_gram_reuse` did not stay above 10 %, so the specific "scenario-side" condition did not trigger, but the degradation/truncation side effect is reported as a negative result for D22.

---

## A4 — D21-a repeat gate (M6)

**Claim.** `_REPEAT_WINDOW_TICKS = 18` and `DIALOGUE_SIMILARITY_THRESHOLD = 0.65`; a repeat inside 18 ticks at similarity ≥ 0.65 is a **repairable rejection** costing one repair attempt (recorded via `_record_rejection` and `repetitions_blocked`), never an immediate degradation; no LLM-judged prose score and no schema change.

**Where.** `src/socius_engine/orchestrator/turn.py:72-73` (constants), `:636-660` (`_repeated_dialogue`), `:1075-1102` (call + `repetitions_blocked += 1` + repair instruction; check `:1086`).

**Tests (three pinned cases + repairable-rejection decision).** `tests/unit/test_d50_dialogue.py`:
`test_repeat_gate_constants_are_pinned_to_the_d50_policy`,
`test_older_937_similarity_pair_is_blocked_inside_the_window` (ratio 0.937, gap 12 blocked),
`test_b_d20_barris_t59_t71_pair_is_blocked` (ratio 0.746, gap 12 blocked),
`test_b_d20_kael_escalation_t64_t67_t70_is_not_blocked` (ratios < 0.65, all three pass),
`test_blocked_repeat_is_one_repairable_rejection_not_a_degradation` (blocked line → 1 repair attempt, `repetitions_blocked == 1`, `degraded is False`, admissible line commits).
Existing repeat-gate tests were updated to the new constants/window (`tests/unit/test_d20_repair.py`, `tests/unit/test_prompt_fixes.py`, `tests/unit/test_scripted_inference.py`).

**Recorded effect.** Pooled `repetitions_blocked` = `17` across the 12 arms (A_none 5, B_det 4, C_narr 1, D_both 7); every blocked line is a rejection/repair attempt, not a degraded-turn reason (the only `E_REPEATED_DIALOGUE` turn-level degradation in A_none_s43 is an exhausted repair, not the gate itself).

---

## A5 — Degradation reporting rule (D50-T4 / M7)

**Claim.** `degradation_from_summaries` reports per-arm×seed and pooled `degraded/turns` + `degraded_reasons`; transport reasons (`InferenceClientError`, `CapabilityError`, `E_EMPTY_RESPONSE`) are split into `transport_reasons`/`transport_degraded` and excluded from `reducible_*`; `transport_failures`/`transport_causes` copied from metrics; rates recomputed from summed counts (never averaged); baseline comparison to the recorded D70 treatment reducible rate `0.2188` with a `>5`-point margin sets `pooled_above_threshold`/`must_name_cause` but **never fails a run** (no numeric per-run threshold); deterministic/scripted runs use `assert_deterministic_zero`.

**Where.** `benchmarks/harness/metrics.py:125-128` (baseline `0.2188`, margin `0.05`, transport set), `:1736` (`_degradation_entry`), `:1787` (`_pool_degradation`), `:1818` (`degradation_from_summaries` with baseline/threshold policy and `deterministic_zero` rule), `:1907` (`assert_deterministic_zero`), `benchmarks/harness/ab_external.py:462-464` (per-arm summary `degradation`), `:1280-1291`/`:1378-1389` (matrix summary per-arm and pooled blocks).

**Tests.** `tests/unit/test_d50_evaluation.py::test_degradation_split_pooling_order_and_baseline_report` (transport split, exact pooled rates, exact 0.2688/0.2689 threshold boundary, `must_name_cause`, zero pass/fail fields), `test_assert_deterministic_zero`. Inline deterministic check:
```
$ .venv/bin/python - <<'PY'
... metrics_from_reports([synthetic WAIT turn]); assert_deterministic_zero(m)
deterministic degraded= 0 turns= 1
assert_deterministic_zero OK
```
Mock scripted benchmark re-stamp: `benchmarks/results/summary.csv` 30/30 rows `degraded=0`; `benchmarks/results/ablations/summary.csv` 30/40 rows are the unchanged non-activation ablations with `degraded=0` (the 10 `activation` ablation rows have pre-existing `degraded=1`, byte-identical in every non-stamp column to `main` before D50; that ablation deliberately forces every agent `ACTIVE` every tick and `consistency_ok=False`, unchanged by D50).

**Per-arm × seed degradation (from `matrix-summary.json`; `red` = reducible):**

| arm | seed | turns | degraded | rate | reducible | red. rate | transport | reducible reasons |
|---|---|---|---|---|---|---|---|---|
| A_none | 42 | 117 | 91 | 0.7778 | 91 | 0.7778 | 0 | E_SCHEMA_TYPE 45, E_STALE_SNAPSHOT 41, E_TASK_REQUIREMENT_UNMET 5 |
| A_none | 43 | 123 | 66 | 0.5366 | 66 | 0.5366 | 0 | E_SCHEMA_TYPE 36, E_STALE_SNAPSHOT 23, E_TASK_REQUIREMENT_UNMET 6, E_REPEATED_DIALOGUE 1 |
| A_none | 44 | 102 | 60 | 0.5882 | 60 | 0.5882 | 0 | E_SCHEMA_TYPE 28, E_STALE_SNAPSHOT 21, E_TASK_REQUIREMENT_UNMET 10, E_CYPHER_LEAK 1 |
| B_det | 42 | 87 | 44 | 0.5057 | 44 | 0.5057 | 0 | E_SCHEMA_TYPE 28, E_TASK_REQUIREMENT_UNMET 9, E_STALE_SNAPSHOT 6, E_TRUNCATED 1 |
| B_det | 43 | 132 | 63 | 0.4773 | 63 | 0.4773 | 0 | E_SCHEMA_TYPE 51, E_TASK_REQUIREMENT_UNMET 6, E_STALE_SNAPSHOT 3, E_TRUNCATED 3 |
| B_det | 44 | 136 | 78 | 0.5735 | 78 | 0.5735 | 0 | E_SCHEMA_TYPE 67, E_TASK_REQUIREMENT_UNMET 10, E_REF_UNKNOWN_AGENT 1 |
| C_narr | 42 | 124 | 65 | 0.5242 | 65 | 0.5242 | 0 | E_SCHEMA_TYPE 29, E_STALE_SNAPSHOT 26, E_TASK_REQUIREMENT_UNMET 10 |
| C_narr | 43 | 132 | 89 | 0.6742 | 89 | 0.6742 | 0 | E_SCHEMA_TYPE 58, E_STALE_SNAPSHOT 12, E_TASK_REQUIREMENT_UNMET 18, E_UNKNOWN_ACTION 1 |
| C_narr | 44 | 97 | 37 | 0.3814 | 37 | 0.3814 | 0 | E_SCHEMA_TYPE 7, E_STALE_SNAPSHOT 23, E_TASK_REQUIREMENT_UNMET 7 |
| D_both | 42 | 133 | 56 | 0.4211 | 56 | 0.4211 | 0 | E_SCHEMA_TYPE 41, E_TASK_REQUIREMENT_UNMET 13, E_TRUNCATED 2 |
| D_both | 43 | 140 | 65 | 0.4643 | 64 | 0.4571 | 1 (E_EMPTY_RESPONSE) | E_SCHEMA_TYPE 63, E_TASK_REQUIREMENT_UNMET 1 |
| D_both | 44 | 119 | 56 | 0.4706 | 55 | 0.4622 | 1 (E_EMPTY_RESPONSE) | E_SCHEMA_TYPE 50, E_STALE_SNAPSHOT 2, E_TASK_REQUIREMENT_UNMET 2, E_TRUNCATED 1 |

**Pooled per logical arm (from `matrix-summary.json`):**

| arm | runs | turns | degraded | degraded rate | reducible | reducible rate | transport degraded | transport failures | > D70 +5 pts? | named cause |
|---|---|---|---|---|---|---|---|---|---|---|
| A_none | 3 | 342 | 217 | 0.6345 | 217 | **0.6345** | 0 | 0 | yes | E_SCHEMA_TYPE 109 (decision-level `dialogue` on non-SPEAK actions; 132 `/dialogue` rejects in s42), E_STALE_SNAPSHOT 85 (concurrent agents' node-CAS/conflict retries), E_TASK_REQUIREMENT_UNMET 21 (delivery guard `t_seed_herbs`) |
| B_det | 3 | 355 | 185 | 0.5211 | 185 | **0.5211** | 0 | 0 | yes | E_SCHEMA_TYPE 146 (104/171/209 `dialogue requires action SPEAK_TO` attempts), E_TASK_REQUIREMENT_UNMET 25 (delivery guard), E_STALE_SNAPSHOT 9, E_TRUNCATED 4 |
| C_narr | 3 | 353 | 191 | 0.5411 | 191 | **0.5411** | 0 | 0 | yes | E_SCHEMA_TYPE 94, E_STALE_SNAPSHOT 61 (conflict retries 12–26 per run), E_TASK_REQUIREMENT_UNMET 35 |
| D_both | 3 | 392 | 177 | 0.4515 | 175 | **0.4464** | 2 (E_EMPTY_RESPONSE excluded) | 0 | yes | E_SCHEMA_TYPE 154, E_TASK_REQUIREMENT_UNMET 16, E_TRUNCATED 3, E_STALE_SNAPSHOT 2 |
| **all 12 pooled** | 12 | 1442 | 770 | 0.5340 | 768 | **0.5326** | 2 | 0 | yes | baseline `d70_treatment_reducible_rate=0.2188`, margin `0.05`, threshold `0.2688`, `pooled_delta=0.3138`, `pooled_above_threshold=true`, `must_name_cause=true`, `threshold_policy="reported, never enforced; no numeric per-run threshold fails a run"` |

Every pooled arm exceeds the D70 baseline + 5 points; the shared dominant cause is named above (the D22 prompt clause's decision-level `dialogue` schema rejections dominate `E_SCHEMA_TYPE`, plus existing delivery-guard/snapshot conflicts). This is reported as a finding/negative result, not hidden and not converted into a per-run threshold.

---

## A6 — V1 manifest pair + eligibility + V3 base pre-run (D50-T5)

**Manifest pair (V1, `tools/prompt_manifest.py manifest --s2 --fixture world/demo_v1.json`):**
- base: `benchmarks/results/external/ab-d50-manifests/base.json` — file sha256 `a373b9f429626cff757989fdf7330197bb8416f7548749b2875b4a99040c425d`; canonical manifest sha256 in eligibility `d0be97acb94218a39a5fcd90be73d7c4846a0967e93c30d79aeae22e7dad634d` (regenerated from `/tmp/d50-base` at `3764132`: `BASE_MATCH`).
- new: `benchmarks/results/external/ab-d50-manifests/new.json` — file sha256 `1bafb3d9626ac595e4af0a476fa44452a770fb9cd4a805541b13f57a13592ebe`; canonical manifest sha256 `9929721bfca2d4c164550d0c8835415b82938f0eb3800b02f601830c5d346a65` (regenerated from `7dfd6a2`: `NEW_MATCH`).
- eligibility: `benchmarks/results/external/ab-d50-manifests/eligibility.json` — `--activation-count 0 --measurement-gate`: `verdict: pair_required`, `pair_required: true`, `reasons: ["manifest_hash_changed","measurement_gate","no_prior_activation"]`, `changed_hashes: ["mock_context_sha256.repeat_turn_0","mock_context_sha256.repeat_turn_1","mock_context_sha256.repeat_turn_1_repair","mock_context_sha256.turn_0","mock_context_sha256.turn_0_repair","system_prompt_sha256"]`, `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`, `hashes_equal: false`. Activation count `0` is explicitly reported as a **negative result** (no prior recorded activation); no digest/dispatch semantics changed.
```
$ PYTHONPATH=src .venv/bin/python tools/prompt_manifest.py manifest --s2 --fixture world/demo_v1.json --out /tmp/d50-new-check.json && cmp -s /tmp/d50-new-check.json benchmarks/results/external/ab-d50-manifests/new.json && echo NEW_MATCH
NEW_MATCH
$ PYTHONPATH=/tmp/d50-base/src .venv/bin/python tools/prompt_manifest.py manifest --s2 --fixture /tmp/d50-base/world/demo_v1.json --out /tmp/d50-base-check.json && cmp -s /tmp/d50-base-check.json benchmarks/results/external/ab-d50-manifests/base.json && echo BASE_MATCH
BASE_MATCH
$ PYTHONPATH=src .venv/bin/python tools/prompt_manifest.py eligibility --base .../base.json --new .../new.json --activation-count 0 --measurement-gate --out /tmp/d50-elig-check.json && cmp -s /tmp/d50-elig-check.json .../eligibility.json && echo ELIG_MATCH
ELIG_MATCH
```

**V3 base pre-run (architect, recorded in `/tmp/d50-base/V3_BASE_PRERUN.md`; no drift of base `3764132`):**
- copied summary: `benchmarks/results/external/ab-armB-d50-base/summary.json` — `arm=B_d50_base`, `commit=37641322699983e2dc0710d4076210b91f41c644`, `dirty=false`, `reset_verified=true`, `seed=42`, `ticks=80/80`, `model_resolved={"id":"deepseek-flash","name":"DeepSeek-V4.1-Flash","owned_by":"deepseek"}`, `turns=70`, `degraded=19`, `degraded_rate=0.2714`, `degraded_reasons={"E_SCHEMA_TYPE":2,"E_STALE_SNAPSHOT":2,"E_TASK_REQUIREMENT_UNMET":15}`, `conflict_retry=3`, `incomplete=false`; command recorded in summary `uv run python benchmarks/harness/ab_external.py --arm B_d50_base --ticks 80 --seed 42 --capture-rejections --out benchmarks/results/external/ab-armB-d50-base` (`B_det` configuration: deterministic planner ON by base default, S2 OFF). Base summary has no `evaluation`/`degradation` blocks because the base code predates D50; raw `metrics`/`degeneracy`/`outcome` are used for the A3 comparison. Base manifest is the architect's `base.json` above, independently reproduced from `/tmp/d50-base` (HEAD `3764132`).

---

## A7 — Per-arm median / min–max across seeds (3 seeds, 80 ticks)

From `benchmarks/results/external/ab-armB-d50/matrix-summary.json` (`evaluation.per_arm` and `degradation.per_arm`; each arm has seeds `[42,43,44]`, runs 3). Values are `median [min–max]`.

**Evaluation / dialogue:**

| arm | turns | degraded | reducible rate | truncated | six_gram_reuse | events kept/turn | non_wait_turns | move_commits | speak_commits | stimulus_followups | thread_count | longest_thread | two-way threads | verified closures | claims | precision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_none | 117 [102–123] | 66 [60–91] | 0.5882 [0.5366–0.7778] | 15 [12–17] | 0.0 [0.0–0.0402] | 12.16 [10.04–16.34] | 69 [67–73] | 0 [0–2] | 27 [15–36] | 26 [15–36] | 6 [4–6] | 12 [4–14] | 3 [2–5] | 0 [0–1] | 6 [6–10] | 0.0 [0.0–0.1667] |
| B_det | 132 [87–136] | 63 [44–78] | 0.5057 [0.4773–0.5735] | 29 [20–32] | 0.0 [0.0–0.0354] | 18.57 [14.7–21.59] | 68 [55–77] | 6 [4–6] | 38 [18–51] | 38 [17–51] | 7 [5–9] | 14 [7–23] | 4 [3–5] | 0 [0–0] | 14 [10–15] | 0.0 [0.0–0.0] |
| C_narr | 124 [97–132] | 65 [37–89] | 0.5242 [0.3814–0.6742] | 9 [9–15] | 0.0204 [0.0093–0.0347] | 13.67 [13.24–15.45] | 76 [70–83] | 2 [0–5] | 35 [30–40] | 34 [29–40] | 5 [4–7] | 13 [11–25] | 4 [1–4] | 0 [0–1] | 10 [7–18] | 0.0 [0.0–0.1] |
| D_both | 133 [119–140] | 56 [56–65] | 0.4571 [0.4211–0.4622] | 35 [21–44] | 0.0121 [0.0086–0.0272] | 19.1 [18.95–20.22] | 72 [66–90] | 4 [2–4] | 57 [42–57] | 55 [42–55] | 9 [8–10] | 22 [16–25] | 5 [2–7] | 0 [0–0] | 7 [2–17] | 0.0 [0.0–0.0] |

**Metrics / usage / degradation:**

| arm | ttft_p50_ms | ttft_p95_ms | distinct_opener | repetitions_blocked | conflict_retry | transport_degraded | usage calls | total tokens |
|---|---|---|---|---|---|---|---|---|
| A_none | 2358 [2270–2909] | 5649 [4992–5655] | 0.5556 [0.4444–0.6] | 1 [0–4] | 24 [23–44] | 0 [0–0] | 250 [206–263] | 1294198 [1063006–1336355] |
| B_det | 2886 [2341–3124] | 7331 [5873–7851] | 0.2632 [0.1765–0.6667] | 1 [1–2] | 5 [0–9] | 0 [0–0] | 296 [195–311] | 1625992 [1052979–1734459] |
| C_narr | 2624 [2162–3037] | 6212 [5577–7039] | 0.4 [0.3667–0.7143] | 0 [0–1] | 23 [12–26] | 0 [0–0] | 246 [172–287] | 1288886 [842153–1464296] |
| D_both | 2816 [2619–3486] | 7037 [5746–10348] | 0.2456 [0.1579–0.3095] | 2 [0–5] | 0 [0–2] | 1 [0–1] | 285 [268–307] | 1541657 [1448584–1700977] |

Pooled across all 12 arms (`matrix-summary.evaluation.pooled`): runs 12, turns 1442, degraded 770 (rate 0.5340), reducible 768 (rate 0.5326), transport 2 (`E_EMPTY_RESPONSE`), `non_wait_turns=866` (rate 0.6006), `move_commits=35`, `arrival_errors=0`, `agents_in_transit_at_horizon=0`, `speak_commits=446`, `effect_changes=6`, `stimulus_followups=438`, `thread_count=80`, `threads_with_both_speakers=45`, `verified_task_closures=2`, `claims_completed_tasks=122`, `task_claim_precision=0.0164`, `repetitions_blocked=17`, `truncated=258`, `events_kept=23684`, `events_dropped=1874`.

---

## A8 — Honest reading (including negative results)

1. **D22 prompt clause is a mixed/negative result.** Against the contract base (`B_det` s42, same seed/config), `six_gram_reuse` fell `0.1138 → 0.0`, events kept per turn rose `12.71 → 14.70`, and TTFT fell (p50 `3146 → 2341`, p95 `8171 → 5873` ms). But **truncated turns rose** `8 → 20` (pooled `81/355 = 0.2282` vs base `8/70 = 0.1143`), and decision-level `dialogue` rejections exploded (`10 → 104/171/209` attempts for seeds 42/43/44), driving degraded rates above the D70 baseline (`B_det` pooled `185/355 = 0.5211` vs `0.2188`). The hypothesis that the single-sentence/no-restatement clause reduces truncation is falsified; it was not iterated mid-gate.
2. **Dialogue variety:** `six_gram_reuse` is below the 10 % threshold on every arm/seed (medians 0.0–2.04 %, max 4.02 %); distinct-opener ratio is highest for `A_none` (median 0.5556) and lowest for `D_both` (0.2456). So the expected cause of high 6-gram reuse is not present, but the prompt's other predicted benefits did not survive.
3. **Tasks:** across 1442 turns only **2** verified task closures vs **122** claims (`task_claim_precision = 0.0164`); no arm/seed shows a completed-task advantage — `B_det`/`D_both` have 0 verified closures in all three seeds (the two closures are `A_none_s43` and `C_narr_s42`). Claims are frequent (median 6–15 per run) and mostly unverified; `E_TASK_REQUIREMENT_UNMET` (delivery guard `t_seed_herbs`) is the dominant task refusal. This is a negative result for the planner/S2 task-completion hypothesis in this sample.
4. **Movement:** 35 committed `MOVE_TO`, 0 arrival errors, 0 in transit at horizon in every run (all moves resolved by tick 80); `B_det` (median 6) and `D_both` (median 4) move more than `C_narr` (2) and `A_none` (0); movement is live but sparse for 3 agents/80 ticks.
5. **Speech / consequence chains:** 446 committed `SPEAK_TO`, 438 `stimulus_followups` (almost every speech wakes its named addressee at T+1 — the D46 loop fires), 80 social threads, longest 25 ticks, 45 two-way threads; `D_both` has the most speech/threads (median 57 speaks, 9 threads, 22-tick longest), `A_none` the fewest (27 speaks, 6 threads). `effect_changes` is 6 (3 in `A_none_s43`, 3 in `C_narr_s42`), otherwise 0 — the D48 effect chain is rare in this sample.
6. **Arm comparison (medians):** `D_both` maximizes turns (133), speech (57), threads (9), longest thread (22) and has the lowest defensible degraded rate (reducible 0.4571); `C_narr` is close on turns/speech but has high snapshot conflicts (`E_STALE_SNAPSHOT 61` pooled); `B_det` has no closure advantage and the widest degraded spread; `A_none` has the highest degraded rate (0.6345) despite 0 transport failures. No arm is a clear overall winner in this single-provider, 3-seed sample; single-seed/single-provider numbers remain observability, and deterministic mechanism tests are the proof.
7. **External noise:** 3 arms had transient external crashes (SSL record-layer failure, proxy 502) on their first attempts and were replaced once each with identical config/seed (documented above); the 2 `E_EMPTY_RESPONSE` turns in `D_both_s43/s44` are counted as transport in the degradation report (excluded from reducible), and all 12 final summaries have `dirty=false`, `reset_verified=true`, 80/80 ticks.

---

## A9 — Regression checks (clean implementation + evidence tree)

**Commands and outputs** (run in the recorded worktree; code unchanged since `7dfd6a2`):
```
$ .venv/bin/ruff check .
All checks passed!
$ .venv/bin/ruff format --check .
223 files already formatted
$ MYPY_CACHE_DIR=/tmp/d50-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 50 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
1075 passed in 4.02s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d50_evaluation.py tests/unit/test_d50_dialogue.py tests/unit/test_ab_external.py tests/unit/test_ab_metrics.py tests/unit/test_d20_repair.py tests/unit/test_prompt_fixes.py -o addopts="" -q -p no:cacheprovider
88 passed in 0.49s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d70-shim .venv/bin/python -m pytest tests/integration -o addopts="" -q -p no:cacheprovider
152 passed in 14.45s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d70-shim .venv/bin/python -m pytest tests/concurrency -o addopts="" -q -p no:cacheprovider
6 passed in 6.01s
$ make audit
audit: 0 fail, 1 warn, 6 info
WARN thesis DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO budget ... INFO cli ... INFO compose ... INFO stub ...
```
The single `make audit` WARN is the documented TD-010 DOCX checkout-mtime artefact (worktree checkout stamps `tools/pages_to_docx.py` after the DOCX; identical on `main`; not a repo finding — no docs/thesis or DOCX edit in this gate). No `docs/thesis` link FAILs are present on this branch (`main` already includes `f688a3d`). After committing the evidence/artefacts, the two bench rows report `INFO bench stamped 7dfd6a2; only docs/artefacts changed since` (post-commit clean-tree `make audit` → `0 fail, 1 warn, 8 info`).

**Mock re-stamp at the implementation commit (D50-T5).** On the clean `7dfd6a2` tree (only ignored/untracked benchmark outputs present) I ran the deterministic mock benchmarks (env `PYTHONPATH=/tmp/d70-shim`, `NEO4J_DATABASE=neo4j`, container `7688`):
```
$ .venv/bin/socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ .venv/bin/socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
$ python3 - <<'PY'  # stamp + behavioural diff vs main
summary.csv 30 [('7dfd6a2605691d3b93d03e5f58e8a26567d85e42', 'False')]
ablations/summary.csv 40 [('7dfd6a2605691d3b93d03e5f58e8a26567d85e42', 'False')]
bench rows 30 30 diffs 0   # excluding commit/wall_s/dirty
abl rows 40 40 diffs 0     # excluding commit/wall_s/dirty
```
The re-stamp is behaviourally neutral (0 non-stamp diffs vs `main`) and all rows are `dirty=False`; commit stamps are `7dfd6a2` (the implementation commit), so after this evidence commit `make audit` treats them as `only docs/artefacts changed since`.

**Manifest / base / matrix reproducibility** (already shown in A2/A6): `NEW_MATCH`, `BASE_MATCH`, `ELIG_MATCH`, `arms 12 completed 12 failed 0`.

---

## A10 — Scope boundary

Changed files vs `main` on this branch (code commit `7dfd6a2` + evidence commit):
- `benchmarks/harness/metrics.py` (+606/-2) — D50 evaluation/degradation blocks (additive; existing keys untouched)
- `benchmarks/harness/ab_external.py` (+454/-15) — planner flag/matrix wiring, summary evaluation/degradation, deterministic matrix aggregation/assembly
- `src/socius_engine/orchestrator/turn.py` (+18/-11) — D22 prompt clause + D21-a constants/docstring
- `tests/unit/test_d50_evaluation.py` (new, 896 lines), `tests/unit/test_d50_dialogue.py` (new, 264 lines), plus compatibility updates in `tests/unit/test_ab_external.py`, `test_d20_repair.py`, `test_prompt_fixes.py`, `test_scripted_inference.py`
- benchmark artefacts/results: mock re-stamp `benchmarks/results/{summary,ablations/summary}.{csv,json}`, external arm summaries + `matrix-spec.json`/`matrix-summary.json` under `benchmarks/results/external/ab-armB-d50/`, copied V3 base summary `benchmarks/results/external/ab-armB-d50-base/summary.json`, manifest pair/eligibility under `benchmarks/results/external/ab-d50-manifests/` (gitignored traces not committed)
- `docs/engineering/AUDIT_ANSWERS.md` (this file)

No edit to `docs/engineering/TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `CLEANUP_ANSWERS.md`, `README.md`, `docs/thesis/**`, the DOCX, `world/**`, `automation/**`, `tools/**`, `Makefile`, `src/socius_engine/orchestrator/tick_engine.py` (already supports `enable_planner`), `domain/**`, `graph/**`, `inference/**`, or migrations. No digest-contract change, no dispatch change, no schema/field/length change, no world/fixture behaviour change, no D51/D52/D53+ feature; only the active D50 gate + its T5 evidence/artefacts were implemented. `git diff --check` is clean; no `.env`, traces, caches or generated benchmark output outside the gate's `ImplementerWrite` paths are committed.

**Task checklist:** D50-T1 (A1) ✅, D50-T2 (A2) ✅, D50-T3 (A3/A4) ✅, D50-T4 (A5) ✅, D50-T5 (A6–A9) ✅ — `Status: READY_FOR_AUDIT`.

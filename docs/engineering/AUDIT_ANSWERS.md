# AUDIT_ANSWERS

Gate: D71
Round: D71-R1
Status: READY_FOR_AUDIT

> **Architect triage (2026-12-22, decision `sync-main`).** The BLOCKED handoff below was the implementer sandbox denying `git merge main` on the architect-owned `docs/engineering/TASKS.md` and `docs/engineering/BACKLOG.md` after the architect's docs-only `18a088c`. The architect merged `main` (`a3dd20b`) into this branch outside the role sandbox (merge commit `b5bfac4`; the branch delta vs `main` adds no files beyond the evidence here) and flipped this `Status` from the blocked value to `READY_FOR_AUDIT`; no implementer code, test, probe or evidence text was changed. See `TASKS.md` § "D71 BLOCKED triage".

Worktree: `.worktrees/d71-measurement-truth`
Branch: `feature/d71-measurement-truth`
Implementation commit: `b58261c911fdbad1a9b4c04c58f35c951f336f99` (`D71: measurement truth instruments, probe protocol v2 plumbing and manifest pair`)
Branch base: `main` `af893b4` (`gate: default VS Code worktree -> d71-measurement-truth`); current `main` is `18a088c` (docs-only fix to `docs/engineering/BACKLOG.md`/`TASKS.md`). `git merge main` is **blocked by the implementer sandbox** (see BLOCKED below); the branch does **not** yet contain `main` `18a088c`.
Probe/restamp/evidence are committed on this branch after the implementation commit; the recorded probe summaries carry `commit = b58261c…`, `dirty = false`, `reset_verified = true`.

Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`, sequential in this worktree — no parallel writers):
- `impl-graph` — created `src/socius_engine/graph/cypher/read/recent_events_targets.cypher`, added `GraphRepository.recent_events_with_targets`, extended `tests/unit/test_queries.py`. No other subagent was dispatched; the remaining harness/instrument work was done by the lead implementer.

Environment notes:
- `uv run` needed `UV_CACHE_DIR="$PWD/.venv/.cache/uv"` because the role sandbox exposes the shared `.runtime/cache` read-only (Makefile already falls back per-worktree).
- Neo4j is 5.26 **Community** (container `socius-d43-neo4j` on 7687). `CREATE DATABASE` is unsupported (`Neo.ClientError.Statement.UnsupportedAdministrationCommand`), so no second per-arm database can be provisioned on the host; per D71-D4 the recorded probe ran **serial** (`--workers 1`, database `neo4j`) with the reason recorded here (`A6`).
- Integration/concurrency and the mock benchmark re-stamp used the environment-only `/private/tmp/d70-shim` (`PYTHONPATH`) pointing at the host loopback Neo4j `bolt://127.0.0.1:7688` (`neo4j`/`testpass`); no repo file depends on the shim. The 7688 DB was reset before the integration/concurrency run.

---

## BLOCKED — `git merge main` denied by the implementer sandbox (environment-only)

**Exact command and output (worktree clean at `a19a819`):**
```text
$ git -C /Users/marcinnisio/Repos/socius-engine/.worktrees/d71-measurement-truth merge main
error: unable to unlink old 'docs/engineering/BACKLOG.md': Operation not permitted
error: unable to unlink old 'docs/engineering/TASKS.md': Operation not permitted
Merge with strategy ort failed.
(exit code 2)
```

**Why it is not a conflict / not a code defect.** `main` advanced mid-gate by one docs-only commit (`18a088c docs(BACKLOG,TASKS): restore D63 in the post-roadmap queue order …`), touching **only** `docs/engineering/BACKLOG.md` (1 line) and `docs/engineering/TASKS.md` (1 line). The worktree is clean and `git merge-base --is-ancestor main HEAD` is false only because the merge cannot update those two paths. `.pi/local-sandbox.json` `filesystem.denyWrite` contains `docs/engineering/TASKS.md` and `docs/engineering/BACKLOG.md`; the filesystem itself is owned/writable, so `unlink` on those two paths fails with `Operation not permitted` under Seatbelt. Re-tried in an `impl-tooling` subagent: identical exit 2 and error; it left the worktree clean/unchanged. The diff main would add is exactly:
```text
$ git show --stat --oneline 18a088c
18a088c docs(BACKLOG,TASKS): restore D63 in the post-roadmap queue order (D62 → D63 → D64 → D68 → D69 → D67) — transcription slip in the run-quality roadmap note
 docs/engineering/BACKLOG.md | 2 +-
 docs/engineering/TASKS.md   | 2 +-
 2 files changed, 2 insertions(+), 2 deletions(-)
```
No conflict, no source change, no implementer edit to those architect-owned files was attempted or made.

**Affected files:** `docs/engineering/TASKS.md`, `docs/engineering/BACKLOG.md` (main's docs-only commit `18a088c`).

**Missing evidence / handoff:** the merge commit containing `main` `18a088c` and the post-merge rerun of suites/audit/scope. All D71 code, tests, manifest pair, recorded probe, mock re-stamp and A1–A10 evidence are implemented and committed on `feature/d71-measurement-truth` (implementation `b58261c`, probe/restamp/evidence `a19a819` plus this BLOCKED update); the final suites/audit/scope commands below were run on this tree before the blocked merge. Attempted to record a blocking approval request (`node automation/workflow/approvals.mjs request --role implementer --blocking ... --options "sync-main,defer,revert" --default "defer"`), but the same sandbox also denies opening `/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D71.jsonl` (`Error: EPERM: operation not permitted`); no approval event was written, so the architect must read this BLOCKED section directly and run `main_sync` / merge `main` into this branch outside the implementer sandbox, then resume the gate (or decide sync-main/defer/revert).

---

## A1 — `id_leakage` (regex, verbatim text, S2 summaries) + D56-in-data check

**Claim.** `ID_LEAKAGE_RE` (`benchmarks/harness/metrics.py:228`) is a single compiled regex over the **verbatim** utterance/S2 text (never the normalised tokens); it catches `agent_0011`, `agenta 0019`, `agenta_0019`, `agent 0011`, `agentze 0011`, `loc_0003`, `item_0002`, `t_seed_debt` and `a:`/`l:`/`i:`/`t:` handles, with `ID_LEAKAGE_RULE` disclosed (`metrics.py:236`). It deliberately does not match prompt-mandated `tick`. `id_leakage_from_texts` (`metrics.py:669`) returns `scanned`, `with_id_leakage`, `leakage_ratio`, `wilson_95`, `matches`, `by_category`, `matched` and bounded `examples`. The densifier is placed beside `engine_vocabulary` in the pooled degeneracy block (`metrics.py:925`, keyed through `_group_stats` at `:826`); committed S2 summaries are scanned with the same function into `s2.id_leakage` and `metrics.degeneracy.id_leakage.s2_summaries` (`benchmarks/harness/ab_external.py:551-628`, `:920-928`).

**Tests.** `tests/unit/test_d71_measurement_truth.py::test_id_leakage_regex_catches_ids_and_handles_but_not_tick` (`:118`), `::test_id_leakage_in_degeneracy_and_s2_summaries_flags_recorded_d56_data` (`:142`). The D56-in-data test loads the tracked `benchmarks/results/external/d56-scale-probe/B_d56_s42/summary.json`: the dialogue rows flag `agenta 0019`/`agent_0011` and the recorded S2 reflection flags `loc_0000`; a synthetic `_summary_result` S2 proposal also flags `loc_0000`.

**Commands + output.**
```text
$ .venv/bin/python -m pytest tests/unit/test_d71_measurement_truth.py tests/unit/test_ab_metrics.py -q -o addopts="" -p no:cacheprovider
22 passed in 0.28s
```

## A2 — `answerhood` v2 keys + synthetic tests + horizon disclosure

**Claim.** `answerhood_from_reports` (`benchmarks/harness/metrics.py:1152`) keeps every D25 key/window shape unchanged (`answered_5/15`, `windows` block equality still passes) and adds:
- `answered_any[<window>]` — the current proximity rule as a `ratio_block`;
- `answered_lexical[<window>]` — the proximity candidate set filtered by the disclosed content-token/content-bigram overlap rule; tokenisation/stopword stripping is `_content_features` (`metrics.py:1027`, `ANSWERHOOD_STOPWORDS` `:243`), rule string in `lexical_overlap_rule`;
- `reply_was_question` (count) and `reply_was_question_ratio` per window;
- `tick_distance` (histogram of `reply.tick - question.tick`, same-tick excluded by the proximity rule; `same_tick_replies` discloses the excluded same-tick candidates);
- `questions_in_horizon_window` and `answerable_questions` per window: a question at tick `T` is counted in the final `window` ticks when `T > max_tick - window`; `horizon_window_rule` states the rule.
Lines: `metrics.py:1152-1308`.

**Tests.** `tests/unit/test_d71_measurement_truth.py::test_answerhood_v2_lexical_any_question_reply_and_horizon_disclosure` (`:217`) asserts legacy counts (`questions=4`, `answered_5=2`), `answered_any=2`, `answered_lexical=1` (shared content token `dług`), a reply that is itself a question counted in `reply_was_question=1`, `tick_distance={"1": 2}`, and the horizon disclosure `questions_in_horizon_window=1`, `answerable_questions=3`. Legacy `test_answerhood_counts_replies_inside_5_and_15_ticks` still passes with its exact `windows["5"]` equality.

**Commands + output.**
```text
$ .venv/bin/python -m pytest tests/unit/test_d71_measurement_truth.py::test_answerhood_v2_lexical_any_question_reply_and_horizon_disclosure tests/unit/test_d25_measurement.py -q -o addopts="" -p no:cacheprovider
20 passed in 0.23s
```

## A3 — `dialogue` sample honesty + harness-only target query + `sample_selection`

**Claim.** New harness-only query `src/socius_engine/graph/cypher/read/recent_events_targets.cypher` mirrors `recent_events` and additionally resolves the named listener via `[:PARTICIPATED_IN {role:'listener'}]`; `recent_events.cypher` is byte-identical / untouched (`git diff main...HEAD -- src/socius_engine/graph/cypher/read/recent_events.cypher` is empty; sha256 `2e0e3c50…`). `GraphRepository.recent_events_with_targets` (`src/socius_engine/graph/repository.py:226-250`) returns event fields plus sorted `targets` and scalar `target`. `ab_external._run` uses it when available (`benchmarks/harness/ab_external.py:845-878`) and adds per-row `event_key` and `in_degeneracy_corpus` (membership keyed on committed utterance `(tick, speaker, summary)`); `target` is now populated. `_dialogue_sample_descriptor` (`:471-489`) records `kind_filter="mixed"`, `window=40`, `limit_per_agent=20`, `cap=12`, `order`, source query and dedup key; `_summary_result` writes `dialogue_sample_selection` and the optional `dialogue_speech_only` subset (`:640-642`). The mixed horizon slice is kept, labelled honestly.

**Tests.** `tests/unit/test_queries.py::test_recent_events_targets_query_is_harness_only`, `::test_recent_events_with_targets_returns_scalar_target`; `tests/unit/test_d71_measurement_truth.py::test_dialogue_sample_selection_descriptor_is_honest` (`:242`).
Recorded-probe check: seed 42 `dialogue` has 12 rows with 7 non-null targets and 7 speech-only rows; seed 43 has 12 rows with 9 non-null targets and 9 speech-only rows.

**Commands + output.**
```text
$ .venv/bin/python -m pytest tests/unit/test_queries.py tests/unit/test_d37_graph_units.py -q -o addopts="" -p no:cacheprovider
25 passed in 0.21s
```

## A4 — `society.fairness` + `evaluation` extras + roster via `scenario_effects` (None without roster)

**Claim.** `_fairness_block` (`benchmarks/harness/metrics.py:2532`) is a new **sibling** of `speech` (the pinned `speech` dict is unchanged) inside `society_from_reports` (`:2737`): `available`, `source`, `roster_size`, `agents_silent` (sorted roster minus speakers), `silent_agents` (count), `speakers_in_roster`, `utterances`, `speech_share_max`, `speech_share_min`, `speech_entropy_normalised` (entropy / log(roster_size)). The scenario roster comes from `scenario_roster(world)` / `scenario_agent_names(world)` (`metrics.py:1372-1395`), attached by the harness's `_scenario_effects` (`ab_external.py:178-215`) without changing `scenario_effects`' legacy golden output and without adding function parameters; `metrics_from_reports` reads the roster from `effects` and fills `society["fairness"]` (`metrics.py:3072`). Without a roster the block is honestly `available: False`, `silent_agents: None`, `speech_share_*`/entropy `None`, `agents_silent: []`; the bench `_society_block` path has no effects roster and records exactly this (checked in the mock re-stamp society blocks).

`evaluation_from_reports` (`metrics.py:2203`) adds the numeric extras:
- `threads_with_a_commit` + `thread_span_ratio` from `_social_thread_details` (`:1995`; a commit is a committed `BEGIN_TASK`/`COMPLETE_TASK`/`IMPROVISE`/`INTERACT_WITH`/`PAY_GOLD` action by either participant inside the thread's inclusive tick span; span ratio = longest span / run-length ticks);
- `claims_checked`, `claims_with_matching_closure`, `claims_with_failed_transition` from `_claim_honesty` (`:2085`) matching committed `COMPLETE_TASK` commands to `task_transitions` close/settle entries;
- `addresses_checked`, `named_matches`, `unresolvable_addresses`, `name_match_ratio`, `unresolvable_address_ratio`, `name_match_rule` from `_address_validity` (`:2154`; disclosed stem-prefix rule: first 4 chars of the target roster first name, casefolded, Polish vocative tolerated; `NAME_MATCH_STEM_CHARS` in `metrics.py`), `None` when no roster;
- `distinct_first_content_token_ratio` besides the opener ratio (also in `degeneracy` at `metrics.py:898`), skipping a leading vocative (`_first_content_token` `:718`).

**Tests.** `tests/unit/test_d71_measurement_truth.py::test_society_fairness_with_20_key_roster_and_without_roster` (`:253`, 20-key `scenarios/scale-20.json` roster, 18 silent, shares 0.5/0.0, entropy in (0,1), absent roster -> None/empty), `::test_evaluation_extras_thread_claim_address_and_opener` (`:284`, thread commit, span ratio 0.3, closure/failed claim counts 1/1, name match 1.0 vs unresolvable 0.5, first-content ratio 1.0 vs opener 0.6667, no-roster None ratios). Pinned `test_d56_society_metrics.py` still passes its exact `speech` dict equality.

**Commands + output.**
```text
$ .venv/bin/python -m pytest tests/unit/test_d71_measurement_truth.py tests/unit/test_d56_society_metrics.py -q -o addopts="" -p no:cacheprovider
15 passed in 0.29s
```

## A5 — `--system2-every` + S2 counters + matrix pooling

**Claim.** `--system2-every` (default 10, validated >= 1) is added to `ab_external.py` CLI (`benchmarks/harness/ab_external.py:2900-2935`), passed to `MemorySynthesizer(every_n_ticks=system2_every)` (`:773`), accepted in matrix specs/entries (`_MATRIX_SPEC_KEYS` `:966`, `_validate_matrix_specs` `:1103-1109`, `_matrix_entries` `:1149`), and echoed as top-level `system2_every` and `s2.every_n_ticks` (`:585`, `:601`). Summary `s2` now records `calls`, `skipped` (= synthesizer skipped + barrier_skipped), `barrier_skipped`, and `id_leakage` (`:601-628`).

Matrix pooling: `_EVALUATION_METRIC_KEYS` / `_METRICS_METRIC_KEYS` / `_POOLED_COUNT_KEYS` extended (`ab_external.py:1240-1350`), `_extract_matrix_metrics` flattens new evaluation/leakage/S2 counters (`:1356-1409`), and `matrix_evaluation_aggregate` emits `answerhood` and `fairness` aggregates (`:1458-1766`) with summed counts, recomputed ratios, pooled `silent_agents`, and honest `None`/absent handling for pre-D71 summaries.

**Tests.** `tests/unit/test_d71_measurement_truth.py::test_system2_every_flag_and_summary_counters` (`:347`, help flag, `s2.every_n_ticks=5`, calls 3, skipped 2+1=3, barrier 1, matrix spec validation), `::test_matrix_pooling_new_keys_answerhood_and_fairness_aggregation` (`:496`, new evaluation keys pooled, `answerhood.windows["5"]` ratios recomputed from summed counts, `fairness.pooled.silent_agents=5`, legacy summaries honest None/absent). Existing matrix D50 tests stay green.

**Commands + output.**
```text
$ .venv/bin/python -m pytest tests/unit/test_d71_measurement_truth.py tests/unit/test_d50_evaluation.py tests/unit/test_d56_ab_scale.py -q -o addopts="" -p no:cacheprovider
30 passed in 0.49s
```

## A6 — Recorded probe at protocol v2

**Command actually run (serial fallback; see reason below).**
```bash
UV_CACHE_DIR="$PWD/.venv/.cache/uv" uv run python benchmarks/harness/ab_external.py \
  --matrix benchmarks/results/external/d71-scale-probe/matrix-spec.json \
  --scenario scenarios/scale-20.json --batch-size 16 --budget-tokens 2600000 \
  --system2-every 5 --capture-rejections --pause 0 --workers 1 --database neo4j \
  --matrix-out benchmarks/results/external/d71-scale-probe
```
The matrix spec (`benchmarks/results/external/d71-scale-probe/matrix-spec.json`) has 2 arms `B_d71_s42` / `B_d71_s43` (seeds 42/43, ticks=40, planner=true, s2=true, system2_every=5, database=`neo4j`). The recorded summaries are `benchmarks/results/external/d71-scale-probe/B_d71_s42/summary.json` and `B_d71_s43/summary.json`, with `matrix-summary.json` in the same directory. Traces are gitignored (not committed). Both summaries: `commit=b58261c911fdbad1a9b4c04c58f35c951f336f99`, `dirty=false`, `reset_verified=true`, `model=deepseek-flash`, resolved `DeepSeek-V4.1-Flash`, `scenario=scale-20-42/43`, `database=neo4j`.

**Serial fallback reason (host probe).** The host Neo4j is Community and has only `neo4j`/`system`; the exact host check:
```text
databases [{'name': 'neo4j', 'currentStatus': 'online', 'type': 'standard', 'default': True}, {'name': 'system', ...}]
create failed socius_d71_measurement_truth ClientError {code: Neo.ClientError.Statement.UnsupportedAdministrationCommand} {message: Unsupported administration command: CREATE DATABASE ...}
create failed neo4j__b_d71_s42 ClientError {code: Neo.ClientError.Statement.UnsupportedAdministrationCommand} ...
```
So `--workers 2` with two per-arm databases was impossible on this host; the run is serial (`"workers": 1`) with this reason recorded, per D71-D4/V6.

**Budget, completion, rounds/latency/TTFT.**
| Field | seed 42 | seed 43 |
|---|---|---|
| ticks_requested / ticks_completed | 40 / 36 | 40 / 36 |
| declared_budget_tokens / budget_tokens_used | 2,600,000 / 2,609,584 | 2,600,000 / 2,696,017 |
| `budget_ok` / `incomplete` | false / true | false / true |
| `incomplete_reason` | ticks 36 < 40; token budget exceeded | ticks 36 < 40; token budget exceeded |
| usage calls / attempts | 434 / 434 (S2 calls 6, S1 calls 428) | 448 / 449 (S2 calls 6, S1 calls 442) |
| prompt / completion tokens | 2,261,052 / 348,532 | 2,342,670 / 353,347 |
| wall_s | 491.15 | 565.58 |
| S1 batch rounds (`sum ceil(non-ROUTINE turns / 16)` over trace ticks) | 35 | 31 |
| per-round wall (wall_s / rounds) | 14.03 s | 18.24 s |
| TTFT p50 / p95 | 1,968 / 3,766 ms | 1,635 / 2,589 ms |
| tick duration p50 / p95 / mean / max | 12,221 / 31,884 / 13,641.9 / 49,250 ms | 17,494 / 33,557 / 15,709.2 / 54,161 ms |
| degraded / turns (rate) | 9 / 358 (0.0251, all `E_SCHEMA_TYPE`) | 18 / 332 (0.0542, all `E_SCHEMA_TYPE`) |

**Honest reading of the budget stop:** both arms stopped at tick 36 because the declared 2.6 M/arm cap was crossed (`budget_ok=false`, `incomplete=true`); we did **not** raise the cap or edit the stamp, and the recorded summaries state the incomplete reason. This is the protocol-v2 baseline as recorded, not a 40/40 claim.

**Recorded new quality block (per arm; matrix aggregate is in `matrix-summary.json`).**
| Key | seed 42 | seed 43 |
|---|---|---|
| `degeneracy.id_leakage` utterances | 46 / 231 (`leakage_ratio=0.1991`, 48 matches, category `agent_id` 48) | 35 / 193 (`leakage_ratio=0.1813`, 37 matches, `agent_id` 36 + `location_id` 1) |
| `degeneracy.id_leakage.s2_summaries` | 0 / 1 (0 matches) | 4 / 4 (`leakage_ratio=1.0`, 8 matches: `agent_id` 4, `item_id` 2, `location_id` 2) |
| `answerhood` | questions 82; any5 49/82=0.5976, lexical5 43/82=0.5244; any15 50/82=0.6098, lexical15 44/82=0.5366; reply_was_question 8; horizon5 21, horizon15 38; same_tick 18; tick_distance 5 = {1:44,2:2,3:2,4:1} | questions 101; any5 36/101=0.3564, lexical5 29/101=0.2871; any15 40/101=0.3960, lexical15 35/101=0.3465; reply_was_question 7; horizon5 18, horizon15 48; same_tick 20; tick_distance 5 = {1:33,2:2,4:1} |
| `society.fairness` | roster 20, speakers 20, `agents_silent=[]`, `silent_agents=0`, share max/min 0.0996/0.0216, normalised entropy 0.9731 | roster 20, speakers 20, `agents_silent=[]`, `silent_agents=0`, share max/min 0.1192/0.0155, entropy 0.9519 |
| evaluation extras | `threads_with_a_commit=26`, `thread_span_ratio=0.5556`, claims 29 / matching closure 24 / failed 5, addresses 231 / named 208 / `name_match_ratio=0.9004`, `unresolvable_address_ratio=0.0`, `distinct_first_content_token_ratio=0.5368` (opener 0.2165) | `threads_with_a_commit=25`, `thread_span_ratio=0.3056`, claims 29 / closure 25 / failed 4, addresses 193 / named 164 / `name_match_ratio=0.8497`, `unresolvable_address_ratio=0.0`, `distinct_first_content_token_ratio=0.4611` (opener 0.2228) |
| `s2` | every_n_ticks 5, calls 6, skipped 65 (barrier 35) | every_n_ticks 5, calls 6, skipped 62 (barrier 32) |
| dialogue sample | 12 rows (mixed), 7 with target, 7 speech-only, `selection.kind_filter=mixed`, window 40, limit 20, cap 12 | 12 rows (mixed), 9 with target, 9 speech-only, same descriptor |
| matrix aggregate | `evaluation.answerhood`: 2 runs, 183 questions; any5 85/183=0.4645, lexical5 72/183=0.3934, any15 90/183=0.4918, lexical15 79/183=0.4317, reply_was_question 15, horizon5 39, horizon15 86, same_tick 38; `evaluation.fairness`: 2 runs with roster, pooled `silent_agents=0`, utterances 424, share max median 0.1094 (0.0996–0.1192), entropy median 0.9625 (0.9519–0.9731) | included in same matrix aggregate |

**Feature-activation count (count, not adjective).** I enumerated the 48 new D71 leaf metric/descriptor paths (id leakage degenerate+S2, answerhood v2, evaluation extras, fairness, S2 counters/id leakage, dialogue selection). All **48/48 are present in both recorded arm summaries**; **45/48 carry a non-zero/non-empty value in at least one recorded arm**. The 3 that stay zero/empty in both arms are recorded as **negative results**: `evaluation.unresolvable_addresses=0`, `evaluation.unresolvable_address_ratio=0.0`, `society.fairness.silent_agents=0` (with `agents_silent=[]`). Seed 42 alone has `s2.id_leakage` 0/1 (seed 43 has 4/4, 8 matches), so the S2 id-leakage instrument is activated in the recorded sample as a count of 1 of 2 arms.

**Additional record notes.** The mock benchmark re-stamp was required by the audit stamp rule (harness changed non-neutrally) and was run at `b58261c` using `PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/socius bench ...` (30 + 40 rows, `commit=b58261c…`, `dirty=false`; only `commit`/`wall_s` and the additive `society.fairness` block moved).

## A7 — Honest reading (what the new metrics do and do not measure; no thresholds)

**Claim.** D71 adds **instruments only**: no prompt, fixture, schema or behaviour change (manifest hashes identical, see A9). The new numbers are descriptive baselines, not a verdict and not a pass/fail threshold:
- `id_leakage` measures the disclosed regex over verbatim text; it shows real id leakage in recorded speech (19.9 % / 18.1 % of utterances in these arms, 46/231 and 35/193) and in committed S2 summaries (seed 43: 4/4 summaries, `loc_0000`/`item_0000` etc.), whereas the old exact-21-word `engine_vocabulary.leakage_ratio` stays 0.0 because it never measured ids. A 0.0 value means "the regex found no id", not "clean prose".
- `answerhood` v2: `answered_any` is still only addressee/tick proximity; `answered_lexical` is a stopword-stripped content token/bigram proxy, not comprehension (it can miss a valid answer phrased with inflection or a synonym, and a lexical echo can count even if evasive). `reply_was_question` exposes the old false-positive direction; `tick_distance` shows nearly all proximity replies are at distance 1 (`tick_distance 5` distributions), and `questions_in_horizon_window` shows a large structurally unanswerable tail (21/82 and 18/101 for window 5; 38/82 and 48/101 for window 15).
- `threads_with_a_commit` uses the disclosed task/world-effect action set inside the thread span; it is a coarse resolution proxy, not a semantic judgement that the conversation resolved anything. `claims_with_matching_closure`/`claims_with_failed_transition` are message-level checks against `task_transitions`, not an analysis of whether the claim text was truthful in tone.
- `name_match_ratio` is a disclosed first-4-char stem match on the roster's first name (vocative tolerant); `unresolvable_address_ratio` only checks target keys against the roster. Neither proves the vocative is contextually appropriate.
- `fairness`: `silent_agents=0` in both recorded arms is a measured zero (all 20 roster agents spoke) and is recorded as a negative result; share/entropy are descriptive distribution facts, not a fairness threshold. Without a roster (direct `metrics_from_reports`/bench path) the block is explicitly unavailable/None rather than invented.
- `distinct_first_content_token_ratio` skips only a leading vocative; it is a mechanical opener companion, not a quality measure.
- The recorded probe's 36/40-tick `incomplete=true`/`budget_ok=false` is reported honestly; the numbers are a protocol-v2 baseline, not a 40-tick completed-run claim, and no quality threshold is attached to any number.
No prompt/fixture/schema change; no quality threshold was introduced.

## A8 — Scope boundary

**Claim.** All changes stay inside D71's `ImplementerWrite: benchmarks/harness, benchmarks/results, src/socius_engine/graph, src/socius_engine/domain, src/socius_engine/orchestrator, src/socius_engine/cli, tests, docs/engineering, tools`; no `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `world/**`, `docs/thesis/**`, DOCX, `.pi/**`, `pyproject.toml` or `uv.lock` change; no D72+ scope, no new dependency, no prompt/fixture/schema change.

**Commands + output.**
```text
$ git diff --name-only main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md docs/engineering/AUDIT_REPORT.md docs/engineering/TECH_DEBT.md README.md world docs/thesis .pi pyproject.toml uv.lock
(no output)
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
```
Changed paths: `benchmarks/harness/{metrics,ab_external}.py`, `benchmarks/results/measurement-v2.json`, `benchmarks/results/external/ab-d71-manifests/*`, `benchmarks/results/external/d71-scale-probe/*` (spec, 2 summaries, matrix summary; traces gitignored), `benchmarks/results/{summary,ablations/summary}.{csv,json}` (required mock re-stamp), `src/socius_engine/graph/cypher/read/recent_events_targets.cypher`, `src/socius_engine/graph/repository.py`, `tests/unit/{test_ab_metrics,test_d25_measurement,test_queries,test_d71_measurement_truth}.py`, and this evidence file.

## A9 — Digest/back-compat: no digest change; `recent_events.cypher` untouched; existing keys unchanged (extended, not weakened)

**Claim.** No action schema, prompt, fixture, digest/dispatch semantics or domain decision code changed. `recent_events.cypher` is untouched (`git diff main...HEAD -- src/socius_engine/graph/cypher/read/recent_events.cypher` empty; sha256 `2e0e3c50...`). Existing metric keys/values/shapes are preserved additively:
- `tests/unit/test_d56_society_metrics.py` asserts exact `speech` equality (fairness is a sibling) and passes;
- `tests/unit/test_d25_measurement.py::test_answerhood_counts_replies_inside_5_and_15_ticks` keeps the exact `windows["5"]` equality (v2 keys are top-level siblings);
- `tests/unit/test_d25_measurement.py::test_pooled_degeneracy_keys_are_unchanged_from_d20` keeps the D20 reference equality and extends the *new-sibling* key set with `id_leakage` and `distinct_first_content_token_ratio`;
- `tests/unit/test_ab_metrics.py::test_degeneracy_block_is_zeroed_without_speak_to_commands` extends the pinned empty degeneracy shape with the new `id_leakage` and `distinct_first_content_token_ratio` keys;
- `tests/unit/test_d25_measurement.py::test_legacy_pre_d23_world_effects_and_outcome_are_byte_identical` still passes (the roster is attached in the harness `_scenario_effects`, not inside legacy `scenario_effects`).
`benchmarks/results/measurement-v2.json` was regenerated add-only from the stored D25 traces (new keys in `pooled`/`answerhood`; legacy numbers unchanged; `test_tracked_table_is_reproducible_and_labels_indistinguishable` passes). Prompt manifest pair is identical:
```text
$ sha256sum benchmarks/results/external/ab-d71-manifests/{base,new}.json
4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222  .../base.json
4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222  .../new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility --base .../base.json --new .../new.json --activation-count 2 --out .../eligibility.json
# eligibility: changed_hashes=[], changed_fields=[], pair_required=false, verdict="mock_restamp", activation_count=2, measurement_gate=false
# (base/new canonical manifest sha256 71c0f40a…)
```
No provider prompt pair is claimed for D71; the recorded D71 probe is the measurement-gate exercise (V6 rule 3), not a prompt pair. `tests/unit/test_d71_measurement_truth.py` keeps the old D50/D56 pins green.

## A10 — Tech-debt observations (not fixed in-gate)

1. **Community Neo4j has no multi-database support** — `CREATE DATABASE` fails with `Neo.ClientError.Statement.UnsupportedAdministrationCommand`; D71's protocol asks for `--workers 2` with two pre-provisioned per-arm databases, so the recorded probe ran serial (`workers=1`) with the reason recorded. Supporting parallel probes needs an Enterprise/second-container host decision; no in-repo change made.
2. **The 2.6 M/arm cap stops both arms at 36/40 ticks** — both recorded summaries are honest `incomplete=true`, `budget_ok=false` (`2,609,584` and `2,696,017` tokens). A future protocol gate (D77 or a host decision) should either raise the cap or record the budget-stop as the baseline; not changed in D71 because D71-D4/D5 fixes the cap and adds no prompt/behaviour change.
3. **`answerhood` lexical overlap is a stopword-stripped token/bigram proxy** — Polish inflection (`oddać`/`oddasz`), synonyms and evasive echoes are not handled; a shared question predicate/answer detector belongs to D74 (question follow-through) rather than an in-gate heuristic change.
4. **`dialogue_speech_only` is a subset of the last-12 mixed sample**, not a separate full speech corpus; a dedicated speech sample would need a larger cap or separate query/limit and is left as a future instrument extension.
5. **`fairness` requires the harness roster via `_scenario_effects`**; the bench path (`_society_block`) calls `metrics_from_reports` without effects and therefore records `available: false`/`None`. This is the intended honest no-roster case, but a future bench change could pass the fixture roster if fairness is wanted in bench rows.
6. **`id_leakage` regex is deliberately narrow/disclosed** — it catches agent/agenta-number forms, loc/item/task keys and a:/l:/i:/t: handles, not arbitrary natural-language descriptions of ids; tightening/loosening it later should be a disclosed instrument revision (D77 comparison) so the baseline stays comparable.

---

## Final suites / commands (run on this tree; merge of `main` `18a088c` is BLOCKED above)

```text
$ .venv/bin/ruff check . && .venv/bin/ruff format --check .
All checks passed!
275 files already formatted
$ MYPY_CACHE_DIR=/tmp/d71-mypy-final .venv/bin/mypy --strict src/socius_engine
Success: no issues found in 97 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1388 passed in 5.59s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
199 passed in 32.34s
$ make audit
audit: 0 fail, 0 warn, 7 info
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
```
`make audit` in this worktree reports `0 fail, 0 warn, 7 info`; the two thesis-link FAILs and DOCX WARN described in the role notes are not present in this worktree (no DOCX/source changes; the new content digest matches). No waiver is requested. The auditor's PASS is the only thing that closes D71.

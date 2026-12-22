# AUDIT_REPORT

Gate: D71
Commit: ffa7f1dbd1222934ecc5bb6870051b9da0a81be6
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 131 — independent **feature audit of D71** (measurement truth + probe protocol v2, run-quality
> roadmap #1) on `feature/d71-measurement-truth`. Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D71`, `Lifecycle: feature`, `Worktree:
> .worktrees/d71-measurement-truth`, `Branch: feature/d71-measurement-truth`), resolved with
> `automation/workflow/gate-root.sh --status` (`Gate: D71`, `Lifecycle: feature`, `Contains main:
> yes`, `Clean: yes`). All evidence was read and all tests were run in the recorded worktree;
> `main`'s older `AUDIT_REPORT.md` was not audited or reused. `TASKS.md` records no waiver and the
> D71-D5 contract is explicitly manifest-neutral (`mock_restamp`, no provider prompt pair); no
> `Waiver:` anchor is needed.
>
> Audited branch HEAD `ffa7f1dbd1222934ecc5bb6870051b9da0a81be6` (implementation commit
> `b58261c911fdbad1a9b4c04c58f35c951f336f99`, probe/restamp/evidence `a19a819`, architect
> sync-main merge `b5bfac4`, triage `ffa7f1d`). `main` is
> `a3dd20bf2fa12a189ca6a9b0b57cc0f4515d2f21`; it is the merge-base and an ancestor of HEAD
> (`git merge-base --is-ancestor main HEAD` → exit 0). Read-only audit: only this report was written
> and committed; no `src/`, `tests/`, `benchmarks/`, `world/`, `automation/`, `tools/`, `Makefile`,
> DOCX, thesis, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md` or `AUDIT_ANSWERS.md` file was
> edited; nothing was merged or pushed.

## Verdict
PASS

D71 adds only instruments and plumbing (no prompt, fixture, schema or engine behaviour change). Every
D71-D1..D5 requirement was verified in the worktree with a test that fails if the code is removed,
the recorded probe is committed with honest budget/completion flags, and the full quality gate is
green (`make audit` 0 fail, ruff, strict mypy, 1388 unit/contract/e2e, 199 integration/concurrency).

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d71-measurement-truth` (matches `TASKS.md`) |
| Branch | `feature/d71-measurement-truth` |
| HEAD | `ffa7f1dbd1222934ecc5bb6870051b9da0a81be6` |
| Implementation commit | `b58261c911fdbad1a9b4c04c58f35c951f336f99` (code unchanged between `b58261c` and HEAD) |
| `main` (merge-base) | `a3dd20bf2fa12a189ca6a9b0b57cc0f4515d2f21` |
| Worktree status | clean (`git status --porcelain` empty at handoff); contains `main` |
| Diff vs `main` | 21 files: `benchmarks/harness/{metrics,ab_external}.py`, benchmark result/manifest/probe artefacts, `docs/engineering/AUDIT_ANSWERS.md`, `src/socius_engine/graph/{repository.py,cypher/read/recent_events_targets.cypher}`, 4 unit test files |
| Approvals pending | `node automation/workflow/approvals.mjs pending --gate D71` → `approvals: none (pending, gate D71)` |
| Waiver | none (manifest-neutral / measurement gate) |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract/worktree resolution | PASS | `automation/workflow/gate-root.sh --status` → `Gate: D71`, `Lifecycle: feature`, `Branch: feature/d71-measurement-truth`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d71-measurement-truth`, `HEAD: ffa7f1d`, `Contains main: yes`, `Clean: yes`. `git merge-base --is-ancestor main HEAD` → exit 0. |
| A1 — `id_leakage` instrument | PASS | `ID_LEAKAGE_RE` (`benchmarks/harness/metrics.py:228`) is a single regex over verbatim text with a disclosed rule (`:236`); `id_leakage_from_texts` (`:669`) returns counts/ratio/Wilson/matched/bounded examples; placed beside `engine_vocabulary` in degeneracy (`:925`) and S2 summaries (`benchmarks/harness/ab_external.py:551-628`, `:920-928`). Tests `test_d71_measurement_truth.py::test_id_leakage_regex_catches_ids_and_handles_but_not_tick` and `::test_id_leakage_in_degeneracy_and_s2_summaries_flags_recorded_d56_data` pass; the D56-in-data test flags recorded `agenta 0019` / `agent_0011` and S2 `loc_0000`. Recorded D71 probe: 46/231 (0.1991) and 35/193 (0.1813) utterances; S2 1/1 (seed 42, 0 matches) and 4/4 (seed 43, 8 matches). |
| A2 — `answerhood` v2 | PASS | `answerhood_from_reports` (`metrics.py:1152-1308`) preserves every D25 key/window shape and adds `answered_any`, `answered_lexical` with `lexical_overlap_rule`, `reply_was_question`, `tick_distance`, `same_tick_replies`, `questions_in_horizon_window` / `answerable_questions` with `horizon_window_rule`. Test `test_answerhood_v2_lexical_any_question_reply_and_horizon_disclosure` passes (legacy `questions=4`, `answered_5=2`; `answered_any=2`, `answered_lexical=1`, `reply_was_question=1`, `tick_distance={"1":2}`, horizon `1`/`answerable=3`). Legacy D25 exact `windows["5"]` test remains green. |
| A3 — dialogue sample honesty + target query | PASS | New harness-only `src/socius_engine/graph/cypher/read/recent_events_targets.cypher` resolves the listener via `PARTICIPATED_IN {role: 'listener'}`; `GraphRepository.recent_events_with_targets` (`repository.py:230-254`) returns sorted `targets` + scalar `target`; `recent_events.cypher` is byte-identical (`git diff main...HEAD -- …/recent_events.cypher` empty). Harness uses it (`ab_external.py:845-878`), adds per-row `event_key`/`in_degeneracy_corpus`, descriptor `_dialogue_sample_descriptor` (`:471-489`) and `dialogue_sample_selection` / `dialogue_speech_only` (`:640-642`). Tests `test_queries.py::test_recent_events_targets_query_is_harness_only`, `::test_recent_events_with_targets_returns_scalar_target` and `::test_dialogue_sample_selection_descriptor_is_honest` pass. Recorded summaries: 12 rows each, 7/9 non-null targets, 7/9 speech-only rows, all rows carry `event_key` and `in_degeneracy_corpus`. |
| A4 — `society.fairness` + `evaluation` extras | PASS | `_fairness_block` (`metrics.py:2532`) is a sibling of the pinned `speech` dict (speech keys unchanged, `fairness` not inside speech) with `available`, roster size, `agents_silent`, `silent_agents`, shares and normalised entropy; roster arrives through the effects descriptor via `scenario_roster`/`scenario_agent_names` (`:1372-1395`, attached by `ab_external._scenario_effects:208-214` without adding parameters or changing legacy `scenario_effects`), and no-roster results are honest `available=false`/`None`/empty. `evaluation_from_reports` adds `threads_with_a_commit`, `thread_span_ratio`, `claims_checked`/`claims_with_matching_closure`/`claims_with_failed_transition`, `addresses_checked`/`named_matches`/`unresolvable_addresses`/`name_match_ratio`/`unresolvable_address_ratio` + disclosed `name_match_rule`, and `distinct_first_content_token_ratio` (`:1995-2408`). Tests `::test_society_fairness_with_20_key_roster_and_without_roster` (20-key roster, 18 silent, shares 0.5/0.0, entropy in (0,1), no roster → None/empty) and `::test_evaluation_extras_thread_claim_address_and_opener` pass; pinned `test_d56_society_metrics.py` speech equality stays green. |
| A5 — `--system2-every`, S2 counters, matrix pooling | PASS | CLI flag `--system2-every` default 10 with `>= 1` validation (`ab_external.py:2900-2935`), passed to `MemorySynthesizer(every_n_ticks=...)` (`:773`), accepted in matrix specs (`_MATRIX_SPEC_KEYS:966`, validation `:1103-1109`, entries `:1149`) and echoed as `system2_every` + `s2.every_n_ticks`. Summary records `s2.calls`, `s2.skipped` (skipped + barrier_skipped), `s2.barrier_skipped`, `s2.id_leakage` (`:585-628`). Pooling extends `_EVALUATION_METRIC_KEYS`/`_METRICS_METRIC_KEYS`/`_POOLED_COUNT_KEYS` and adds `_aggregate_answerhood` (`:1458`) + `_aggregate_fairness` (`:1589`) with summed counts, recomputed ratios and honest absent/None handling. Tests `::test_system2_every_flag_and_summary_counters` and `::test_matrix_pooling_new_keys_answerhood_and_fairness_aggregation` pass. |
| A6 — recorded probe at protocol v2 | PASS | Committed under `benchmarks/results/external/d71-scale-probe/`: `matrix-spec.json` (arms `B_d71_s42`/`B_d71_s43`, seeds 42/43, ticks 40, planner/s2 true, `system2_every=5`, database `neo4j`), both `summary.json` and `matrix-summary.json`. Both arms: `agents=20`, `batch_size=16`, `pause_s=0.0`, `scenario=scale-20-42/43`, `commit=b58261c…`, `dirty=false`, `reset_verified=true`, `database=neo4j`, model resolved `DeepSeek-V4.1-Flash`. Serial fallback `workers=1` is recorded with the host reason (Neo4j 5.26 Community rejects `CREATE DATABASE`; per D71-D4/V6). Honest budget stop: declared `2,600,000`/arm, used `2,609,584` and `2,696,017`, `ticks_completed=36 < 40`, `budget_ok=false`, `incomplete=true` with explicit reason. Reported rounds/latency/TTFT: 35/31 S1 batch rounds, 14.03/18.24 s per round, TTFT p50/p95 1,968/3,766 ms and 1,635/2,589 ms. Recorded quality block matches claims: answerhood (questions 82/101; lexical5 43/82 and 29/101; any5 49/82 and 36/101; horizon5 21/18; horizon15 38/48), fairness (20 roster, 20 speakers, `silent_agents=0`), evaluation extras (threads with commit 26/25; span ratio 0.5556/0.3056; claims closure 24/5 and 25/4; name match 0.9004/0.8497; opener ratio 0.5368/0.4611), S2 counters (calls 6/6, skipped 65/62, barrier 35/32). Matrix aggregate recomputed and verified (`evaluation.answerhood` questions 183, any5 85/183, lexical5 72/183, horizon5 39, same_tick 38; `evaluation.fairness` runs 2, pooled silent 0, utterances 424, entropy median 0.9625). Activation count reported as 45/48 populated with 3 recorded negative results (`unresolvable_addresses=0`, `unresolvable_address_ratio=0.0`, `silent_agents=0`; S2 id leakage activates in 1/2 arms: 0/1 vs 4/4). |
| A7 — honest reading, no thresholds | PASS | `AUDIT_ANSWERS.md` A7 states what each metric does and does not measure and attaches no quality threshold. D71 adds no threshold to code or summaries; probe `incomplete=true`/`budget_ok=false` is reported as a baseline fact, not a passed 40/40 claim. |
| A8 — scope boundary | PASS | `git diff --name-only main...HEAD -- pyproject.toml uv.lock world scenarios prompts .github automation tools Makefile README.md docs/engineering/TASKS.md docs/engineering/BACKLOG.md docs/engineering/TECH_DEBT.md docs/thesis docs/engineering/CLEANUP_ANSWERS.md` → empty. `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`. No D72+ work, no new dependency, no prompt/fixture/schema change. |
| A9 — digest/back-compat | PASS | `recent_events.cypher` untouched; manifest pair `benchmarks/results/external/ab-d71-manifests/{base,new}.json` identical (sha256 `4cac7b21…` both) with `eligibility.json` verdict `mock_restamp`, `pair_required=false`, no changed hashes/fields. Existing metric shapes preserved additively; pinned degeneracy/speech/D25 tests updated only for additive keys/shape and pass. Mock benchmark re-stamp is at `b58261c` (`dirty=false`) and `make audit` accepts the stamp (`only docs/artefacts changed since …`). No engine digest/action-schema/dispatch behaviour changed (`src` diff is one additive harness-only repository method + one harness-only Cypher file). |
| A10 — tech-debt observations | PASS | A10 records the Community Neo4j single-database limitation, the 2.6 M/arm budget-stop baseline, the lexical-overlap proxy limits, the mixed sample speech-only subset, the no-roster bench fairness case and the narrow disclosed regex. These are observations only, not in-gate changes; correct for a measurement gate. |
| Quality gates: lint / format | PASS | `.venv/bin/ruff check .` → `All checks passed!`; `.venv/bin/ruff format --check .` → `275 files already formatted` (rc 0). |
| Quality gates: strict mypy | PASS | `MYPY_CACHE_DIR="$PWD/.venv/.cache/mypy-audit" .venv/bin/mypy --strict src/socius_engine` → `Success: no issues found in 97 source files` (rc 0). |
| Quality gates: unit/contract/e2e | PASS | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `1388 passed in 5.66s` (rc 0). D71 acceptance module alone: `8 passed`. |
| Quality gates: integration/concurrency | PASS | `PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider` (host loopback Neo4j 7688, reset before run) → `199 passed in 32.63s` (rc 0). |
| Quality gates: `make audit` | PASS | `make audit` → `audit: 0 fail, 0 warn, 9 info` (rc 0); both bench rows accepted as stamped `b58261c…` with only docs/artefacts changed since. |
| Workflow scripts | PASS | `bash automation/tests/test-workflow.sh` → `All workflow script tests passed.` (rc 0). |

## Blockers

None.

## Non-blocking observations

1. **Probe is honest-incomplete (36/40 ticks):** the declared 2.6 M/arm cap stopped both arms at tick
   36 and the summaries say so (`budget_ok=false`, `incomplete=true`). Per D71-D4 this is recorded
   rather than hidden; no threshold or 40/40 claim is made.
2. **Serial fallback (workers=1):** the host Neo4j is 5.26 Community and rejects `CREATE DATABASE`,
   so the two pre-provisioned per-arm databases were impossible; the serial run and reason are
   recorded per D71-D4/V6. No in-repo change was made or required.
3. **`git diff --check` CSV whitespace noise:** the tracked benchmark CSVs use CRLF (identical on
   `main`), so `git diff --check` reports the newly generated lines as trailing whitespace. This is a
   pre-existing generator/line-ending artefact, not introduced by D71; `make audit` and all gates are
   unaffected.
4. **Fairness roster plumbing:** `scenario_effects` itself is kept byte-identical for its legacy
   golden pin; the harness `_scenario_effects` attaches the roster via the new `scenario_roster` /
   `scenario_agent_names` helpers, and `metrics_from_reports` reads it from the effects descriptor
   with no new parameters. Transparent and within D71-T1/D71-D1.
5. **D71 activation count:** 45 of 48 reported new leaf keys carry a non-zero/non-empty value in at
   least one recorded arm; the three zero/empty keys and the seed-42-only zero S2 id-leakage arm are
   explicitly recorded as negative results in A6/A7.

## Required remediation for this gate

None. The `feature/d71-measurement-truth` branch (through `ffa7f1d`, plus this audit-report commit)
is ready for the architect to request merge approval; this report is a verdict, not a merge command.
No prompt/fixture/schema/digest change and no waiver; the manifest pair is identical (`mock_restamp`)
and the measured probe is recorded with honest zeros/incomplete flags.

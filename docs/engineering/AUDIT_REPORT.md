# AUDIT_REPORT

Gate: D80
Commit: 1adc2c837b093993bf2763c79059fd1c2f0f522a
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 166 — independent **feature audit of D80 (speech id leakage)** on
> `feature/d80-id-leakage`. Contract read from `main` (`docs/engineering/TASKS.md`:
> `Gate: D80`, `Worktree: .worktrees/d80-id-leakage`, `Branch: feature/d80-id-leakage`,
> `Lifecycle: feature`, `Baseline: main 1651e2b`, no `Waiver:` header), resolved with
> `automation/workflow/gate-root.sh --status` → `Gate: D80`, `Branch: feature/d80-id-leakage`,
> `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d80-id-leakage`, `HEAD: 1adc2c8`,
> `Contains main: yes`, `Clean: yes`. All evidence was read and all commands were run from this
> worktree; `main`'s older `AUDIT_REPORT.md` was not reused. Read-only audit: only this report was
> written and committed on `feature/d80-id-leakage`; no source, test, benchmark, world, automation,
> tool, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `README.md`, DOCX or thesis file was edited;
> nothing was merged or pushed.

---

## Verdict
PASS

D80's claims are independently reproducible. The root-cause table is correct against the four
recorded arms (all 155 speech matches are bare third-party `agent_00XX` keys and all 155 are
deterministic daily-planner `talk`-task targets). The minimal fix removes the raw-key sources from
speech-facing planner titles (name in title, raw key still in `DailyPlan.target`) and `FAKT`
subject/object rendering (authorised display name, fail-closed fallback to raw key); structured
fields, action schema, S2 contract, `recent_events.cypher`, prompts and metric definitions are
unchanged. The prompt manifest moves only the six `mock_context_sha256` hashes (base byte-identical
to the D79 new manifest), regenerates identically, and V6 classifies the gate `pair_required`. The
fresh base arm was correctly run at baseline `1651e2b` (diff vs the D79 base arm non-empty) and the
treatment arm at implementation commit `c1c13f1` under the declared D75/D79 protocol; speech
`id_leakage` fell 20/337 (5.93 %) → 0/351 (0.00 %), S2 summary leakage 1/14 → 0/14, all stated
negatives (answerhood, degraded rate, closures/precision, tokens, `RELATIONSHIP_DELTA` 5→1) are
disclosed honestly. `make audit` is `0 fail, 0 warn, 12 info`; lint, strict mypy, Docker-free suites,
coverage ratchet, prompt-consistency, workflow tests and scope guard are green. No blockers.

One disclosed negative is worth the architect's attention but is not a gate failure: the D79
`RELATIONSHIP_DELTA` guard fell from the recorded 4/4 (and D80 fresh-base 5/5) to 1 committed / 1
`relationship_deltas` in the treatment arm. It is nonzero, the S2 contract/prompt is unchanged
(D80-D6 forbids forcing it), the D76/D79 contract tests stay green, and D80-D5/D7 require honest
recording rather than a threshold. It is recorded as an honest single-seed negative, not a
collapse to the D76 zero case.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d80-id-leakage` (matches `TASKS.md`) |
| Branch | `feature/d80-id-leakage` |
| HEAD (audited) | `1adc2c837b093993bf2763c79059fd1c2f0f522a` (`D80-T3/T4: recorded 80-tick pair …`) |
| Implementation commit | `c1c13f1ec49b2b8106d46837f2f73788c9ef9223` (`D80-T1/T2: name-based planner titles and FAKT refs …`) |
| `main` | `896b574` (`Contains main: yes`; baseline commit `1651e2b` is an ancestor) |
| Worktree status | clean at audit start (`git status --porcelain` empty) |
| Branch diff vs `main` | 21 files: 3 `src/` files, 7 test files, `tools/prompt_manifest.py`, 9 benchmark/result/manifest files, `docs/engineering/AUDIT_ANSWERS.md` |
| Forbidden-path diff | `src/socius_engine/domain/prompts_pl.py`, `synthesizer.py`, `recent_events.cypher`, `pyproject.toml`, `uv.lock`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `docs/thesis`, `docs/*.docx`, `world`, `scenarios` → empty |
| Waiver | none (`TASKS.md` has no `Waiver:` header for D80) |
| Benchmark | not neutral — fresh base + treatment pair recorded and mock benchmark summaries re-stamped at `c1c13f1`; `make audit` bench rows match the code commit |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract / worktree resolution | PASS | `automation/workflow/gate-root.sh --status` → `Gate: D80`, `Lifecycle: feature`, `Branch: feature/d80-id-leakage`, worktree matches `TASKS.md`, `HEAD: 1adc2c8`, `Contains main: yes`, `Clean: yes`. Contract read from `main`; all evidence read from the worktree. `check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`. |
| D80-T1 / A1 root-cause table | PASS | Independent re-run of the four-arm extraction (`ab-armB-d79-base`, `d79-scale-probe/B_d79_s42`, `d77-scale-probe/B_d77_s42`, `d77-scale-probe/B_d77_s43`) reproduced every row: speech leaking utts 44/347, 31/347, 19/117, 47/137; total matches 155; all 155 `agent_id`, 155 bare / 0 ref / 0 handle, 0 self / 155 third-party, 155 talk-target hit / 0 miss; S2 summary 4/13 (`agenta 0010` 2, `loc_0000` 2), 0/13, 0/5, 1/6 (`item_0000` 1). Source anchors confirmed in the tree: planner title in `src/socius_engine/domain/day_clock.py:346-357`, snapshot names in `src/socius_engine/orchestrator/tick_world.py:388-466`, FAKT rendering in `src/socius_engine/orchestrator/context_builder.py:192-200,659-695`. |
| D80-T2 / A2 minimal fix | PASS | Diff adds display-name tuples in `FixtureRefs`/`coerce_fixture_refs` (`day_clock.py:166-271`) and renders names only in the title (`day_clock.py:346-357`) while `DailyPlan.target` remains the raw key (`tests/unit/test_d44_day_clock.py::test_plan_target_is_raw_key_and_rng_selection_unchanged_with_names`). `ContextBuilder` builds `display_names` from already-admitted `nodes = [n for n in ctx.nodes if n.key in admitted]` (`context_builder.py:190-200`) and `_display_ref` falls back to the raw key (`context_builder.py:659-675`). Tests that fail if the fix is reverted: `tests/unit/test_d80_speech_naming.py::test_fakt_line_renders_display_names_in_subject_and_object_fields`, `::test_fakt_line_falls_back_to_raw_keys_when_names_are_absent`, `::test_fakt_line_never_resolves_an_unauthorised_node_name`, `::test_snapshot_names_reach_planner_titles_not_raw_keys`; plus `test_d44_day_clock.py::test_planner_titles_use_display_names_when_present_and_keys_otherwise` and `test_adapter_snapshot_supplies_locations_when_fixture_refs_is_none` (`test_d44_tick.py`). All green. Rejected alternatives (prompt-only clause, regex/metric edits, rewriting structured task/condition keys/S2 contract) are disclosed in A2 and are correctly outside D80-D6. |
| D80-T3 / A3 manifest + D4 | PASS | `ab-d80-manifests/base.json` is byte-identical to `ab-d79-manifests/new.json` (scripted equality True); `git diff --name-only 2759021 1651e2b -- src tools world scenarios` is empty (`DIFF_COUNT:0`). Regenerating `tools/prompt_manifest.py manifest --s2 --out /tmp/d80-audit-manifest.json` is byte-identical to `ab-d80-manifests/new.json` (`MANIFEST_REPRODUCES_IDENTICAL`). `eligibility.json` matches the tool output: `verdict=pair_required`, `pair_required=true`, `reasons=[manifest_hash_changed, no_prior_activation]`, `activation_count=0`, `changed_hashes` exactly the six `mock_context_sha256.*` entries; `behaviour_sha256` `268b0d62…110e`, `system_prompt_sha256` `6f698ab0…80fe`, `action_schema_sha256` `70768d3b…0149`, `s2_system_prompt_sha256` `23cead14…ea53` unchanged base→new. Manifest fact coverage added in `tools/prompt_manifest.py:366-378` and pinned by `tests/unit/test_prompt_manifest.py::test_mock_context_includes_public_fact_node` / `::test_rendered_mock_prompt_renders_fact_with_display_names`. |
| D80-T3 / A4 recorded pair + protocol | PASS | Base `benchmarks/results/external/ab-armB-d80-base/summary.json`: `commit=1651e2b638d46896ee9ced0d8d0345ba219f4870`, `dirty=false`, `reset_verified=true`, `ticks=80/80`, `planner=true`, `incomplete=false`, `budget_ok=true`, `model=deepseek-flash`, `model_resolved=DeepSeek-V4.1-Flash`, `database=neo4j`; command `--ticks 80 --seed 42 --scenario scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 --budget-tokens 12000000 --cognitive-budget 8 --capture-rejections --workers 1 --database neo4j`. Treatment `benchmarks/results/external/d80-scale-probe/B_d80_s42/summary.json` has the same protocol fields at `commit=c1c13f1ec49b2b8106d46837f2f73788c9ef9223`, `dirty=false`, `reset_verified=true`, 80/80 ticks. Fresh base was required and verified: `git diff --stat e540cbd..1651e2b -- src benchmarks/harness` is non-empty (3 files, +71/−14). `--workers 1` reason (`CREATE DATABASE` unsupported on host Neo4j Community) recorded in A4. Metrics independently extracted: speech `id_leakage` **20/337 = 0.0593 → 0/351 = 0.0000** (`agent_id` share 20/20 → no matches); S2 summary **1/14 = 0.0714 → 0/14 = 0.0000**; `name_match_ratio` 0.8249 → 0.8632; `answered_lexical@5` 0.7065 → 0.6304; `answered_any@5` 0.7609 → 0.7029; `six_gram_reuse` 0.0229 → 0.0241; turns 548 → 553; tokens 4,001,286 → 4,270,018; degraded 11/548 (2.01 %) → 22/553 (3.98 %); closures/claims/precision 45/56/0.8036 → 42/56/0.7500; questions 92 → 138; tick p50/p95 13370/38280 → 15872/35386; max active 8, ticks at cap 62 → 66. Feature fired as expected: leaking utterances 20 → 0. |
| D80-T3 / A5 negative record | PASS | All negative movements above are disclosed in A5 with the single-seed caveat; residual raw-key surfaces (condition DSL `item_owned`/`agent_`, structured `daily:` task keys, `l:` handles) are disclosed and untouched per D80-D6. No regex/metric edits and no prompt-tuning loop. |
| D80-T3 / A6 D79/D76 guards | PASS (with recorded negative) | Independent extraction from all four summaries: D80 treatment S2 `calls=14`, `committed=14`, kinds `REFLECTION 10 / TASK_CREATION 3 / RELATIONSHIP_DELTA 1`, `rejected=0`; meets D80-D6 (`≥13 committed / ≥2 kinds / ≤1 rejection`). D80 base `14/14`, kinds `7/2/5`, rejected 0. `society.trust_graph.relationship_deltas` 5 → 1 (`RELATIONSHIP_DELTA` committed 5 → 1; D79 recorded pair was 4 → 4). Nonzero and disclosed; S2 contract/prompt unchanged (`git diff --name-only main...HEAD -- prompts_pl.py synthesizer.py recent_events.cypher` empty) and `tests/unit/test_d76_s2_contract.py`, `tests/unit/test_d79_s2_contract.py` green. Recorded as an honest single-seed negative; D80-D6 forbids forcing it. |
| D80-T4 / A7 non-speech neutrality + suites | PASS | Structured fields unchanged: `DailyPlan.target` raw key pinned by test, `params()` keys unchanged, `action_schema_sha256` and `behaviour_sha256` unchanged, no dependency/Cypher/S2 changes. From worktree: Docker-free suite `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts='' -p no:cacheprovider` → `1765 passed, 1 xfailed in 8.72s` (pre-existing strict D64-OBS-1 xfail). Coverage ratchet → `PASS: all 5 modules at or above recorded baseline` (total 72.48 %). `make audit` → `audit: 0 fail, 0 warn, 12 info`; both bench rows `stamped c1c13f1…; only docs/artefacts changed since`. `make lint` → `All checks passed!`, `320 files already formatted`. `make typecheck` → `Success: no issues found in 115 source files` + `Success: no issues found in 2 source files`. `node automation/tests/test-prompt-consistency.mjs` → `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`. `bash automation/tests/test-workflow.sh` → `All workflow script tests passed.` `git diff --check` clean on all source/test/doc changes (the only whitespace hits are CRLF line endings inside the regenerated generated `benchmarks/results/**/*.csv`, which were already CRLF on `main`). |
| Integration attempt (environment skip) | PASS (documented skip) | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration/test_d44_planner.py tests/integration/test_d57_clock_granularity.py -q -o addopts='' -p no:cacheprovider` → 13 errors, all `PermissionError: [Errno 1] Operation not permitted` on the testcontainers reaper socket (`testcontainers/core/container.py:371`), the documented sandbox limitation; no assertion ran. Both updated integration expectations are name-based title assertions and the equivalent behaviour is exercised by the Docker-free snapshot test above. Not a code failure. |
| Benchmark re-stamp integrity | PASS | Compared `benchmarks/results/summary.json` records against `main`: 30/30 records, only `commit`, `context_tokens_mean`, `context_tokens_max` and `wall_s` changed; zero functional metric changes. `make audit` confirms both `summary.csv` and `ablations/summary.csv` are stamped at implementation commit `c1c13f1`. Benchmark diff is non-neutral by design (source rendering change) and properly re-stamped. |
| D80-T4 / A8 scope + parked ideas | PASS | Changed files are exactly the permitted implementer paths (`src`, `tests`, `tools`, `benchmarks/results`, `docs/engineering/AUDIT_ANSWERS.md`). No `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `README.md`, DOCX/thesis, world/scenario, dependency, migration, `recent_events.cypher`, `prompts_pl.py` or `synthesizer.py` change. No D81–D84 work or parked idea implemented early; residual items are listed as candidates only. |

## Blockers

None.

## Required remediation for this gate

None. D80 is ready for the architect to request merge approval. Only
`docs/engineering/AUDIT_REPORT.md` was written and committed on `feature/d80-id-leakage`. The
architect should note the disclosed negative (`RELATIONSHIP_DELTA` committed 1 / `relationship_deltas`
1 vs D79's 4/4; nonzero, contract unchanged, single seed) alongside the positive primary result
(speech `id_leakage` 5.93 % → 0.00 %). `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md` and
`AUDIT_ANSWERS.md` were not edited by the auditor.

# AUDIT_ANSWERS

Gate: D56
Round: D56-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d56-societal-scale`
Branch: `feature/d56-societal-scale`
Implementation commits: `4377942deb58d8b84e9a4b0f3a2e3775de3929bc` (`D56: societal scale mode — off-stage routine, society metrics, scale fixture and probe flags`) and `1f928d6f4fab953b8f26f41a929df0d7ee1684c7` (`D56 tests: assert D45 character writes are identical with and without the routine pass`)
Main before final runs: `9f3dbd168c087adb5cd9ea4068e21bbe881b5e71`; `git merge main` -> `Already up to date.`
Mock benchmark re-stamp commit: `1f928d6f4fab953b8f26f41a929df0d7ee1684c7` (`dirty=false` on all 30 + 40 rows)
Evidence/results commit: the branch tip containing this file, the manifest pair/eligibility, the recorded scale probe and the re-stamped mock summaries

Subagents used: **none in this continuation round**. The D56 implementation was already committed in this worktree at `4377942` by the earlier implementer attempt before the role restarted; this round reviewed that diff, added one missing regression test (`1f928d6`), ran the recorded provider probe, generated the manifest pair/eligibility, re-stamped the mock summaries, ran the suites/lint/mypy/audit and wrote this evidence file. No built-in `worker` or `tester` was used.

Environment notes:
- The `.env` sets `NEO4J_DATABASE=socius_d56_societal_scale`, which does not exist on the running Neo4j 5.26 Community instance (`CREATE DATABASE` is unsupported); the probe and mock re-stamp were run with `NEO4J_DATABASE=neo4j` (environment override only; no `.env` edit).
- Integration/concurrency used the environment-only `/private/tmp/d70-shim` pointing at `bolt://127.0.0.1:7688` and were run sequentially (shared shimmed Neo4j database). The mock re-stamp used the same shim for `socius bench`.
- The scale fixture used by the probe is the tracked `scenarios/scale-20.json` (20 agents, 4 locations, routes, items, facts, 5 satisfiable tasks).

---

## A1 — Deterministic off-stage routine (D56-T1/D56-D2)

**Claim.** A deferred agent (ASLEEP, transit-excluded, cooldown-excluded, over-budget, or in the fail-closed signal-error plan) gets exactly one `RoutineRecord(tick_id, agent_id, routine_kind)` per tick it was not active, stored in the dedicated `TickReport.routine` field (choice recorded here: a dedicated field, not `agents[]` rows). `routine_kind` comes from the closed set `ROUTINE_KINDS = ("rest", "keep", "drift", "tend")` and is chosen by `routine_kind_for(session_seed, tick, agent_key)` via `simulation/rng.py::derive_seed`. Records are sorted by agent key; active agents emit none. The pass is pure engine logic: no prompt/schema change, no provider call, and no additional character-state write (the only graph writes on a tick remain the existing D39/D45 `character_tick` commits, which are identical with and without the routine pass). The routine records are replay state covered by `TickReport.deterministic_digest()` (not excluded like diagnostics): a tampered record changes the digest and replay reproduces it byte-identically.

**Where.** Closed kind set and deterministic mapping: `src/socius_engine/domain/routine.py:18-24,33-34`; validated record: `routine.py:37-51`; exported from `src/socius_engine/domain/__init__.py:155,208-210`. `TickReport.routine`: `src/socius_engine/domain/decision.py:360-362`; digest includes it (not in the exclusion set): `decision.py:389-430`. Deferred set includes transit/cooldown/ASLEEP/over-budget: `src/socius_engine/orchestrator/activation.py:101-146`; fail-closed plan: `activation.py:163-181`; routine pass and call site: `src/socius_engine/orchestrator/tick_engine.py:1226-1244` and `tick_engine.py:656`; character pass unchanged: `tick_engine.py:1246-1360` (`character_needs_tick` at `domain/character.py`).

Tests: `tests/unit/test_d56_domain.py:32` (`test_routine_kinds_is_closed_and_documented`), `:37` (`test_routine_kind_for_is_deterministic_and_in_closed_set`), `:46` (`test_routine_kind_for_different_seed_changes_distribution`), `:61` (`test_routine_record_rejects_unknown_kind`), `:66` (`test_routine_record_validates_fields`), `:78` (`test_tick_report_digest_covers_routine_records`); `tests/unit/test_d56_routine_tick.py:211` (`test_deferred_agents_emit_one_sorted_routine_record_each`), `:227` (`test_active_agent_emits_no_routine_record`), `:241` (`test_fail_closed_signal_read_error_emits_routine_for_all_deferred`), `:255` (`test_same_seed_tick_and_agents_produce_identical_routine_and_digest`), `:270` (`test_different_session_seed_changes_routine_kinds`), `:293` (`test_tampering_routine_record_changes_the_digest`), `:311` (`test_replay_reproduces_routine_records_and_digest`), `:329` (`test_character_pass_commits_only_character_tick_actions`), `:381` (`test_character_writes_identical_with_and_without_routine_pass`), `:441` (`test_routine_pass_needs_no_turn_runner_repository_or_writer`), `:459` (`test_cognitive_budget_caps_active_and_emits_routine_for_the_rest`), `:494` (`test_create_engine_wires_settings_cognitive_budget_into_scheduler`), `:513` (`test_cognitive_budget_default_stays_160`).

**Command + output.** In the final unit/contract/e2e run (A6): `1266 passed`; the D56 routine suite is green (`test_d56_routine_tick.py` 13 tests, `test_d56_domain.py` 7 tests). The tamper test changes a kind or drops `routine` and asserts the digest changes; replay asserts `report_replay.routine == report_live.routine` and equal digests.

---

## A2 — Society metrics block (D56-T2)

**Claim.** `metrics_from_reports` gains one additive top-level `society` block (computed by `society_from_reports`) with: `turns_per_tick` (`turns / len(reports)`, 0-safe); `task_throughput_per_world_day` plus `task_throughput_detail` (uses `domain.day_clock.TICKS_PER_DAY`, not a new constant; completed tasks from the D50 `evaluation.verified_task_closures`, 0.0 when unavailable); `trust_graph` shape (`nodes`, `edges`, `mean_degree`, `density`, `relationship_deltas`, `definition`, `available`) built by `trust_graph_shape` and injected by the harness from a Neo4j KNOWS graph snapshot, with an honest `available: false` / `unavailable_from_reports_alone` block when no snapshot is supplied; `speech` (`utterances`, `by_speaker`, `distinct_speakers`) reusing `degeneracy.by_speaker` without a competing definition; `activation_routine` (`mean_activation_ratio`, `routine_per_tick`, `routine_records_total`, `routine_agent_share_per_tick`, `routine_kinds`); and `social_threads` as a pointer only to the existing D50 `evaluation` keys (`reused_from: evaluation`, never duplicated). Empty reports yield 0 / empty blocks without exceptions; all pre-D56 keys and definitions are unchanged. The graph shape query is read-only (`graph_shape.cypher`) and exposed as `GraphRepository.graph_shape()`.

**Where.** `benchmarks/harness/metrics.py:1879-1887` (definitions/thread keys), `:1911-1941` (`trust_graph_shape`), `:1944-1984` (`_trust_graph_block`), `:1987-2118` (`society_from_reports`, returned keys `:2096-2118`), `:2563-2568` (additive call in `metrics_from_reports`); `src/socius_engine/graph/cypher/read/graph_shape.cypher:1-8`; `src/socius_engine/graph/repository.py:116-126`.

Tests: `tests/unit/test_d56_society_metrics.py:203` (`test_trust_graph_shape_values_and_validation`), `:231` (`test_society_block_values_on_synthetic_reports`), `:309` (`test_society_reuses_supplied_degeneracy_and_stays_deterministic`), `:323` (`test_society_from_reports_accepts_evaluation_mapping_for_throughput`), `:351` (`test_trust_graph_injected_via_metrics_from_reports_appears_in_society`), `:375` (`test_society_empty_reports_yield_zero_and_empty_blocks`), `:426` (`test_society_is_additive_and_preserves_d50_d55_metrics`); `tests/unit/test_d56_bench_society.py:30` (`test_summary_row_carries_society_block_and_injected_trust_graph`), `:63` (`test_summary_row_society_unavailable_without_graph_shape`); `tests/unit/test_d56_domain.py:90` (`test_graph_shape_query_registered_and_read_only`).

**Command + output.** The synthetic report set (40 ticks: 10 ticks at 0.5 activation + 30 at 0.25; 41 non-ROUTINE turns; 2 verified closures; 3 utterances across 2 speakers) asserts `turns_per_tick == 1.025`, `task_throughput_per_world_day == 1.0` with `world_days == 2.0` and `TICKS_PER_DAY == 20`, `mean_activation_ratio == 0.3125`, `routine_per_tick == [1]*10 + [2]*30`, `routine_agent_share_per_tick == 0.425`, `routine_kinds == {"drift":2,"keep":3,"rest":33,"tend":32}`, speech `{"barris":1,"kael":2}` equal to `degeneracy.by_speaker`, trust graph absent `available:false` and injected shape `mean_degree=0.8,density=0.2`, D50 threads `thread_count=1,longest_thread_ticks=3,threads_with_both_speakers=1`; empty reports assert zeros/empties and preserved D55 p50/p95 keys.

---

## A3 — 20-agent fixture + harness honesty (D56-T3/D56-D5)

**Claim.** `scenarios/scale-20.json` is the deterministic 20-agent fixture generated by `worldgen.generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)`: 20 agents, 4 locations, 39 `CONNECTS` route edges (connected chain, `travel_ticks` 1–3), 5 items owned by the task assignees, 20 `PRACUJE_W` facts, and 5 tasks whose `item_owned` conditions are satisfiable at seed time (the assignee owns the referenced item). The generator additions use a separate RNG stream so pre-existing agent/task draws are unchanged for 200-agent fixtures. The fixture runs on the mock path with selective activation (`0.0 < activation_ratio < 1.0`, deterministic digests/routine records). The two dead knobs are wired, not documented away: `benchmarks/harness/scale.py::_scheduler` passes `--cognitive-budget` (default 160) into `ActivationScheduler(cognitive_budget=...)` (`scale.py:92,152,218`), and `Settings.cognitive_budget` is passed by `create_engine` (`api/engine.py:864`), `socius run` (`cli/commands/run.py:143`) and `socius bench` (`cli/commands/bench.py:402`). `scale.py` keeps its legacy row keys and adds the shared `society` block, `society_source` and an explicit `vocabulary_note` (`scale.py:84-90,179,185-187`). `ab_external.py` gains `--scenario` (roster read from the fixture, never hardcoded), `--batch-size` passthrough (`BatchCoordinator` when >1) and `--budget-tokens` with a hard stop rule after each tick; its summary carries the derived roster/scenario/batch size, per-role `model_tiers`, `cost`, `society` and the honest `declared_budget_tokens`/`budget_tokens_used`/`budget_ok`/`incomplete` fields.

**Where.** `src/socius_engine/simulation/worldgen.py:34-38` (separate RNG stream), `:100-110` (CONNECTS chain), `:112-126` (items + `item_owned` conditions), `:128-141` (facts); `scenarios/scale-20.json`. `benchmarks/harness/scale.py:84-95,152,161-188,218`; `benchmarks/harness/ab_external.py:150-216` (`_resolve_fixture`/`_scenario_label`/`_scenario_effects`), `:356-452` (`_meters_total_tokens`/`_summary_shaping` budget and stop fields), `:452-590` (`_summary_result` roster/model_tiers/cost/society), `:611-614` (roster/budget resolution), `:729-736` (hard stop), `:2492-2511` (new flags); `src/socius_engine/cli/commands/bench.py:119-140,190,402,430-455`; `src/socius_engine/api/engine.py:864`; `src/socius_engine/cli/commands/run.py:143`.

Tests: `tests/unit/test_d56_worldgen.py:56` (`test_worldgen_is_deterministic_for_same_args`), `:63` (`test_scale_20_fixture_has_connected_routes_items_facts_and_valid_conditions`), `:99` (`test_scale_20_file_matches_generator_exactly`), `:115` (`test_scale_200_count_pins`); `tests/integration/test_d56_scale_mode.py:94` (`test_scale_20_fixture_runs_mock_with_activation_and_deterministic_routine`); `tests/unit/test_d56_ab_scale.py:62` (`test_resolve_fixture_and_scenario_label`), `:74` (`test_scenario_effects_works_on_scale_20_fixture`), `:86` (`test_summary_shaping_budget_under_over_and_none`), `:132` (`test_meters_total_tokens_sums_known_and_returns_none_when_unreported`), `:139` (`test_summary_result_additive_keys_preserve_previous_summary`), `:294` (`test_ab_external_help_exposes_new_flags`), `:307` (`test_scale_scheduler_uses_cognitive_budget_and_default_stays_160`), `:316` (`test_matrix_entries_allows_shared_database_only_for_serial_workers`); `tests/unit/test_d56_routine_tick.py:459` (`test_cognitive_budget_caps_active_and_emits_routine_for_the_rest`), `:494` (`test_create_engine_wires_settings_cognitive_budget_into_scheduler`), `:513` (`test_cognitive_budget_default_stays_160`).

**Command + output.** `test_d56_worldgen.py` asserts the checked-in file equals the generator output byte-for-byte and that every location reaches every other via `find_route`, every item kind is in the documented set, every task condition references a valid item/agent and is owned by its assignee, and the 200-agent pins are 200 agents / 20 locations / 10 tasks. Integration asserts 3 COMMIT ticks with `0.0 < activation_ratio < 1.0`, `cognitive_active + deferred_turns == 20`, one routine record per deferred agent sorted by key, and identical digests/routine records across two runs.

---

## A4 — Recorded 20-agent provider scale probe (D56-T4, D56-D4)

**Claim.** One clean recorded matrix invocation of `ab_external.py` ran **20 agents**, seeds **42 and 43**, one provider `deepseek-flash` with resolved model id `DeepSeek-V4.1-Flash` (id `deepseek-flash`, owned_by `deepseek`) for **both** S1 and S2 tiers, **20 ticks per seed**, `--capture-rejections`, default non-interactive profile (`planner=true`), batch size **4**, declared budget **1,250,000 tokens per arm / ≤ 2,500,000 tokens total**, `dirty=false`, `reset_verified=true`, at commit `1f928d6`. The hard stop rule did not fire: both arms completed all 20 ticks with `budget_ok: true`, `incomplete: false`. Committed under `benchmarks/results/external/d56-scale-probe/`: `matrix-spec.json`, `B_d56_s42/summary.json`, `B_d56_s43/summary.json`, `matrix-summary.json`. (Traces are gitignored and not committed.)

**Command (verbatim).**
```
$ NEO4J_DATABASE=neo4j UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run python -u benchmarks/harness/ab_external.py \
    --matrix benchmarks/results/external/d56-scale-probe/matrix-spec.json \
    --scenario scenarios/scale-20.json --batch-size 4 --budget-tokens 1250000 \
    --capture-rejections --pause 0 --workers 1 --database neo4j \
    --matrix-out benchmarks/results/external/d56-scale-probe
rc=0
```
`matrix-spec.json` declares two serial arms `B_d56_s42` (seed 42, ticks 20, planner true, s2 true, database `neo4j`) and `B_d56_s43` (seed 43, same). `matrix-summary.json` reports `completed: 2, failed: 0`.

**Recorded numbers** (`B_d56_s42/summary.json` SHA-256 `2e02f4557ece42fc25657dbb2891dc8fd4350d50a200ab253e679d215dcbf537`, `B_d56_s43/summary.json` `db304e96aee8d76aea895dc5bfb0a7a430d6d0bba6e2ba601b13e57bf805d353`):

| field | seed 42 (`B_d56_s42`) | seed 43 (`B_d56_s43`) |
|---|---|---|
| agents / scenario | 20 / `scale-20-42` | 20 / `scale-20-43` |
| ticks completed / requested | 20 / 20 | 20 / 20 |
| batch size | 4 | 4 |
| turns | 169 | 182 |
| calls / attempts / tokens | 208 calls / 209 attempts / 1,218,440 total tokens (`prompt 1,065,301`, `completion 153,139`, `tokens_reported: true`) | 208 calls / 208 attempts / 1,227,380 total tokens (`prompt 1,068,253`, `completion 159,127`, `tokens_reported: true`) |
| declared budget / budget_ok / incomplete | 1,250,000 / true / false | 1,250,000 / true / false |
| wall seconds / cost | 471.2 s / USD `null` (provider did not report monetary cost) | 471.27 s / USD `null` |
| model tiers s1 / s2 | `deepseek-flash` → `DeepSeek-V4.1-Flash` both | same both |
| degraded / rate / reasons | 7 / 0.0414 / `E_SCHEMA_TYPE: 7` | 4 / 0.022 / `E_SCHEMA_TYPE: 4` |
| conflict_retry | 0 | 0 |
| activation mean / routine total | 0.4225 / 231 | 0.455 / 218 |
| routine per tick | `[20×10, 0, 0, 4, 4, 3, 3, 5, 5, 4, 3]` | `[20×10, 0, 0, 3, 5, 3, 0, 1, 2, 1, 3]` |
| routine kinds | `rest 61, keep 56, drift 61, tend 53` | `rest 60, keep 49, drift 56, tend 53` |
| turns_per_tick / throughput per world-day | 8.45 / 14.0 (14 completed tasks, 1.0 world-day) | 9.1 / 16.0 (16 completed tasks, 1.0 world-day) |
| trust graph | nodes 20, edges 19, mean_degree 0.95, density 0.05, relationship_deltas 0 | same |
| speech | 99 utterances, 19 distinct speakers | 113 utterances, 19 distinct speakers |
| D50 threads (reused) | `thread_count 42, longest 9, both 18` | `thread_count 47, longest 9, both 18` |
| tick duration p50 / p95 | 25,715 / 60,651 ms | 22,565 / 68,484 ms |
| S2 | committed 1 `REFLECTION`, rejected 0 | committed 1 `REFLECTION`, rejected `E_UNSUPPORTED_KIND` |

Total tokens across both arms: **2,445,820 of the declared 2,500,000** (per-arm `budget_ok: true`, `incomplete: false`). `model_tiers` is recorded at `B_d56_s42/summary.json:8585` and `B_d56_s43/summary.json`; budget fields at `B_d56_s42/summary.json:8708-8719` and `B_d56_s43/summary.json:8984-8995`; `society` at `B_d56_s42/summary.json:8612-8705` and `B_d56_s43/summary.json`. The S2 tier was enabled (`s2: true`) so both resolved role ids are captured; S2 is the same provider/model (`deepseek-flash` → `DeepSeek-V4.1-Flash`) and its committed/rejected proposals are recorded under `s2`.

---

## A5 — Manifest pair + eligibility + mock re-stamp (D56-T5)

**Claim.** No prompt text, structured hint, action/S2 schema, repair instruction, fixture, budget or dispatch changed. The V1 prompt manifest is byte-identical between the base (main `9f3dbd1` source; the docs-only housekeeping commits do not change source) and the implementation tree (`1f928d6`): `hashes_equal: true`, `changed_hashes: []`, `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`, `pair_required: false`, `verdict: "mock_restamp"`, `activation_count: 2` (the two recorded provider arms are the activation evidence; zero activation is not claimed). Committed under `benchmarks/results/external/ab-d56-manifests/`: `base.json` and `new.json` SHA-256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222` (identical; canonical manifest hash `71c0f40a246eae8506becf74122d3e061531e6a9ce2cbe6d1a3f91f6c11fc39a`), `eligibility.json` SHA-256 `baafc88402ccbd779224220bc2c7cb41259f5fe3ebcbcbb2708a7f4cdf681980` (`eligibility.json:1-16`).

**Mock re-stamp.** Regenerated at clean implementation commit `1f928d6` (`dirty=false` on every row): `benchmarks/results/summary.csv` 30/30 rows, `benchmarks/results/ablations/summary.csv` 40/40 rows. Honest diff vs the previous D55-stamped summaries (`HEAD:benchmarks/results/...`):
- **added column `society`** on **30/30** main rows and **40/40** ablation rows (this is the new metric surface: `turns_per_tick`, `task_throughput_per_world_day`, `trust_graph`, `speech`, `activation_routine` with `routine_per_tick`/`routine_kinds`, and the D50 thread pointer);
- among existing columns only `commit` (30/30 and 40/40) and `wall_s` (30/30 and 40/40) changed;
- no pre-existing metric value moved (`active_turns`, `activation_ratio`, `calls_per_tick`, `context_tokens_mean/max`, `degraded`, `agent_ticks` unchanged), and `consistency_ok` is unchanged (main all `True`; ablations keep the same pre-existing `True`/`False` set). The routine records therefore appear in the new `society` block rather than changing the legacy row columns; this is not claimed as "only commit/wall_s".

**Commands + output.**
```
$ git archive main | tar -x -C /tmp/d56-base
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d56-base/src .venv/bin/python /tmp/d56-base/tools/prompt_manifest.py manifest --s2 --out /tmp/d56-base-manifest.json
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d56-manifests/new.json
MANIFEST_IDENTICAL
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run python tools/prompt_manifest.py eligibility \
    --base benchmarks/results/external/ab-d56-manifests/base.json \
    --new benchmarks/results/external/ab-d56-manifests/new.json --activation-count 2 \
    --out benchmarks/results/external/ab-d56-manifests/eligibility.json
# -> "verdict": "mock_restamp", "pair_required": false, "reasons": [], "hashes_equal": true
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/private/tmp/d70-shim NEO4J_DATABASE=neo4j UV_CACHE_DIR=$PWD/.venv/.cache/uv \
    uv run socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/private/tmp/d70-shim NEO4J_DATABASE=neo4j UV_CACHE_DIR=$PWD/.venv/.cache/uv \
    uv run socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
```
(The ablation traces directory was cleared before the final run; `TraceWriter` appends and a stale/duplicated trace set was discarded, no source change.)

---

## A6 — No regression (pins + suites + lint/mypy + `make audit`)

**Claim.** On the final tree (`main` merged -> `Already up to date.`): `ruff check .` clean; `ruff format --check .` 260 files formatted; `mypy --strict src/socius_engine` clean (93 source files); unit/contract/e2e **1266 passed**; real-Neo4j integration **173 passed**; concurrency **6 passed**; `make audit` `0 fail, 1 warn, 7 info` at the implementation commit (the single WARN is the documented TD-010 DOCX checkout-mtime artefact: main's DOCX and `ch3.md`/`ch5.md` share mtime `Dec 21 17:55`, while worktree checkout ordering makes the DOCX appear older; no docs/thesis link FAILs in this worktree). Named pins stayed green: `tests/unit/test_activation_signals.py:165` (signal weights/threshold), `tests/unit/test_d50_evaluation.py:264,819` (metrics/summary key presence), `tests/integration/test_scale_world.py:90` (`activation_ratio < 0.5` at 40 agents), `tests/unit/test_d37_bench.py:176` (no demo-roster fallback), `tests/unit/test_d36_tick.py:185` (ROUTINE branch), `tests/e2e/test_determinism.py` (digest/replay), `tests/integration/test_d55_interactive_profile.py` (digest/replay).

**Commands + output.**
```
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run ruff check .
All checks passed!
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run ruff format --check .
260 files already formatted
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run mypy --strict src/socius_engine
Success: no issues found in 93 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv \
    uv run python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1266 passed in 4.79s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/private/tmp/d70-shim \
    UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache \
    .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider
173 passed in 23.78s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/private/tmp/d70-shim \
    UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache \
    .venv/bin/python -m pytest tests/concurrency -q -o addopts="" -p no:cacheprovider
6 passed in 3.27s
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv make audit
audit: 0 fail, 1 warn, 7 info
WARN thesis             DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
```
Post-evidence-commit `make audit` adds the two expected `INFO bench stamped 1f928d6...; only docs/artefacts changed since ...` lines (`0 fail, 1 warn, 9 info`); see the commit handoff.

---

## A7 — Honest reading (what the scale probe shows and does not)

**Claim.** The probe shows, on **one provider** (`deepseek-flash`, resolved `DeepSeek-V4.1-Flash`), **two seeds**, **20 agents**, **20 ticks per seed**, that the engine runs a 20-agent society end-to-end with a deterministic off-stage routine, selective cognitive activation, S1/S2 turns, tasks, speech and a reported trust-graph snapshot, using **2,445,820 tokens** against a declared **2,500,000** total budget (`budget_ok: true`, `incomplete: false` in both arms) and **~471 s (7.9 min) wall per seed**, with 11 degraded turns in total (7 + 4, all `E_SCHEMA_TYPE`, pooled rate 0.0313) and no transport failures. The society block records `turns_per_tick` 8.45/9.1, `task_throughput_per_world_day` 14.0/16.0, activation ratio 0.4225/0.455, routine records 231/218, speech 99/113 utterances across 19 distinct speakers each, and D50 social-thread survival 42/47 threads (longest 9, 18 with both speakers).

Limits / negative observations disclosed:
1. **Initial zero-activation window:** in both seeds ticks 0–9 had `activation_ratio = 0.0` with all 20 agents deferred and emitting routine records (routine count 20 each tick); activation began at tick 10. This is the default ASLEEP/anti-starvation start with a fixture that has no initial events, not a gate-wide zero-activation result (overall mean activation is 0.42–0.46 and every agent contributes active turns later), but a 20-tick window spends half its ticks before first wake; a longer horizon or initial stimulus would be needed to measure steady-state behaviour.
2. **Trust graph shape is the seeded graph:** nodes 20, edges 19, density 0.05, `relationship_deltas: 0` in both arms; the S2 proposals committed were `REFLECTION`, not relationship deltas, so the probe does not show graph-shape change, only its honest snapshot.
3. **Degradation is non-zero and reported:** 7 (`E_SCHEMA_TYPE`) on seed 42 and 4 on seed 43; `conflict_retry` 0. S2 on seed 43 rejected one proposal with `E_UNSUPPORTED_KIND`; seed 42 rejected none. No claim of zero degradation.
4. **No 200+ provider claim:** the mock/stress path stays at 200+ (`scale-20` is the provider probe fixture; 200-agent provider runs are not attempted or claimed). The 20-agent size is the D56-D1 decision.
5. **Single provider / two seeds only:** no distribution or statistical claim; the numbers are observability, not a pass/fail threshold. No threshold is attached to any metric.
6. **Budget is close to the declared per-arm cap:** 1,218,440 / 1,227,380 of 1,250,000 each (total 2,445,820 of 2,500,000). The hard stop did not fire; a larger horizon would need a new declared budget.
7. **Provider monetary cost is not reported:** `cost.usd` is `null`; tokens and wall seconds are recorded. `dirty=false` and `reset_verified=true` in both summaries.
8. **Both S1 and S2 ran on the same provider/model** (`deepseek-flash`); no second-provider or cross-provider claim.

---

## A8 — Scope boundary

**Claim.** `automation/workflow/check-role-scope.sh implementer main` -> `check-role-scope: OK (implementer, base=main)`. Changed paths are the declared `ImplementerWrite` areas: `src/socius_engine/{domain,orchestrator,graph,simulation}/**`, `benchmarks/harness/{metrics,scale,ab_external}.py`, `benchmarks/results/**` (D56 manifest pair/eligibility, probe summaries/spec, re-stamped mock summaries; probe traces are gitignored and not committed), `scenarios/scale-20.json`, `tests/**`, `docs/engineering/{API.md,AUDIT_ANSWERS.md}`. Necessary wiring companions outside the literal header subpaths: `src/socius_engine/api/engine.py:864`, `src/socius_engine/cli/commands/run.py:143` and `src/socius_engine/cli/commands/bench.py:119-140,190,402,430-455` — required to wire `Settings.cognitive_budget` into the scheduler (D56-D5) and to put the shared society block into the `socius bench` rows (D56-T2). No edits to `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `docs/thesis/**`, the DOCX, `world/**`, `automation/**`, `tools/**`, `Makefile`, or `.env`. No D57+ feature (no clock granularity/sub-tick, multi-client/wire protocol, human participant, geometry, UI, second provider, or 200+ provider run). No historical provider arm/summary was re-run or edited.

---

## A9 — Digest/back-compat (what in `TickReport`/digest changed and why)

**Claim.** `TickReport` gained one replay-state field: `routine: tuple[RoutineRecord, ...] = ()` (`src/socius_engine/domain/decision.py:360-362`), intentionally **covered** by `deterministic_digest()` rather than excluded as diagnostics (`decision.py:389-430` does not exclude it). Because the field is part of `model_dump(mode="json")`, the canonical digest for every tick moved once (including reports with an empty `routine`); the pinned digest in `tests/unit/test_d54_recorded_ingress.py:363` was updated from `503b6fdc…` to `d3098247…` with the rationale comment at `:375-380`. This is the expected behaviour change recorded by D56-T5/A9: the routine record must be tamper-evident and replay-identical. New positive/negative tests pin that a changed/removed routine record changes the digest (`tests/unit/test_d56_domain.py:78`, `tests/unit/test_d56_routine_tick.py:293`) and that replay reproduces routine records and digest (`:311`). No prompt/schema/dispatch semantics changed: the V1 manifest pair is byte-identical (`ab-d56-manifests/eligibility.json:1-16`, verdict `mock_restamp`); historical committed provider summaries are not retro-edited. The `TickReport`/digest change is additive to the report schema and does not alter the action/schema/wire surface; all D54 digest/replay tests, D55 session rewind/bootstrap tests and D53 API/CLI parity tests remain green in the 1266 unit/contract/e2e + 173 integration + 6 concurrency runs.

---

## A10 — Tech-debt observations (not fixed in this gate)

1. **Initial routine-only window** — with the default ASLEEP start and a fixture without initial events, the first ~10 ticks have zero active agents (routine-only); the scale fixture or scheduler start could seed an initial stimulus or a shorter wake deadline in a later gate (observe in longer-horizon probes).
2. **Sparse generated trust graph** — `worldgen` seeds a one-parent KNOWS chain (19 directed edges for 20 agents, density 0.05); a richer social topology would make trust-graph-shape metrics more informative (fixture/content change, out of scope here).
3. **TraceWriter append pitfall** — `TraceWriter` opens traces in append mode; re-running `socius bench` into an existing output directory appends to existing trace files (and can duplicate tick lines / slow consistency checks). The re-stamp cleared the traces directory; a later cleanup could make bench tracing truncate or archive per run.
4. **`scale.py --real-provider` remains unwired** — mock-only by design (D56-D1); the recorded provider probe is `ab_external.py`, not a 200+ real-provider run.
5. **Probe budget headroom** — the 20-tick arms used 97.5 %/98.2 % of their 1.25 M per-arm budget; a longer horizon needs a new declared budget or shorter per-arm horizon (not a defect; recorded for the next scale gate).
6. **Probe traces** — probe trace files are gitignored and intentionally not committed; only the JSON summaries/spec are committed (existing policy).

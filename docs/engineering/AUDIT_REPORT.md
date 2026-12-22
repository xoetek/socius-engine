# AUDIT_REPORT

Gate: D56
Commit: 11e034f71a7d8d994f96a8cce848242f82e273d6
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 118 — independent feature audit of **D56** (societal scale mode: deterministic off-stage
> routine, additive society metrics, 20-agent fixture + harness honesty, recorded 20-agent provider
> scale probe; integration roadmap #4, promotes D18 off-stage routine half, rider D17 scale half)
> on `feature/d56-societal-scale`. Contract read from `main` (`docs/engineering/TASKS.md`: `Gate:
> D56`, `Lifecycle: feature`, `Worktree: .worktrees/d56-societal-scale`, `Branch:
> feature/d56-societal-scale`), resolved with `automation/workflow/gate-root.sh --status`. All
> evidence was read from the recorded worktree; `main`'s older `AUDIT_REPORT.md` was not audited.
> `TASKS.md` records no waiver for this gate.
>
> Audited branch tip / gate-root `HEAD` `11e034f71a7d8d994f96a8cce848242f82e273d6`
> (implementation `4377942deb58d8b84e9a4b0f3a2e3775de3929bc` + regression test
> `1f928d6f4fab953b8f26f41a929df0d7ee1684c7` + evidence/probe/re-stamp
> `11e034f71a7d8d994f96a8cce848242f82e273d6`). `main` is
> `9f3dbd168c087adb5cd9ea4068e21bbe881b5e71` and is an ancestor of HEAD (`git merge main` would
> be `Already up to date.`; `Contains main: yes`). Read-only audit: only this report was written and
> committed; no source, tests, benchmarks, world, automation, tools, Makefile, DOCX, README, TASKS,
> BACKLOG, TECH_DEBT or AUDIT_ANSWERS was edited; nothing was merged or pushed.

---

## Verdict
PASS

Every D56 requirement (D56-T1…T5 and decisions D56-D1…D5) is implemented, tested with tests that
fail if the behaviour is removed, and independently reproduced on the recorded worktree. The
off-stage routine is deterministic, reported on `TickReport.routine`, covered by the digest,
replay-identical, prompt/schema-neutral and performs no extra character-state write. The additive
`society` block exists in `metrics_from_reports` and is carried by `socius bench`, `scale.py` and
the probe summary. The deterministic 20-agent fixture is present and task-solvable. The recorded
provider probe is clean (`dirty=false`, 20 agents, seeds 42/43, one provider with resolved model id,
20 ticks each, 2,445,820 of the declared 2,500,000 tokens, `budget_ok=true`, `incomplete=false`).
The prompt manifest pair is byte-identical (`mock_restamp`), the mock summaries are re-stamped at
`1f928d6` (`dirty=false` on all 30 + 40 rows) with only the new `society` column plus `commit`/
`wall_s` moved, and lint/format/strict mypy/unit-contract-e2e/integration/concurrency/`make audit`/
scope check are green.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d56-societal-scale` (matches `TASKS.md`) |
| Branch | `feature/d56-societal-scale` (matches `TASKS.md`) |
| Audited HEAD | `11e034f71a7d8d994f96a8cce848242f82e273d6` |
| Implementation commit | `4377942deb58d8b84e9a4b0f3a2e3775de3929bc` |
| Test/re-stamp/probe commit | `1f928d6f4fab953b8f26f41a929df0d7ee1684c7` |
| `main` | `9f3dbd168c087adb5cd9ea4068e21bbe881b5e71`, ancestor of HEAD |
| Worktree state | clean (`git status --porcelain` empty) before audit commands |

```text
$ automation/workflow/gate-root.sh --status
Gate: D56
Lifecycle: feature
Branch: feature/d56-societal-scale
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d56-societal-scale
HEAD: 11e034f
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d56-societal-scale (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)
```

`git diff --name-status main...HEAD` has 35 changed paths, all inside the D56 contract:
`benchmarks/harness/{ab_external,metrics,scale}.py`, `benchmarks/results/{summary.csv,summary.json,ablations/summary.csv,ablations/summary.json}`, the committed manifests/probe summaries (`benchmarks/results/external/ab-d56-manifests/*`, `benchmarks/results/external/d56-scale-probe/*`), `scenarios/scale-20.json`, `src/socius_engine/{domain,orchestrator,graph,simulation}/**`, the disclosed `Settings.cognitive_budget`/`socius bench` wiring companions (`src/socius_engine/api/engine.py:861-864`, `cli/commands/run.py:140-143`, `cli/commands/bench.py:119-140,185-190,399-402,425-455`), `tests/**`, `docs/engineering/{API.md,AUDIT_ANSWERS.md}`, and no `world/**`, `automation/**`, `tools/**`, `Makefile`, DOCX, `README.md`, `docs/thesis/**`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md` or `AUDIT_REPORT.md` change. `automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`. No D57+ feature was implemented early.

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| **Contract / worktree resolution** | PASS | `gate-root.sh --status` → `Gate: D56`, `Lifecycle: feature`, recorded branch/worktree, `HEAD: 11e034f`, `Contains main: yes`, `Clean: yes`. No waiver, no `Worktree: none`, no `Lifecycle: merged`. `main` (`9f3dbd1`) is an ancestor of HEAD. |
| **D56-T1 / D56-D2 — deterministic off-stage routine** | PASS | Closed set `ROUTINE_KINDS = ("rest", "keep", "drift", "tend")` and deterministic mapping via `derive_seed(session_seed, tick, agent_key)` in `src/socius_engine/domain/routine.py:18-24,33-34`; validated `RoutineRecord` at `routine.py:37-51`; exported at `domain/__init__.py:155,208-210`. Dedicated `TickReport.routine` field at `domain/decision.py:360-362` (the recorded choice; no `agents[]` duplication) and it is **not** in the digest exclusion set (`decision.py:389-430`), so it is covered. `ActivationScheduler` puts transit/cooldown/ASLEEP/over-budget agents into `plan.deferred` (`orchestrator/activation.py:101-146`) and `fail_closed_plan` defers all (`activation.py:163-181`); `TickEngine._routine_records` emits exactly one sorted record per deferred agent, excluding active (`tick_engine.py:1226-1244`), called at `tick_engine.py:656`, with the character pass unchanged (`tick_engine.py:1246-1360`). Tests: `tests/unit/test_d56_domain.py:32,37,46,61,66,78`; `tests/unit/test_d56_routine_tick.py:211` (one sorted record per deferred), `:227` (active emits none), `:241` (fail-closed), `:255` (same seed/tick identical digest), `:270` (different seed differs), `:293` (tamper/drop changes digest — negative), `:311` (replay reproduces records + digest), `:329` (only `character_tick` writes), `:381` (`test_character_writes_identical_with_and_without_routine_pass` — the added regression test from `1f928d6`; fails if the routine pass writes character state), `:441` (no runner/repository/writer/inference needed — pure engine pass). `test_d54_recorded_ingress.py:375-380` updates the pinned digest with rationale (D56/A9 expected additive replay-field change). All green in the 1266-test run. |
| **D56-T2 / D56-D3 — additive society metrics** | PASS | `trust_graph_shape` (`benchmarks/harness/metrics.py:1911-1941`), honest unavailable-vs-injected `_trust_graph_block` (`:1944-1984`), `society_from_reports` (`:1987-2118`) and the additive `society` key in `metrics_from_reports` (`:2563-2568`) implement: `turns_per_tick` (`turns/ticks`, 0-safe), `task_throughput_per_world_day` + detail using `domain.day_clock.TICKS_PER_DAY` (imported, not a new constant), `trust_graph` (nodes/edges/mean_degree/density/relationship_deltas/definition, `available:false` without a snapshot), `speech` reusing `degeneracy.by_speaker` (`source: degeneracy.by_speaker`), `activation_routine` (`mean_activation_ratio`, `routine_per_tick`, `routine_records_total`, `routine_agent_share_per_tick`, `routine_kinds`), and `social_threads` as a pointer only (`reused_from: evaluation`, keys list, no duplicated values). Read-only query `src/socius_engine/graph/cypher/read/graph_shape.cypher:1-8`, exposed as `GraphRepository.graph_shape()` (`graph/repository.py:116-126`), injected by `benchmarks/harness/scale.py:162-168`, `benchmarks/harness/ab_external.py:746-760`, and `cli/commands/bench.py:428-437,455`. Tests: `tests/unit/test_d56_society_metrics.py:203,231,309,323,351,375,426` (synthetic values `turns_per_tick==1.025`, throughput `1.0` over 2 world-days, mean activation `0.3125`, routine shares/kinds, speech equals degeneracy, empty reports zeros/empties with D50/D55 keys preserved, no duplicated social-thread keys); `tests/unit/test_d56_bench_society.py:30,63`; `tests/unit/test_d56_domain.py:90`. All green. |
| **D56-T3 — 20-agent fixture + harness honesty** | PASS | `scenarios/scale-20.json` matches `worldgen.generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)` byte-for-byte; worldgen additions use a separate RNG stream (`simulation/worldgen.py:34-38`) so existing draws stay stable, add `CONNECTS` chain (`:100-110`), task-owned items + `item_owned` condition (`:112-126`) and `PRACUJE_W` facts (`:128-141`). Tests: `tests/unit/test_d56_worldgen.py:56` (deterministic), `:63` (connected routes, items/facts, every task condition valid and satisfiable — assignee owns the item), `:99` (file equals generator exactly), `:115` (200-agent pins 200/20/10); `tests/integration/test_d56_scale_mode.py:94` (mock run at 20 agents, 3 COMMIT ticks, `0.0 < activation_ratio < 1.0`, `cognitive_active + deferred_turns == 20`, one sorted routine record per deferred agent, identical digests/routine across two runs). D56-D5 dead knobs are wired, not left dead: `benchmarks/harness/scale.py:92,152,218` passes `--cognitive-budget` (default 160, `:210`) into `ActivationScheduler`; `Settings.cognitive_budget` is passed by `create_engine` (`api/engine.py:864`), `socius run` (`cli/commands/run.py:143`) and `socius bench` (`cli/commands/bench.py:402`), default unchanged 160. `scale.py` keeps legacy keys and adds the shared `society` block, `society_source` and `VOCABULARY_NOTE` (`scale.py:84-95,179,185-187`). `ab_external.py` adds `--scenario` (roster derived from the fixture, not hardcoded: `:150-216,611-614`), `--batch-size` passthrough via `BatchCoordinator` (`:706-709,2495-2503`) and `--budget-tokens` with an after-tick stop rule (`:729-736`) and honest `declared_budget_tokens`/`budget_tokens_used`/`budget_ok`/`incomplete` shaping (`:356-452`); summary adds roster/scenario/batch size/model tiers/cost/society (`:452-590`). Tests: `tests/unit/test_d56_ab_scale.py:62,74,86,132,139,294,307,316` and `tests/unit/test_d56_routine_tick.py:459,494,513`. All green. |
| **D56-T4 / D56-D4 — recorded 20-agent provider probe** | PASS | Committed under `benchmarks/results/external/d56-scale-probe/`: `matrix-spec.json` (two serial arms `B_d56_s42`/`B_d56_s43`, ticks 20, planner true, s2 true, database `neo4j`), both `summary.json`, `matrix-summary.json` (`completed: 2, failed: 0`). Independently read from the worktree: both arms have 20 agents (`agent_0000`…`agent_0019`), scenario `scale-20-42`/`scale-20-43`, `batch_size=4`, `ticks_completed=20/20`, `seed` 42/43, `commit=1f928d6f4fab953b8f26f41a929df0d7ee1684c7`, `dirty=false`, `reset_verified=true`, `capture_rejections=true`, `planner=true`, provider `deepseek`, endpoint `https://api.deepseek.com`, `model_tiers.s1` and `.s2` both `deepseek-flash` → `{"id":"deepseek-flash","name":"DeepSeek-V4.1-Flash","owned_by":"deepseek"}`. Recorded numbers: seed 42/43 turns 169/182, calls/attempts 208/209 and 208/208, tokens 1,218,440 (prompt 1,065,301 + completion 153,139) / 1,227,380 (1,068,253 + 159,127), total both arms **2,445,820 ≤ 2,500,000** declared (per-arm 1,250,000), `budget_ok=true`, `incomplete=false` in both; wall 471.2 s / 471.27 s; `cost.usd=null` disclosed with token/wall note; degraded 7/4 (`E_SCHEMA_TYPE: 7/4`, pooled 11/351 = 0.0313), `conflict_retry=0`; society `turns_per_tick` 8.45/9.1, throughput 14.0/16.0 (`verified_task_closures` 14/16 over 1.0 world-day, `TICKS_PER_DAY=20`), trust graph nodes 20 / edges 19 / mean_degree 0.95 / density 0.05 / relationship_deltas 0, speech 99/113 utterances across 19 distinct speakers each, activation mean 0.4225/0.455, routine total 231/218 with per-tick arrays and kind histograms; D50 threads reused from `evaluation` (`thread_count` 42/47, longest 9, both 18). SHA-256 independently verified: `B_d56_s42/summary.json` `2e02f455…`, `B_d56_s43/summary.json` `db304e96…` (matching `AUDIT_ANSWERS.md`). `matrix-summary.json` arms both `status: completed`, `incomplete: false`. A7's honest-reading limits (initial 10-tick zero-activation window, static trust graph, non-zero degradation, single provider/two seeds, no 200+ provider claim, budget headroom, null monetary cost, same provider for S1/S2) are consistent with the committed summaries. |
| **D56-T5 — manifest pair, eligibility, mock re-stamp** | PASS | `benchmarks/results/external/ab-d56-manifests/{base,new}.json` are byte-identical (SHA-256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222`; canonical SHA-256 `71c0f40a246eae8506becf74122d3e061531e6a9ce2cbe6d1a3f91f6c11fc39a`), and a fresh `tools/prompt_manifest.py manifest --s2` from the audited tree byte-matches `new.json` (`MANIFEST_MATCH`). `eligibility.json` (SHA-256 `baafc884…`) reports `hashes_equal: true`, `changed_hashes: []`, `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`, `pair_required: false`, `activation_count: 2`, `verdict: "mock_restamp"`, `reasons: []`. Independent CSV diff vs `main`: `summary.csv` 30 rows and `ablations/summary.csv` 40 rows gain only the `society` column; among pre-existing columns only `commit` (30/30, 40/40 — all `1f928d6…`) and `wall_s` changed; zero rows changed any other pre-existing metric (`active_turns`, `activation_ratio`, `calls_per_tick`, context tokens, `degraded`, `agent_ticks`, `consistency_ok`, …). Same-row check on `summary.json`/`ablations/summary.json`: all 30 + 40 rows `dirty=false` and `commit=1f928d6…`. This matches the honest re-stamp disclosure (not falsely claimed as "only commit/wall_s"). |
| **D56-T5 / A6 — regression, lint, typecheck, suites, audit** | PASS | Ran independently from the worktree: `UV_CACHE_DIR=$PWD/.venv/.cache/uv make audit` → `audit: 0 fail, 1 warn, 9 info` (rc=0); the single WARN is the documented TD-010 DOCX checkout-mtime artefact `DOCX is older than its sources`, and both bench rows report `INFO bench stamped 1f928d6f4fab953b8f26f41a929df0d7ee1684c7; only docs/artefacts changed since …`. `uv run ruff check .` → `All checks passed!` (rc=0); `uv run ruff format --check .` → `260 files already formatted` (rc=0); `MYPY_CACHE_DIR=/tmp/audit-d56-mypy uv run mypy --strict src/socius_engine` → `Success: no issues found in 93 source files` (rc=0). `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `1266 passed in 4.81s` (rc=0). Integration with the environment-only shim (`PYTHONPATH=/private/tmp/d70-shim NEO4J_DATABASE=neo4j UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider`) → `173 passed in 22.26s` (rc=0); concurrency same environment → `6 passed in 3.45s` (rc=0). (A first integration attempt on the shared Neo4j failed `test_consistency_check` on a pre-existing leftover ambient node and `test_d53_packaging` only because the worktree-local uv cache lacked offline `hatchling`; rerunning with the shared runtime cache after fixture cleanup gave 173/173 — environment-only, not a tree defect.) Named pins stayed green inside those runs: `test_activation_signals.py`, `test_d50_evaluation.py`, `test_scale_world.py`, `test_d37_bench.py`, `test_d36_tick.py`, `test_determinism.py`, `test_d55_interactive_profile.py`. |
| **A7 — honest reading** | PASS | The reading matches the committed summaries (single provider, two seeds, 20 agents/20 ticks; zero-activation ticks 0–9 in both arms disclosed; static trust graph; non-zero degradation; no 200+ provider claim; budget total 2,445,820/2,500,000; null USD cost; same S1/S2 provider). No metric carries a pass/fail threshold. |
| **A8 — scope boundary** | PASS | `check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`. Necessary wiring companions (`api/engine.py`, `cli/commands/run.py`, `cli/commands/bench.py`) are disclosed in A8 and required by D56-D5/T2; no forbidden path changed, no D57+ scope, no historical provider summary edited/re-run. |
| **A9 — digest/back-compat** | PASS | `TickReport` gains one additive replay field `routine` (`domain/decision.py:360-362`), intentionally digest-covered, not excluded; the pinned D54 digest test is updated with rationale (`tests/unit/test_d54_recorded_ingress.py:375-380`), positive/negative digest tests exist, and D54/D55 replay/rewind tests remain green in the 1266 + 173 + 6 suites. No prompt/schema/dispatch change (manifest identical). |
| **A10 — tech-debt observations** | PASS | A10 records observations only (initial routine-only window, sparse seeded trust graph, `TraceWriter` append pitfall, mock-only `scale.py --real-provider`, probe budget headroom, gitignored traces); none is fixed in-gate and none is claimed as a defect fix. |

## Blockers

None. No behavioural, API, schema, prompt/dispatch, budget-honesty, benchmark-honesty or scope blocker was found.

## Required remediation for this gate

None. D56 is ready for merge. (The architect owns the README milestone/status row and merge record; this audit did not edit `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md` or any source/test/benchmark file.)

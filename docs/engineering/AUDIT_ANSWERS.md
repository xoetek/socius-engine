Gate: D75
Round: D75-R1
Status: READY_FOR_AUDIT

> **D75 staggered activation: per-tick active budget (run-quality roadmap #5).** Worktree
> `.worktrees/d75-activation-pacing`, branch `feature/d75-activation-pacing`.
> Implementation commit: `7557b40556878dbd8da357dce8a1798424d943fc`
> (`D75-T1/T2: per-tick active budget default 8, deterministic cap and harness wiring`).
> Branch base: `main` `1879c81` (D75 gate-open commit; code baseline cleanup-D74 `f09aafc`).
> Evidence commit: the branch tip containing this file, the D75 manifest pair, the recorded
> treatment summary and the re-stamped mock benchmark summaries.
>
> **Subagents used** (routing table, `agentScope="both"`, `confirmProjectAgents=false`,
> sequential in this same worktree — no parallel writers; no built-in `worker`/`tester`):
> - **impl-orchestrator** — `src/socius_engine/config/settings.py`,
>   `src/socius_engine/orchestrator/activation.py`, `tests/unit/test_d56_routine_tick.py`
>   (updates the intentional default pin to 8), `tests/unit/test_d75_activation_pacing.py`.
>   Verified the existing `api/engine.py` / `cli/commands/run.py` / `cli/commands/bench.py`
>   wiring and the bench `activation` ablation (`10_000`).
> - **impl-bench** — `benchmarks/harness/ab_external.py`, `tests/unit/test_d75_ab_pacing.py`.
> The lead implementer edited `docs/engineering/API.md`, generated the manifest pair / provider
> arm / mock re-stamp, ran the full suites and wrote this evidence file.
>
> Environment notes: the worktree's gitignored `.env` still carries `COGNITIVE_BUDGET=160` from the
> old baseline, so the recorded treatment arm explicitly passes `--cognitive-budget 8`; the
> product default in a clean environment is 8. The provider arm ran on the loopback Neo4j test
> container (`bolt://localhost:7688`, `neo4j`/`testpass`, database `neo4j`); the integration and
> concurrency suites ran afterwards through the environment-only `/private/tmp/d70-shim`
> testcontainers shim pointing at the same container (database cleared between the provider run
> and the suites; no concurrent DB use). `UV_CACHE_DIR` for `uv run` used the worktree
> `.venv/.cache/uv`; the packaging integration test used the shared read-only cache via
> `.venv/bin/python`, which copies it to a writable temp dir as designed.

## A1 — One per-tick active budget (setting + scheduler + ordering + deferred routine)

**Decision (D75-D1).** Reused the existing `Settings.cognitive_budget` /
`ActivationScheduler.cognitive_budget` as the per-tick active-agent cap (no new setting, no new
env var). Default changed **160 → 8** in both places:
`src/socius_engine/config/settings.py:154-157` (`cognitive_budget: int = Field(8, ge=1)`,
validated `>= 1`) and `src/socius_engine/orchestrator/activation.py:75` (keyword-only default 8,
with defensive programmatic validation rejecting bool / non-int / `< 1` at `:79-87`). The value 8
is `ceil(20 * 0.4)` at a 20-agent world: the old 160 never bit there, so 15–20 agents woke every
tick after the quiet start; 8 bounds the active set and defers the rest. All signal weights,
`DEFAULT_THRESHOLD`, `NEED_WEIGHT`, `max_silence_ticks`, the anti-starvation deadline formula and
the existing sort order (forced first, score desc, agent key) are unchanged:
`activation.py:32-43,138-156`. Over-cap eligible agents are deferred with
`budget_capped(...)` reasons (`:150-153`), and deferred agents still emit their deterministic D56
`RoutineRecord` (verified through `TickEngine`; `tick_engine.py:1744-1764`).

**Wiring (D75-T1).** `api/engine.py:1582`, `cli/commands/run.py:188` and
`cli/commands/bench.py:402` already pass `Settings.cognitive_budget` into
`ActivationScheduler`; `bench.py:409-412` keeps the deliberate over-budget `activation` ablation
(`threshold = -1e9`, `cognitive_budget = 10_000`). `benchmarks/harness/scale.py` is untouched
(its `--cognitive-budget` CLI default 160 pin stays green). Documentation updated at
`docs/engineering/API.md:228-242`.

**Tests.** `tests/unit/test_d75_activation_pacing.py:48` (Settings + scheduler default 8), `:53`
and `:61` (validation of `0`, negative, bool, float, string, `None`), `:69` (20 all-starving
agents at tick 50 -> exactly 8 active, 12 deferred, `budget_capped(...)`, ACTIVE/ASLEEP state),
`:94` (input-order independent and repeatable), `:113` (higher score wins under the cap), `:133`
(forced-first and event priority preserved), `:212` (`TickEngine` emits exactly 12 sorted
`RoutineRecord`s for the budget-deferred agents; disjoint union of all 20; active 8), `:238`
(identical second run routine records and digest), `:252` (entrypoint wiring source pins), `:267`
(ablation budget 10_000 activates all 20 while default caps at 8). Updated pin:
`tests/unit/test_d56_routine_tick.py:512` (`Settings.cognitive_budget` default is 8). Existing
pins stay green: `tests/unit/test_activation_signals.py:165-174` (weights/threshold), `:105-150`
(budget 3/1), `tests/unit/test_d36_tick.py:157-169` (deadline formula),
`tests/unit/test_d56_routine_tick.py:459-507` (cap + `create_engine` wiring),
`tests/unit/test_d56_ab_scale.py:307-313` (scale scheduler / 160 CLI default).

**Command + output.**
```text
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run pytest \
    tests/unit/test_d75_activation_pacing.py tests/unit/test_d75_ab_pacing.py \
    tests/unit/test_activation_signals.py tests/unit/test_activation.py \
    tests/unit/test_d56_routine_tick.py tests/unit/test_d36_tick.py tests/unit/test_d56_ab_scale.py \
    -q -o addopts="" -p no:cacheprovider
68 passed in 0.69s
```

## A2 — `ab_external` wiring + summary recording; bench ablation intact

**Claim.** `benchmarks/harness/ab_external.py` now resolves the per-tick active budget
(`_resolved_cognitive_budget`, precedence CLI/spec > `settings.cognitive_budget` > Settings default
8; negative rejected) at `:472-492`, adds the `--cognitive-budget` flag (`:2968-2975`, `0` =
setting), and passes `scheduler=ActivationScheduler(cognitive_budget=cognitive_budget)` into
`TickEngine` (`:857`), so the harness no longer runs the inert default by omission. The summary
adds an additive `activation_scheduler` block (`:603-625`, emitted at `:685`) recording
`setting`, `cognitive_budget`, `ticks`, `per_tick_active`, `active_histogram` (string keys sorted
numerically), `max_active_observed` and `ticks_at_cap`; `_run` passes the resolved knob to the
summary at `:1010`. Matrix specs accept `cognitive_budget` (int `>= 1`, bool/float/string/None
rejected) at `:1033,1169-1173`, merge it over CLI defaults at `:1212-1222`, and record the
resolved value in arm records in both `_execute_arm` (`:1258,1311,1325`) and `assemble_matrix`
(`:1960,1975,2004`) so run/assemble remain byte-identical. `socius bench`'s activation ablation
semantics are intact (`bench.py:409-412`), additionally pinned by behaviour at
`tests/unit/test_d75_activation_pacing.py:267`.

**Tests.** `tests/unit/test_d75_ab_pacing.py:144` (precedence/default/fallback), `:170`
(negative rejected), `:180` (exact `activation_scheduler` block + numeric histogram key order),
`:202` (setting/explicit/default sources and `ticks_at_cap`), `:231` (empty reports honest
zeros), `:243` (CLI help exposes `--cognitive-budget`), `:255` (CLI rejects negative), `:262`
(`_run` source pin: `TickEngine` gets the scheduler), `:277` / `:296` / `:301` / `:306` (matrix
spec accept/reject, merge, record and byte-identical run/assemble).

**Command + output.**
```text
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run pytest \
    tests/unit/test_d75_ab_pacing.py tests/unit/test_ab_external.py tests/unit/test_d56_ab_scale.py \
    tests/unit/test_d56_society_metrics.py tests/unit/test_d75_activation_pacing.py \
    tests/unit/test_d50_evaluation.py tests/unit/test_d71_measurement_truth.py \
    -q -o addopts="" -p no:cacheprovider
98 passed in 0.95s
```

## A3 — Manifest: `behaviour_sha256` moved, prompt hashes unchanged, `pair_required`

**Claim.** The behaviour knob is already a D72 `behaviour_sha256` input
(`tools/prompt_manifest.py:204-232`: `activation.cognitive_budget` signature default at `:213-215`
and `settings.cognitive_budget` field default at `:223-225`); because the default moved 160 → 8,
only `behaviour_sha256` moves. No prompt text, action schema, S2 prompt/schema, repair text,
fixture or mock context changed.

Manifest pair (`--s2 --ticks 1 --context-budget 1200 --fixture world/demo_v1.json`; base generated
from `main` in a temp `git archive` with the worktree venv, new generated from implementation
commit `7557b40`):
- `benchmarks/results/external/ab-d75-manifests/base.json` — sha256
  `5cf01d56f1a4d1de8e8122786a6fedb75a1fcf8e93cab62f062769769a3b43d8`, behaviour
  `f2551d4cdc63069ba92a7ae168eb98d49d429afac761d6dbff2c7b9a5bb75bac` (matches D74 `new.json`
  baseline).
- `benchmarks/results/external/ab-d75-manifests/new.json` — sha256
  `dedab6cd012def1d8d5fdbe8de5089d4a9d6aafb5af361f97c158880d4d0bf39`, behaviour
  `268b0d62c2ce9c63dafda1bac09772f8f17b428c3b352666e5e530e3cd4e110e`.
- `benchmarks/results/external/ab-d75-manifests/eligibility.json` — sha256
  `ebac3e94eb2302432fb3a7ea26b3f0db39619331625b9fbaa0ab892a8d45511a`; verdict
  `pair_required: true`, `reasons: ["manifest_hash_changed"]`, `changed_hashes:
  ["behaviour_sha256"]`, `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`,
  `activation_count: 60` (recorded cap-bound ticks, see A4).

**Tests.** `tests/unit/test_prompt_manifest.py:190` and `:226` pin that changing the
`ActivationScheduler` / `Settings` `cognitive_budget` default moves ONLY `behaviour_sha256`;
`:272` pins that a behaviour-only diff yields `pair_required`. All existing manifest tests stay
green (`tests/unit/test_prompt_manifest.py` in the full unit run below). `system_prompt_sha256`
and all six `mock_context_sha256.*` entries are byte-identical base vs new.

**Command + output.**
```text
$ .venv/bin/python tools/prompt_manifest.py manifest --s2 --ticks 1 --context-budget 1200 \
    --fixture world/demo_v1.json --out benchmarks/results/external/ab-d75-manifests/new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility \
    --base .../ab-d75-manifests/base.json --new .../ab-d75-manifests/new.json \
    --activation-count 60 --out .../ab-d75-manifests/eligibility.json
# changed_hashes=["behaviour_sha256"], pair_required=true, verdict=pair_required
# prompt hashes equal: system_prompt_sha256 True, mock_context_sha256 True; no other top-level diff
```

## A4 — Recorded 80-tick pair, pacing histogram, metric tables, activation count, negatives

**Baseline (reuse, verified).** Per D75-D4 the base is the D74 treatment arm
`benchmarks/results/external/ab-armB-d74/summary.json` (`commit=12e4358`, 80/80 ticks,
`dirty=false`, resolved `DeepSeek-V4.1-Flash`). The code delta between that arm's commit and the
branch base is empty:
`git diff --name-only 12e4358 main -- src benchmarks/harness` -> no output. So no second base
spend was made; `ab-armB-d74` is untouched.

**Treatment arm (implementation commit `7557b40`, clean tree).** Output
`benchmarks/results/external/ab-armB-d75/summary.json` (sha256
`52cd68f6f453a8b460ca3073e5317d6cf007e6da24b6f75b3d2616e4304b028e`,
`commit=7557b405…`, `dirty=false`, `reset_verified=true`). Canonical command recorded in the
summary:
```text
uv run python benchmarks/harness/ab_external.py --arm B_d75 --ticks 80 --seed 42 \
  --scenario scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 \
  --budget-tokens 12000000 --cognitive-budget 8 --capture-rejections \
  --out benchmarks/results/external/ab-armB-d75 --database neo4j
```
Invoked in this worktree with `NEO4J_URI=bolt://localhost:7688 NEO4J_USER=neo4j
NEO4J_PASSWORD=testpass NEO4J_DATABASE=neo4j`, `.venv` Python via `uv run`, scenario label
`scale-20-42`; model `deepseek-flash` resolved to `DeepSeek-V4.1-Flash`; `ticks_completed=80`,
`incomplete=false`, `budget_ok=true`; traces are gitignored and not committed.

**Per-tick active-count histogram (main outcome, no thresholds).** Base per-tick active is
derived as `20 - routine_per_tick` (the old summary predates the explicit
`activation_scheduler` block; in both arms active + deferred = 20 and `sum(active)=turns`).
Treatment summary carries explicit `activation_scheduler.per_tick_active` (verified identical to
`20 - routine_per_tick` on all 80 ticks).

| active count in a tick | Base `ab-armB-d74` | Treatment `ab-armB-d75` |
|---|---|---|
| 0 (ticks 0–9 routine only) | 10 | 10 |
| 3 / 4 / 5 / 6 / 7 | 0 / 0 / 4 / 0 / 0 | 2 / 1 / 2 / 2 / 3 |
| 8 (cap) | 1 | **60** |
| 9–14 | 25 | **0** |
| 15–20 | **40** | **0** |
| 20 (all awake) | 7 | 0 |
| max active observed | 20 | **8** |
| ticks with active > cap (8) | 65 | **0** |
| ticks 0–9 active | 0 | 0 (routine-only maintained: 20 `RoutineRecord`s/tick) |
| ticks 10–79 active | min 5, max 20 | min 3, max 8 (60 at cap, 10 below cap) |

**Pacing / routine metrics.**

| Metric | Base `ab-armB-d74` | Treatment `ab-armB-d75` |
|---|---|---|
| `mean_activation_ratio` | 0.6138 | 0.3331 |
| `routine_records_total` | 618 | 1067 |
| `routine_per_tick` total (ticks 0–79) | 618 (20×10, then 0–15) | 1067 (20×10, then 12 mostly; 867 post-wake) |
| `routine_agent_share_per_tick` | 0.3863 | 0.6669 |
| `routine_kinds` | `drift 160, keep 136, rest 174, tend 148` | `drift 261, keep 257, rest 284, tend 265` |
| `agents_silent` / `silent_agents` | `[]` / 0 (20 speakers) | `[]` / 0 (20 speakers) |
| `turns_per_tick` | 12.275 | 6.6625 |
| `task_throughput_per_world_day` | 10.75 | 8.75 |
| tick duration p50 / mean / p95 / max (ms) | 18,729 / 19,153.2 / 40,625 / 68,734 | 9,546 / 11,492.1 / 28,619 / 54,833 |
| `ttft_p50_ms` / `ttft_p95_ms` | 1,779 / 3,397 | 2,067 / 3,866 |

**Turns / tokens / degradation / actions / evaluation.**

| Field | Base `ab-armB-d74` | Treatment `ab-armB-d75` |
|---|---|---|
| ticks completed / requested | 80 / 80 | 80 / 80 |
| declared budget / used tokens | 12,000,000 / 7,696,154 | 12,000,000 / 3,925,699 |
| usage calls / attempts | 1273 / 1275 | 650 / 652 |
| prompt / completion tokens | 6,861,527 / 834,627 | 3,475,183 / 450,516 |
| wall_s | 1532.42 | 919.47 |
| turns / degraded / rate | 982 / 61 / 0.0621 | 533 / 12 / 0.0225 |
| degraded_reasons | `E_SCHEMA_TYPE 60, E_CYPHER_LEAK 1` | `E_SCHEMA_TYPE 10, E_REF_UNKNOWN_NODE 2` |
| conflict_retry | 4 | 0 |
| S2 calls / skipped / barrier_skipped | 14 / 140 / 74 | 15 / 140 / 75 |
| S2 rejection_reasons | `E_EVIDENCE_UNRESOLVED 8` | `E_EVIDENCE_UNRESOLVED 9, E_REF_UNKNOWN_AGENT 1` |
| verified_task_closures / claims / precision | 43 / 55 / 0.7818 | 35 / 49 / 0.7143 |
| actions | `SPEAK_TO 666, MOVE_TO 88, BEGIN_TASK 57, COMPLETE_TASK 55, IMPROVISE 6, PAY_GOLD 4, INTERACT_WITH 1, WAIT 105` | `SPEAK_TO 323, MOVE_TO 73, BEGIN_TASK 57, COMPLETE_TASK 49, IMPROVISE 7, WAIT 24` |
| `effect_changes` / `stimulus_followups` | 1 / 639 | 1 / 245 |
| `thread_count` / `longest_thread_ticks` / `both_speakers` | 202 / 28 / 121 | 125 / 21 / 58 |
| `name_match_ratio` | 0.8979 | 0.8607 |
| trust graph nodes/edges/deltas | 20 / 19 / 0 | 20 / 19 / 0 |

**D71 answerhood and dialogue quality (D74 gains must not collapse — measured, no thresholds).**

| Metric | Base `ab-armB-d74` | Treatment `ab-armB-d75` |
|---|---|---|
| questions | 190 | 118 |
| `answered_any@5` | 150/190 = 0.7895 [0.7261, 0.8414] | 84/118 = 0.7119 [0.6245, 0.7859] |
| `answered_any@15` | 154/190 = 0.8105 [0.7489, 0.8599] | 92/118 = 0.7797 [0.6967, 0.8450] |
| `answered_lexical@5` | 132/190 = 0.6947 [0.6259, 0.7558] | 77/118 = 0.6525 [0.5630, 0.7324] |
| `answered_lexical@15` | 137/190 = 0.7211 [0.6534, 0.7800] | 79/118 = 0.6695 [0.5805, 0.7478] |
| `reply_was_question@5` count / ratio | 28 / 0.1474 | 18 / 0.1525 |
| `reply_was_question@15` count / ratio | 29 / 0.1526 | 19 / 0.1610 |
| `same_tick_replies@5` | 51 | 28 |
| `questions_in_horizon_window@5` / `@15` | 14 / 46 | 8 / 28 |
| `answerable_questions@5` / `@15` | 176 / 144 | 110 / 90 |
| `id_leakage` (utterances) | 62/666 = 0.0931 [0.0733, 0.1176] | 48/323 = 0.1486 [0.1140, 0.1915] |
| `six_gram_reuse.reused_ratio` | 0.0322 | 0.0243 |
| `distinct_opener_ratio` | 0.2027 | 0.2663 |
| `distinct_first_content_token_ratio` | 0.4069 | 0.4551 |

Note: `id_leakage` numbers above are the recorded summary values
(`d['metrics']['degeneracy']['id_leakage']`); the treatment ratio 48/323 = 0.1486 is higher than
base 9.31 % and is recorded as a regression (see negatives).

**Feature firing in the recorded sample (count).** At the recording commit the cap actually fired:
**60 of 80 ticks hit the cap of 8** (`activation_scheduler.ticks_at_cap = 60`, all 60 at active
exactly 8), **0 ticks exceeded 8** (max 8), and **1067 `RoutineRecord`s** were emitted (618 in the
uncapped baseline). The cap-bound tick count `60` is the positive `--activation-count` recorded in
the manifest eligibility file; a zero would have been a negative result.

**Fixed outcome set (count, no thresholds).**

| Outcome | Intended direction | Base -> Treatment | Moved / held / negative |
|---|---|---|---|
| max active per tick (post-wake) | down (<= cap) | 20 -> 8 | moved |
| ticks with 15–20 active | down | 40 -> 0 | moved |
| ticks with active > 8 | down | 65 -> 0 | moved |
| `mean_activation_ratio` | down (paced) | 0.6138 -> 0.3331 | moved |
| `routine_records_total` | up (deferred routine) | 618 -> 1067 | moved |
| turns | down (burst traded for pacing) | 982 -> 533 | moved |
| total tokens | down | 7,696,154 -> 3,925,699 | moved |
| tick duration p50 | down | 18,729 -> 9,546 | moved |
| tick duration p95 | down | 40,625 -> 28,619 | moved |
| degraded rate | down | 0.0621 -> 0.0225 | moved |
| `conflict_retry` | down | 4 -> 0 | moved |
| ticks 0–9 routine-only | maintained | 20 routine/tick -> 20 routine/tick | held |
| `agents_silent` | not increase | 0 -> 0 (20 speakers -> 20 speakers) | held |
| `answered_lexical@5` | D74 gain not collapse (up/hold) | 0.6947 -> 0.6525 | **negative (down)** |
| `answered_any@5` | up/hold | 0.7895 -> 0.7119 | **negative (down)** |
| verified_task_closures | up (fewer closures is a regression) | 43 -> 35 | **negative (down)** |
| claims precision | up/hold | 0.7818 -> 0.7143 | **negative (down)** |
| `id_leakage` | down | 0.0931 -> 0.1486 | **negative (up)** |
| claims_completed_tasks | up/hold | 55 -> 49 | **negative (down)** |

**Activation count = 11 / 19 outcomes moved in the intended direction** (2 held, 6 negative /
regressions, stated not hidden). No threshold is claimed: single seed, one provider, one 80-tick
run per arm, 20 agents.

**Negatives / regressions recorded (D75-D5).** The cap trades burst for pacing: turns fell
982 -> 533 and tokens 7.70M -> 3.93M, but closures fell 43 -> 35, claim precision 0.7818 -> 0.7143,
`answered_lexical@5` 69.47 % -> 65.25 % (`@15` 72.11 % -> 66.95 %), `answered_any@5` 78.95 % ->
71.19 %, `id_leakage` 9.31 % -> 14.86 %, `thread_count` 202 -> 125, `stimulus_followups` 639 ->
245. `six_gram_reuse` improved 0.0322 -> 0.0243, `distinct_opener_ratio` 0.2027 -> 0.2663 and
`distinct_first_content_token_ratio` 0.4069 -> 0.4551,
but those are not the gate's target. Ticks below the cap after wake (10 ticks, min 3) are the
existing cooldown/in-transit/asleep dynamics, not a second cap. `agents_silent` stayed 0 and all
20 agents spoke.

## A5 — No-regression suites, lint, mypy, audit, manifest eligibility, mock re-stamp

**Claim.** After `git merge main` (`Already up to date.`), the final tree is green:
unit/contract/e2e `1565 passed`; integration/concurrency `199 passed`; ruff check + format clean;
mypy strict 98 source files clean; `make audit` 0 fail / 0 warn. Mock scripted benchmarks were
re-stamped at clean implementation commit `7557b40` (`dirty=false`):
`benchmarks/results/summary.csv` 30/30 rows, `benchmarks/results/ablations/summary.csv` 40/40
rows, all stamped `7557b40556878dbd8da357dce8a1798424d943fc`. Semantic diff vs `main` moved only
`commit` and `wall_s` in the JSON rows (verified programmatically: 0 non-commit/wall diffs; the
3-agent demo is below the cap 8, so context tokens/behaviour are byte-identical). Degraded totals
remain 0 (matrix) and 10 (pre-existing activation ablation rows). Manifest pair + eligibility are
in `benchmarks/results/external/ab-d75-manifests/` (A3).

**Commands + output.**
```text
$ git merge main
Already up to date.
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY \
    uv run pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1565 passed in 6.31s
$ PYTHONPATH=/private/tmp/d70-shim \
  UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache \
  env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY \
  .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
199 passed in 29.94s
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" uv run ruff check . && \
  UV_CACHE_DIR="$PWD/.venv/.cache/uv" uv run ruff format --check .
All checks passed!
282 files already formatted
$ MYPY_CACHE_DIR="$PWD/.venv/.cache/mypy" UV_CACHE_DIR="$PWD/.venv/.cache/uv" \
    uv run mypy --strict src/socius_engine
Success: no issues found in 98 source files
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" make audit
audit: 0 fail, 0 warn, 7 info
```
(Run before the evidence commit: `HEAD == 7557b40 ==` the benchmark stamp, so no bench info rows;
after the evidence commit the two rows report only docs/artefacts changed since `7557b40`, still
0 fail / 0 warn.) The integration suite is environment-limited only when the shared cache is not redirected (the
worktree uv cache lacks `hatchling`, so the packaging test needs the shared cache copy path above);
the final run above is the passing one after clearing leftover provider-run graph rows from the
loopback test container. No source/test change was needed for it.

## A6 — Honest reading (single seed, one provider, what a cap does and does not fix)

- **Mechanism proof is deterministic, not the pair.** The cap, validation, priority order,
  input-order independence, deferred `RoutineRecord`s and bench ablation are pinned by unit tests
  that fail if the code is removed (`test_d75_activation_pacing.py`, `test_d75_ab_pacing.py`,
  `test_prompt_manifest.py`). The provider arm is observability: one seed (42), one provider/model
  (`DeepSeek-V4.1-Flash`), one 80-tick run per arm, 20 agents — not a distribution.
- **What the cap fixes.** Ticks 0–9 stay routine-only (measured: 20 `RoutineRecord`s every tick,
  0 turns, unchanged from base); after the need-driven wake the active set is bounded at 8 on
  every tick (60 at cap, 10 below due cooldown/in-transit/asleep, **0 ticks with 15–20 active**
  vs 40 in base). Deferred agents still emit deterministic routine records and nobody is silent
  (`agents_silent=0`).
- **What it does not fix.** A cap trades burst for pacing, not extra capacity: total turns,
  tokens and wall time fall, and the sample shows fewer closures (43 -> 35), slightly lower
  claim precision, lower D74 answerhood ratios (`answered_lexical@5` 69.47 % -> 65.25 %,
  `answered_any@5` 78.95 % -> 71.19 %) and higher `id_leakage`. It does not force a wake in
  ticks 0–9, does not change signal weights/anti-starvation/need dynamics, and is not a
  time-based scheduler. Those are recorded as negatives; no numeric threshold is claimed.
- **Denominators.** Questions fell 190 -> 118 and utterances 666 -> 323 with the lower turn count,
  so answerhood/id-leakage ratios are not directly comparable to raw counts; both count and
  ratio are reported. `id_leakage` scan denominator shrank 666 -> 323 while the ratio rose.

## A7 — Scope boundary

**Claim.** Changes stay strictly inside `ImplementerWrite: src/socius_engine/config,
src/socius_engine/orchestrator, src/socius_engine/api, src/socius_engine/cli, benchmarks/harness,
benchmarks/results, tests, docs/engineering, tools`:
`src/socius_engine/config/settings.py`, `src/socius_engine/orchestrator/activation.py`,
`benchmarks/harness/ab_external.py`, `tests/unit/test_d56_routine_tick.py`,
`tests/unit/test_d75_activation_pacing.py`, `tests/unit/test_d75_ab_pacing.py`,
`docs/engineering/API.md`, `benchmarks/results/{summary.csv,summary.json}`,
`benchmarks/results/ablations/{summary.csv,summary.json}`,
`benchmarks/results/external/ab-armB-d75/summary.json`,
`benchmarks/results/external/ab-d75-manifests/{base,new,eligibility}.json`, and this
`docs/engineering/AUDIT_ANSWERS.md`. No `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`,
`TECH_DEBT.md`, `README.md`, `world/**`, `scenarios/**`, `docs/thesis/**`, DOCX, `automation/**`,
`Makefile`, `pyproject.toml`, `uv.lock`, `.env.example` or `benchmarks/harness/scale.py` change;
no new dependency; no D76+ scope; no `SIGNAL_WEIGHTS`/`DEFAULT_THRESHOLD`/`NEED_WEIGHT`/
anti-starvation change; no time-based scheduler. Historical arms/traces (including
`ab-armB-d74`) are untouched.

**Command + output.**
```text
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
$ git diff --name-only main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md \
    docs/engineering/AUDIT_REPORT.md docs/engineering/TECH_DEBT.md README.md world scenarios \
    docs/thesis .env.example .pi pyproject.toml uv.lock Makefile automation benchmarks/harness/scale.py
(no output)
$ git diff --check main...HEAD -- . ':(exclude)benchmarks/results/summary.csv' \
    ':(exclude)benchmarks/results/ablations/summary.csv'
(clean; the two generator-written benchmark CSVs keep their existing CRLF row endings, same as main)
```

## A8 — Digest / back-compat (what moved, what did not)

**Claim.** Only `behaviour_sha256` moved in the manifest (`f2551d4c…` -> `268b0d62…`);
`system_prompt_sha256`, `mock_context_sha256.*`, `action_schema_sha256`, `fixture_sha256`,
`structured_hint_sha256`, `s2_*` and `repair_texts_sha256` are unchanged (A3, byte-identical
base/new). The prompt text and decision schema are untouched. `TickReport.deterministic_digest()`
changes **only because the active set / deferred routine records change** when the cap binds; this
is disclosed as a behaviour change, not claimed digest-neutral. Existing digest tests and D56
routine replay identity stay green (full unit/e2e suites pass), and `test_d75_activation_pacing.py`
pins identical routine records and digest across two identical engine runs. Historical provider
arms and traces were not modified; the reused baseline `ab-armB-d74` is untouched.

## A9 — Tech-debt observations (not fixed in-gate)

1. **Name/semantics of `Settings.cognitive_budget`.** It now means the per-tick active-agent cap
   (default 8) rather than "max LLM calls per tick (village profile)". `.env.example` is outside
   this gate's `ImplementerWrite` scope and still shows `COGNITIVE_BUDGET=160`; a future
   docs/tooling gate should update the example value and/or rename the knob (`max_active_per_tick`)
   with a manifest migration. The worktree `.env` was not edited.
2. **Per-tick active counts are summary-only.** `ab_external` records
   `activation_scheduler.per_tick_active`/`active_histogram`, while
   `metrics.society.activation_routine` still exposes only `routine_per_tick`; centralising the
   active histogram in the shared metrics block would make the old baseline derivable without
   `20 - routine_per_tick`. Not changed here to avoid moving existing `society` golden pins.
3. **Cooldown/in-transit sub-cap ticks.** 10 post-wake ticks were below the cap (3–7 active) due
   existing cooldown/transit/asleep state; the cap only bounds the upper end. This is expected
   pacing, not a second scheduler, and was left untouched (out of scope: no weights/threshold/
   deadline changes).
4. **Cap size is a single chosen value (8).** There is no sweep over 6/7/8 in this gate; the pair
   is one seed/provider observation. The negative answerhood/closure/id-leakage shifts should be
   read against the lower turn/token budget before choosing a future default.
5. **Registry/line-ref drift.** D75 shifts line numbers in `activation.py`, `ab_external.py`,
   `settings.py` and `API.md`; the cleaner can refresh any stale `TECH_DEBT.md` refs post-merge
   (the implementer does not edit `TECH_DEBT.md`).

## Commands / artefacts index

- Provider treatment summary: `benchmarks/results/external/ab-armB-d75/summary.json`
  (`52cd68f6…028e`, `commit=7557b40`, `dirty=false`, 80/80 ticks, budget 12,000,000 / 3,925,699
  tokens, resolved `DeepSeek-V4.1-Flash`, `activation_scheduler.cognitive_budget=8`,
  `ticks_at_cap=60`, `max_active_observed=8`); reused baseline
  `benchmarks/results/external/ab-armB-d74/summary.json`.
- Manifest pair: `benchmarks/results/external/ab-d75-manifests/{base,new,eligibility}.json`
  (hashes in A3).
- Mock re-stamp: `benchmarks/results/{summary.csv,summary.json}` (30 rows) and
  `benchmarks/results/ablations/{summary.csv,summary.json}` (40 rows), all `commit=7557b40`,
  `dirty=false`.
- Suites: unit/contract/e2e `1565 passed`; integration/concurrency `199 passed`; ruff
  check/format clean; mypy strict `98 source files`; `make audit` `0 fail, 0 warn, 7 info`
  (9 info after the evidence commit, bench rows only).

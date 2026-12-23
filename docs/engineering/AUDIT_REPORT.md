# AUDIT_REPORT

Gate: D75
Commit: 42a84f0eb10ac2ceefed5be5ddcd58d2539549ea
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 140 — independent **feature audit of D75** (staggered activation: per-tick active budget,
> run-quality roadmap #5). Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D75`,
> `Worktree: .worktrees/d75-activation-pacing`, `Branch: feature/d75-activation-pacing`,
> `Lifecycle: feature`), resolved with `automation/workflow/gate-root.sh --status` →
> `Gate: D75`, `Lifecycle: feature`, `Branch: feature/d75-activation-pacing`,
> `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d75-activation-pacing`,
> `HEAD: 42a84f0`, `Contains main: yes`, `Clean: yes`. All evidence was read from the recorded
> worktree; `main`'s older `AUDIT_REPORT.md` was not audited or reused. `TASKS.md` records no
> waiver for this gate. `docs/engineering/AUDIT_ANSWERS.md` is at `Gate: D75`, `Round: D75-R1`,
> `Status: READY_FOR_AUDIT`.
>
> Audited branch HEAD `42a84f0eb10ac2ceefed5be5ddcd58d2539549ea`: implementation commit
> `7557b40556878dbd8da357dce8a1798424d943fc` (D75-T1/T2) plus evidence commit `42a84f0`
> (D75-T3/T4: recorded pair, manifest eligibility, mock re-stamp, `AUDIT_ANSWERS.md`). `main` is
> `1879c81eac0b08f76a2cac98ac323afb8b98a103` (gate-open commit; code baseline cleanup-D74
> `f09aafc`); `git merge-base main HEAD` = `1879c81` (contains `main`). Read-only audit: only this
> report was written and committed; no source, tests, benchmarks, scenarios, world, automation,
> tools, Makefile, DOCX, thesis, README, TASKS, BACKLOG, TECH_DEBT, CLEANUP_ANSWERS or
> AUDIT_ANSWERS was edited; nothing was merged or pushed.

---

## Verdict
PASS

The D75 contract A1–A9 holds on the recorded worktree. `Settings.cognitive_budget` and
`ActivationScheduler.cognitive_budget` now default to **8** (validated `>= 1`; programmatic
scheduler validation also rejects bool/non-int/`< 1`), the existing deterministic
forced-first / score-desc / agent-key order is unchanged, and over-cap eligible agents are deferred
with `budget_capped(...)` reasons while still emitting deterministic D56 `RoutineRecord`s. Signals,
threshold, need weight and anti-starvation deadlines are untouched. `ab_external.py` resolves and
passes the scheduler, exposes `--cognitive-budget`, accepts/merges `cognitive_budget` in matrix specs,
and records an additive `activation_scheduler` block (knob, per-tick active list, numeric histogram,
max, ticks at cap); `socius bench`'s activation ablation keeps `10_000`. The manifest pair moves only
`behaviour_sha256` (`pair_required`, `changed_hashes=["behaviour_sha256"]`) with prompt/mock hashes
byte-identical. The recorded 80-tick pair is real, clean and verifiable: treatment at `7557b40`
(`dirty=false`, `DeepSeek-V4.1-Flash`, 80/80 ticks, 12,000,000 budget / 3,925,699 used), baseline
reused from `ab-armB-d74` with an empty `src`/`benchmarks/harness` delta (`12e4358..main`). The cap
fired on **60 of 80 ticks** at exactly 8 active; max active is 8 and no tick had 15–20 active
(vs 40 in base); ticks 0–9 stayed routine-only (20 routine/tick, 0 commands/turns, 103–208 ms).
Negative outcomes are disclosed (fewer closures/turns, lower answerhood ratios, higher
`id_leakage`), with no threshold claimed. Unit/contract/e2e (`1565 passed`),
integration/concurrency (`199 passed`), ruff check/format, mypy strict and `make audit`
(`0 fail, 0 warn`) are green from the worktree.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d75-activation-pacing` (matches `TASKS.md`) |
| Branch | `feature/d75-activation-pacing` |
| HEAD (audited) | `42a84f0eb10ac2ceefed5be5ddcd58d2539549ea` |
| `main` | `1879c81eac0b08f76a2cac98ac323afb8b98a103` (contains main; merge-base `1879c81`) |
| Implementation commit | `7557b40556878dbd8da357dce8a1798424d943fc` |
| Worktree status | clean at audit start (`git status --porcelain=v1` empty); `gate-root.sh --status` → `Contains main: yes`, `Clean: yes` |
| Diff vs `main` | 16 files (code/tests/docs/benchmark artefacts); no out-of-scope path; `check-role-scope.sh implementer main` → OK |
| Waiver | none (`TASKS.md` has no `Waiver:` header) |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract/worktree resolution | PASS | `automation/workflow/gate-root.sh --status` → `Gate: D75`, `Lifecycle: feature`, `Branch: feature/d75-activation-pacing`, `HEAD: 42a84f0`, `Contains main: yes`, `Clean: yes`. `git rev-parse HEAD main` → `42a84f0eb10ac2ceefed5be5ddcd58d2539549ea` / `1879c81eac0b08f76a2cac98ac323afb8b98a103`; `git merge-base main HEAD` → `1879c81`. |
| Diff scope and forbidden paths | PASS | `git diff --name-status main...HEAD` → `M` `src/socius_engine/config/settings.py`, `M` `src/socius_engine/orchestrator/activation.py`, `M` `benchmarks/harness/ab_external.py`, `M` `docs/engineering/API.md`, `M` `docs/engineering/AUDIT_ANSWERS.md`, `M` `tests/unit/test_d56_routine_tick.py`, `A` `tests/unit/test_d75_activation_pacing.py`, `A` `tests/unit/test_d75_ab_pacing.py`, `M` `benchmarks/results/{summary.csv,summary.json,ablations/summary.csv,ablations/summary.json}`, `A` `benchmarks/results/external/ab-armB-d75/summary.json`, `A` `benchmarks/results/external/ab-d75-manifests/{base,new,eligibility}.json`. `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`. `git diff --name-only main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md docs/engineering/AUDIT_REPORT.md docs/engineering/TECH_DEBT.md README.md world scenarios docs/thesis .env.example .pi pyproject.toml uv.lock Makefile automation benchmarks/harness/scale.py` → no output. `git diff --check main...HEAD -- . ':(exclude)benchmarks/results/summary.csv' ':(exclude)benchmarks/results/ablations/summary.csv'` → clean (rc 0). No new dependency, no `SIGNAL_WEIGHTS`/`DEFAULT_THRESHOLD`/`NEED_WEIGHT`/deadline change, no D76+ scope. |
| A1 cap setting, validation, ordering, deferred routine | PASS | `src/socius_engine/config/settings.py:154-157` (`cognitive_budget: int = Field(8, ge=1)`); `src/socius_engine/orchestrator/activation.py:70-92` (default 8 + bool/non-int/`< 1` `ValueError`), `:138-156` (unchanged forced/score/key sort; over-cap `budget_capped(...)` at `:150-153`); `:32-43`/`:239-277` signal weights/threshold/need/deadline untouched. Tests: `tests/unit/test_d75_activation_pacing.py:48` (defaults), `:53` (Settings rejects 0/-1), `:60` (scheduler rejects `0,-3,True,False,8.0,"8",None`), `:69` (20 starving → exactly 8 active / 12 deferred, disjoint/all, reasons), `:94` (repeatable and input-order independent), `:113` (score priority), `:133` (forced-first + event priority), `:212` (`TickEngine` emits 12 sorted `RoutineRecord`s matching `routine_kind_for`, disjoint from 8 active, `deferred_turns==12`), `:238` (second engine run identical routine + `deterministic_digest`), `:252`/`:267` (entrypoint wiring source pins + ablation). Updated pin `tests/unit/test_d56_routine_tick.py:512` (`default == 8`); existing pins green in the full suite. `git grep` confirms entrypoints pass the setting: `api/engine.py:1582`, `cli/commands/run.py:188`, `cli/commands/bench.py:402`, ablation `bench.py:409-412`; `benchmarks/harness/scale.py` untouched. |
| A2 `ab_external` wiring, summary, matrix, bench ablation | PASS | `benchmarks/harness/ab_external.py:472-492` (`_resolved_cognitive_budget`, CLI > settings > default 8, negative rejected), `:2968-2975` (`--cognitive-budget`, 0 = setting, negative `parser.error` at `:3018-3020`), `:857` (`scheduler=ActivationScheduler(cognitive_budget=cognitive_budget)` inside `TickEngine(...)`), `:603-625`/`:685` (additive `activation_scheduler` block: `setting`, `cognitive_budget`, `ticks`, `per_tick_active`, numerically sorted string-key `active_histogram`, `max_active_observed`, `ticks_at_cap`), `:1010` (`_run` passes resolved knob), `:1033`/`:1166-1173`/`:1209-1222` (matrix spec validate/merge), `:1258,1308,1322` and `:1960,1975,2001` (arm records carry knob; run/assemble identical). Tests: `tests/unit/test_d75_ab_pacing.py:144` (precedence/default fallbacks), `:170` (negative rejected), `:180` (exact block + numeric key order), `:202` (sources/`ticks_at_cap`), `:231` (empty honest zeros), `:243`/`:255` (CLI help/negative reject), `:262` (`_run` source pin placing scheduler inside `TickEngine`), `:277`/`:296`/`:301`/`:306` (matrix accept/reject/merge/record, byte-identical run vs assemble). Bench ablation semantics intact (`bench.py:409-412`, behaviour test `test_d75_activation_pacing.py:267`). |
| A3 manifest visibility / `pair_required` | PASS | `benchmarks/results/external/ab-d75-manifests/base.json` (behaviour `f2551d4c…`, equals `main:benchmarks/results/external/ab-d74-manifests/new.json` byte-for-byte as JSON), `new.json` (behaviour `268b0d62…`), `eligibility.json` (`pair_required: true`, `reasons: ["manifest_hash_changed"]`, `changed_hashes: ["behaviour_sha256"]`, `changed_fields: []`, `activation_count: 60`). Base vs new diff is only `behaviour_sha256`: `system_prompt_sha256`, `s2_*`, `action_schema_sha256`, `fixture_sha256`, `structured_hint_sha256`, `repair_texts_sha256` and all six `mock_context_sha256.*` values identical. Regenerated from the worktree with `tools/prompt_manifest.py manifest --s2 --ticks 1 --context-budget 1200 --fixture world/demo_v1.json` → identical to `new.json`; eligibility recomputed with `--activation-count 60` → identical to `eligibility.json`. D72 pins green (`tests/unit/test_prompt_manifest.py:190,226,272` and full suite): the reused `cognitive_budget` knob is already a `behaviour_sha256` input (`tools/prompt_manifest.py:206-225`). |
| A4 recorded pair, pacing histogram, metrics, activation count, negatives | PASS (independently verified from tracked artefacts) | Baseline reuse valid: `git diff --name-only 12e4358 main -- src benchmarks/harness` empty; `ab-armB-d74/summary.json` untouched in diff (`commit=12e4358`, 80/80, `dirty=false`). Treatment `ab-armB-d75/summary.json`: `commit=7557b405…`, `dirty=false`, `reset_verified=true`, `scenario=scale-20-42`, `seed=42`, `agents=20`, `batch_size=16`, `pause_s=0.0`, `system2_every=5`, `model_resolved.name=DeepSeek-V4.1-Flash`, `ticks_completed=80/80`, `incomplete=false`, `budget_ok=true`, declared 12,000,000 / used 3,925,699 tokens, canonical command includes `--cognitive-budget 8`. Independently recomputed from both summaries: active histogram (derived `20 - routine_per_tick` in base; explicit `activation_scheduler.per_tick_active` in treatment, matching trace `cognitive_active` on all 80 lines and matching `20 - trace routine length`): base `{0:10, 5:4, 8:1, 9:7, 10:5, 11:6, 12:2, 13:1, 14:4, 15:6, 16:12, 17:10, 18:5, 20:7}` vs treatment `{0:10, 3:2, 4:1, 5:2, 6:2, 7:3, 8:60}`; max active 20 → 8; ticks 15–20 active 40 → 0; ticks >8 active 65 → 0; `mean_activation_ratio` 0.6138 → 0.3331; `routine_records_total` 618 → 1067; `routine_per_tick` post-wake 0–15 → 12–17 (60 at cap); `agents_silent`/`silent_agents` 0 → 0 (20 speakers both). Confirmed metrics: turns 982 → 533; degraded 61 (0.0621) → 12 (0.0225); `conflict_retry` 4 → 0; tokens 7,696,154 → 3,925,699; tick p50/mean/p95/max 18,729/19,153.2/40,625/68,734 → 9,546/11,492.1/28,619/54,833 ms; closures/claims/precision 43/55/0.7818 → 35/49/0.7143; actions `SPEAK_TO` 666→323, `MOVE_TO` 88→73, etc.; `answered_lexical@5` 132/190=0.6947 → 77/118=0.6525; `answered_any@5` 150/190=0.7895 → 84/118=0.7119; `id_leakage` 62/666=0.0931 → 48/323=0.1486; `thread_count` 202→125; `stimulus_followups` 639→245; `six_gram_reuse` 0.0322→0.0243; `distinct_opener_ratio` 0.2027→0.2663. Ticks 0–9: trace `cognitive_active=0`, 20 routine records, 0 commands/batches, 103–208 ms (routine-only maintained). **Feature firing count: 60/80 ticks at cap 8 (`activation_scheduler.ticks_at_cap=60`, trace max 8, 0 ticks >8).** Activation count recorded in eligibility `60`. Outcome table counts 11 moved / 2 held / 6 negatives; negatives (closures, claims precision, `answered_lexical@5`, `answered_any@5`, `id_leakage`, `claims_completed_tasks`) are explicitly disclosed, no thresholds claimed. Trace is gitignored and untracked (`.gitignore:43`); only `summary.json` is tracked. |
| A5 suites, lint, mypy, `make audit`, mock re-stamp | PASS | From the worktree: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `1565 passed in 6.36s`; `PYTHONPATH=/private/tmp/d70-shim NEO4J_URI=bolt://localhost:7688 NEO4J_USER=neo4j NEO4J_PASSWORD=testpass NEO4J_DATABASE=neo4j UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider` → `199 passed in 31.35s`; `.venv/bin/ruff check .` → `All checks passed!`; `.venv/bin/ruff format --check .` → `282 files already formatted`; `MYPY_CACHE_DIR=/tmp/d75-audit-mypy .venv/bin/mypy --strict src/socius_engine` → `Success: no issues found in 98 source files`; `make audit` → `audit: 0 fail, 0 warn, 9 info` (both bench rows `stamped 7557b405…; only docs/artefacts changed`). Mock re-stamp independently checked: `summary.csv` 30/30 rows and `ablations/summary.csv` 40/40 rows stamped `7557b405…` with `dirty=False`; semantic diff of both JSON summaries vs `main` ignoring `commit`/`wall_s` is equal (only stamp/wall moved; 3-agent demo below cap 8). Manifest pair/eligibility tracked under `benchmarks/results/external/ab-d75-manifests/`. |
| A6 honest reading | PASS | `AUDIT_ANSWERS.md` A6 explicitly frames the pair as single-seed/one-provider/one-run observability, states what the cap fixes (bounded post-wake active set at 8, routine-only ticks 0–9 preserved, nobody silent) and what it does not (burst traded for pacing: fewer turns/closures, lower D74 answerhood ratios, higher id leakage; no weights/threshold/deadline/clock change), reports both counts and ratios with shrinking denominators, and claims no thresholds. Consistent with the recorded summaries. |
| A7 scope boundary | PASS | `check-role-scope.sh` OK; forbidden-path diff empty; no new deps (`pyproject.toml`/`uv.lock` untouched); no D76+ code; no parked roadmap work pulled forward; historical arms including `ab-armB-d74` untouched (`git diff main...HEAD -- benchmarks/results/external/ab-armB-d74` empty). |
| A8 digest/back-compat | PASS | Manifest base/new confirms prompt/schema/mock hashes unchanged; only `behaviour_sha256` moved. Digest change is disclosed as a consequence of the changed active set/deferred routine records (not claimed digest-neutral); identical-run digest identity pinned by `test_second_identical_engine_run_produces_identical_routine_records`. Historical arms/traces untouched. |
| A9 tech-debt observations | PASS (observations only, disclosed, not in-gate) | `AUDIT_ANSWERS.md` A9 lists five honest observations: stale `.env.example` `COGNITIVE_BUDGET=160` (out of `ImplementerWrite` scope), active histogram summary-only vs shared `society.activation_routine`, sub-cap ticks due to existing cooldown/transit/asleep, single chosen cap value (8) not swept, line-ref drift for the cleaner. No source fix was smuggled in for them. |

## Non-blocking observations

- `AUDIT_ANSWERS.md` A4's `distinct_first_content_token_ratio` row quotes the
  `evaluation`/`dialogue_degeneracy` values (0.4069 → 0.4551); `metrics.degeneracy` carries a
  slightly different corpus value (0.4084 → 0.4582). Both move in the same direction and neither
  is a gate threshold; the cited numbers are present and verifiable in the summary under
  `evaluation`.
- The matrix arm record resolves `cognitive_budget` from spec/CLI/default-8 without re-reading
  runtime `Settings`; a matrix arm that relies solely on a non-default `COGNITIVE_BUDGET` env
  override could show the default in its arm record while the per-arm `summary.json` (which does
  read `Settings`) shows the env value. No gate arm relied on that path (the recorded arm passes
  `--cognitive-budget 8` explicitly), and default/CLI/spec paths are pinned by tests; worth noting
  for TD housekeeping rather than blocking D75.
- `ticks_at_cap` counts `active >= cognitive_budget`; with the tested/recorded cap it is equal to
  `active == 8` (max observed 8, 0 ticks above cap), so the recorded count 60 is unambiguous.

## Blockers

None.

## Required remediation for this gate

None. The budget setting, scheduler cap, deferred routine records, manifest visibility, harness
wiring/summary, recorded 80-tick pair with disclosed negatives, mock re-stamp and all deterministic
checks hold on the recorded worktree. The branch is ready for the architect to request merge
approval; the README milestone/status row remains architect-owned and was not edited.

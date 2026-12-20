# AUDIT_REPORT

Gate: D45
Commit: 08ff89287befdce6637d2a95e0a0a1970badf6a2
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 87 — independent feature audit of **D45** (needs drive behaviour, autonomy roadmap #2) on
> `feature/d45-needs`. Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D45`,
> `Worktree: .worktrees/d45-needs`, `Branch: feature/d45-needs`, `Lifecycle: feature`), resolved
> with `automation/workflow/gate-root.sh --status`. All evidence was read and all commands were run
> in the recorded worktree, not from `main`'s older evidence. Read-only audit: only this file was
> written and committed; no source, test, benchmark, world, automation, tooling, Makefile, DOCX,
> `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `CLEANUP_ANSWERS.md`, `AUDIT_ANSWERS.md` or `README.md`
> was edited; nothing was merged, pushed, repaired or cleaned.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d45-needs` (matches `TASKS.md`; `gate-root.sh --status` rc=0) |
| Branch | `feature/d45-needs` (matches `TASKS.md`) |
| Audited commit (branch HEAD before this report) | `08ff89287befdce6637d2a95e0a0a1970badf6a2` (`D45-R1: evidence, mock re-stamp, recorded provider pair`) |
| Implementation commit | `d9ef0c8ed78edebf1e281110b568ec34a548b886` (`D45: needs drive behaviour (social/purpose model, T14 write, AGENT render, needs activation)`) |
| Contract/base (`main`) | `982708bc247efc7fd1fb39a59360e2acc0f70805`; branch base `9231a06`; `git merge-base --is-ancestor main HEAD` rc=0 |
| Worktree state | clean (`git status --porcelain` empty) before and after all audit commands |
| Contract header | `Gate: D45`, `Lifecycle: feature` |
| Waiver | none recorded in `TASKS.md` for D45 |
| Benchmark | mock re-stamp at `d9ef0c8`; recorded provider pair `ab-armB-d45-base` (`9231a06`) / `ab-armB-d45` (`d9ef0c8`) |

```text
$ automation/workflow/gate-root.sh --status
Gate: D45
Lifecycle: feature
Branch: feature/d45-needs
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d45-needs
HEAD: 08ff892
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d45-needs (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)
```

`git diff --name-status main...HEAD` (24 paths; implementation commit `d9ef0c8` changed 17 paths,
evidence commit `08ff892` changed the remaining 7):

```text
M	benchmarks/results/ablations/summary.csv
M	benchmarks/results/ablations/summary.json
A	benchmarks/results/external/ab-armB-d45-base/summary.json
A	benchmarks/results/external/ab-armB-d45/summary.json
M	benchmarks/results/summary.csv
M	benchmarks/results/summary.json
M	docs/engineering/AUDIT_ANSWERS.md
M	src/socius_engine/domain/character.py
M	src/socius_engine/graph/cypher/read/activation_signals.cypher
M	src/socius_engine/graph/cypher/write/T14_character_tick.cypher
M	src/socius_engine/graph/writer.py
M	src/socius_engine/orchestrator/activation.py
M	src/socius_engine/orchestrator/context_builder.py
M	src/socius_engine/orchestrator/tick_engine.py
M	tests/integration/test_d39_character.py
A	tests/integration/test_d45_needs_graph.py
A	tests/integration/test_d45_needs_tick.py
M	tests/unit/test_activation_signals.py
M	tests/unit/test_context_builder.py
M	tests/unit/test_d39_storage.py
M	tests/unit/test_d39_tick.py
A	tests/unit/test_d45_character.py
A	tests/unit/test_d45_storage.py
A	tests/unit/test_d45_tick.py
```

`git diff main...HEAD --name-only -- automation world benchmarks/harness migrations
docs/engineering/TASKS.md docs/engineering/BACKLOG.md docs/engineering/TECH_DEBT.md
docs/engineering/CLEANUP_ANSWERS.md README.md docs/thesis Makefile pyproject.toml uv.lock .github`
is empty. `git -c core.whitespace=cr-at-eol diff --check main...HEAD` rc=0.

---

## 2. Independent verification of D45 tasks (A1–A9)

| Task | Verdict | Evidence |
|---|---|---|
| **D45-T1 / A1** pure needs model | PASS | `domain/character.py:22-28` defines `_NEED_MIN/MAX`, `_SOCIAL_DECAY=0.03`, `_SOCIAL_SPEAK_BONUS=0.20`, `_PURPOSE_DECAY=0.02`, `_PURPOSE_COMPLETE_BONUS=0.30`, `_PURPOSE_BEGIN_BONUS=0.15`; `:71-118` adds `character_needs_tick` beside the untouched `character_tick`, delegates mood/energy/`mood_delta` to D39 (`:93-100`), applies the exact social/purpose formulas, clamps `[0,1]` (`:109-110`), and rounds both needs to 4 dp with `_round4` (`:116-117`). `spoke_involved` is a single boolean, so speaker+target/self-speech adds `+0.20` once. Tests `tests/unit/test_d45_character.py:37,45,62,70,76,82,88,102,110,119,125,174,188` (decay, one-shot bonus, begin/complete combination, clamps, 4 dp, `-0.0`, D39 parity, determinism, keyword-only flags). |
| **D45-T2 / A2** storage through `T14` + typed validation | PASS | `graph/cypher/write/T14_character_tick.cypher:4-10` keeps `Entity:Agent`, the optimistic version guard, and writes `a.social = coalesce($social, 0.5)`, `a.purpose = coalesce($purpose, 0.5)` alongside mood/energy/`mood_delta`/`updated_tick`; no Event/Fact/traits write. `graph/writer.py:275-299` validates both as finite numbers in `[0,1]` before touching the transaction: missing/None → `E_SCHEMA_MISSING_FIELD`, bool/non-number/non-finite/out-of-range → `E_SCHEMA_TYPE` (typed `TurnRejected`), hooked at `:432-436`. `TEMPLATE_BY_KIND`/guard route unchanged (`tests/unit/test_d45_storage.py:95`). Unit tests `test_d45_storage.py:71,87,95,107,133,142,163,173,181,191,201`. Real Neo4j 5.26 integration `tests/integration/test_d45_needs_graph.py:43` (write, version bump, no Event/Fact, stale version `E_STALE_SNAPSHOT`, missing/bad/out-of-range refusals write nothing) and `tests/integration/test_d45_needs_tick.py:124,230` (absent props default to 0.5 before decay; one character turn per agent; replay writes nothing). |
| **D45-T3 / A3** AGENT-line rendering | PASS | `orchestrator/context_builder.py:355-373` appends `social=<v>` then `purpose=<v>` with `:.2f` after mood/energy/gold/traits, each only when its prop is not `None`; absent props produce the exact pre-D45 line. Tests `tests/unit/test_context_builder.py:72,91,108,121,146,169` (S1 budget stays ≤1200 with core line intact and non-core `f_079` truncated; deterministic re-render; absent-needs line byte-identical with and without traits; fixed order/2 dp/zero rendering). Real graph prompt assertion in `tests/integration/test_d45_needs_tick.py:124` (`agent_line.endswith("|social=0.47|purpose=0.48")`). |
| **D45-T4 / A4** needs drive activation | PASS | `graph/cypher/read/activation_signals.cypher:14-15` returns `coalesce(a.social, 0.5) AS social, coalesce(a.purpose, 0.5) AS purpose`; `orchestrator/activation.py:50-51` adds `AgentSignals.social`/`purpose` defaulting to `0.5`; `orchestrator/tick_engine.py:678-692` maps them preserving real zeros and defaulting missing/None to 0.5. `activation.py:37,229-242` implements `need_pressure = clamp01(max((0.3−social)/0.3, (0.3−purpose)/0.3, 0))`, `NEED_WEIGHT=1.0`, and reason `"needs"` at contribution ≥ 0.1 (6-dp score rounding makes the exact 0.27→0.1 boundary stable). `DEFAULT_THRESHOLD=1.0` and all five existing `SIGNAL_WEIGHTS` unchanged (`:26-34`). Tick facts come only from committed `commands` (`tick_engine.py:396-413,434-451`): speaker ∪ stripped named target once, BEGIN/COMPLETE per committing agent. Tests `test_activation_signals.py:165,177,192,209,222,258` (weights/threshold unchanged, satisfied needs zero/no reason, fully deprived need wakes alone, boundary/reason, partial+recency combine); `test_d45_tick.py:226,317,349,392,427,467,498` (speech/self-speech, purpose, missing default, zero preserved, signals mapping); real graph read `test_d45_needs_graph.py:168` and engine ticks `test_d45_needs_tick.py:158,194`. |
| **A5** N7 parked / no new template or kind | PASS | No `FEELS_ABOUT`, `OWNS`, `WITNESSED`, or `AT_LOCATION` implementation change (`git diff main...HEAD` contains only the evidence prose mention); `character_tick` remains the sole kind routed to `T14_character_tick` (`test_d45_storage.py:95`); no new action kind/template/migration; D44 day-clock/planner files untouched. |
| **A6** mock re-stamp + recorded provider pair | PASS | See §3 below. |
| **A7** no regression | PASS | See §4: ruff check/format clean, strict mypy clean, `876 passed` unit/contract/e2e, `127 passed` integration/concurrency against real Neo4j 5.26, `make audit` 0 fail (single documented DOCX mtime WARN, confirmed absent on `main`). |
| **A8** scope boundary | PASS | Changed paths exactly match the A8 allowed set (see §1): the seven allowed `src` files, `tests/**`, the four mock summary artefacts, the two `benchmarks/results/external/ab-armB-d45*/summary.json` files, and `docs/engineering/AUDIT_ANSWERS.md`. No `automation/**`, `world/**`, `benchmarks/harness/**`, `migrations/**`, `TASKS.md`, `BACKLOG.md`, `README.md`, `TECH_DEBT.md`, `CLEANUP_ANSWERS.md`, thesis/DOCX, dependency or CI edit. No parked D46–D50 work implemented early. |
| **A9** determinism | PASS | No RNG/wall clock added; pure function tests `test_d45_character.py:174`; repeated context build `test_context_builder.py:91`; `tests/e2e/test_determinism.py:30,34,38` green; repo-backed `tests/integration/test_d39_character.py:456` seeds a below-gate need (`social=0.2`), asserts identical `reasons` across reseeded runs including a `"needs"` reason, compares `social`/`purpose` plus mood/energy/version/updated_tick, and compares two-run `deterministic_digest()` values. `domain/decision.py` digest implementation unchanged. |

### Specific independent checks beyond the test suite

- Independently replayed the committed treatment-arm trace commands through the N1 needs rules:
  final needs exactly `kael social=0.70 purpose=0.00`, `barris social=0.70 purpose=0.00`,
  `marta social=0.00 purpose=0.00`; needs contribution ≥ 0.1 on **28/28 active turns** and
  **214/240** tick-agent evaluations — matching A6.
- Audited `turn.py` command semantics: a replayed turn returns `command=None`
  (`src/socius_engine/orchestrator/turn.py:1139-1143`), and degraded turns return no command, so
  needs/mood bonuses are driven only by committed commands as required.
- Existing `run_tick` tests and D39/D44 fixtures stay green with the added required params; the
  `T14` write remains a single action per agent (`test_d45_tick.py:392`, integration `:230`).

---

## 3. A6 benchmark / provider evidence verification

### Mock summaries re-stamped at implementation commit `d9ef0c8`

Independently parsed both CSV sets and compared row-for-row against `main`:

- `benchmarks/results/summary.csv`: 30 rows, every `commit=d9ef0c8ed78edebf1e281110b568ec34a548b886`,
  every `dirty=False`; `ablations/summary.csv`: 40 rows, same commit/dirty.
- Changed columns across both matrices are only `commit`, `wall_s` (timing), `active_turns`,
  `activation_ratio`, `calls_per_tick` (18 rows each), `context_tokens_mean`, `context_tokens_max`
  — all 30/30 and 40/40 rows changed context tokens, consistent with the AGENT line growth and
  needs-driven activation; no other deterministic column changed.
- `make audit` reports `stamped d9ef0c8ed78edebf1e281110b568ec34a548b886; only docs/artefacts
  changed since` for both bench rows.

### Recorded provider pair (verified from the two committed `summary.json` files)

| Field / metric | Base `ab-armB-d45-base` | Treatment `ab-armB-d45` | Reference `B_d44` |
|---|---|---|---|
| Commit | `9231a06` (branch base) | `d9ef0c8` (implementation) | `0b6ac81` |
| `dirty` / `reset_verified` | `false` / `true` | `false` / `true` | `false` / `true` |
| Provider / model alias / resolved | `deepseek` / `deepseek-flash` / `DeepSeek-V4.1-Flash` | same | same |
| Endpoint / seed / ticks / capture-rejections | `https://api.deepseek.com` / `42` / `80` / `true` | same | same |
| turns | 26 | 28 | 32 |
| actions (`WAIT`) / non-`WAIT` turns | 5 / 21 | 7 / 21 | 7 / 25 |
| degraded | 1 (`E_CYPHER_LEAK`) | 0 | 1 |
| attempts / multi-attempt turns | 30 / 4 (0.1538) | 32 / 4 (0.1429) | 43 / 10 (0.3125) |
| actions | BEGIN 6, COMPLETE 3, INTERACT 1, SPEAK 11, WAIT 5 | BEGIN 5, COMPLETE 2, INTERACT 1, SPEAK 13, WAIT 7 | BEGIN 9, COMPLETE 4, INTERACT 1, SPEAK 11, WAIT 7 |
| completions / verified closures / effect changes | 3 / 0-of-3 / 1-of-5 | 2 / 1-of-3 / 3-of-5 | 4 / 1-of-3 / 3-of-5 |
| `needs` reason coverage | n/a (pre-D45) | 28/28 active turns (214/240 evals) | n/a |

Both arms were run with `--capture-rejections`, `dirty=false`, and traces remain gitignored; only
the two `summary.json` files are committed. Caveats recorded by the implementer are accurate:
single seed (`42`), single provider/model alias (provider-side alias behaviour can change), and the
base/treatment report `capabilities.json_schema=false` versus the historical `B_d44` reference
`true`; this is not a distribution claim, and the mechanism is independently established by the
deterministic unit and real-Neo4j integration tests above.

---

## 4. Commands run in the audited worktree

```text
$ make lint
All checks passed!
206 files already formatted                                          (rc=0)
$ make typecheck
Success: no issues found in 50 source files                          (rc=0)
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
876 passed in 3.27s                                                  (rc=0)
$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 \
    .venv/bin/python -m pytest tests/integration tests/concurrency \
    -o addopts="" -q -p no:cacheprovider
127 passed in 14.32s                                                 (rc=0)
$ make audit    # in .worktrees/d45-needs
audit: 0 fail, 1 warn, 8 info                                        (rc=0)
WARN thesis  DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO bench   stamped d9ef0c8ed78edebf1e281110b568ec34a548b886; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench   stamped d9ef0c8ed78edebf1e281110b568ec34a548b886; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
$ .venv/bin/python tools/audit_repo.py   # from main root, for DOCX WARN comparison
audit: 0 fail, 0 warn, 8 info                                        (rc=0)
```

The single worktree `WARN` is the documented fresh-checkout DOCX mtime artefact (TD-010); the same
auditor on `main` reports `0 fail, 0 warn, 8 info`, confirming it is not a D45 finding. Integration
and concurrency ran against the existing real `neo4j:5.26-community` test container on loopback
`7688`; all 127 tests passed.

---

## 5. Scope / parked ideas

- Only the D45 allowed files changed (see §1); no D46 stimulus loop, D47 planner, D48 effects,
  D49 movement, D50 evaluation, or D35-a edge work was implemented early.
- No source/test/benchmark/harness/world/automation/tooling/Makefile/DOCX/contract/README edit
  outside the allowed D45 scope.
- No waiver is recorded or required.

---

## Verdict

PASS

All A1–A9 claims are independently verified with source `file:line`, tests that cover the
behaviour, real-Neo4j integration/concurrency, lint/typecheck, `make audit` 0 fail, re-stamped mock
summaries and the recorded clean provider pair. Scope stayed within D45.

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| D45-T1 / A1 | PASS | `domain/character.py:22-28,71-118`; `test_d45_character.py:37-188` |
| D45-T2 / A2 | PASS | `T14_character_tick.cypher:4-10`; `writer.py:275-299,432-436`; `test_d45_storage.py:71-201`; integration `test_d45_needs_graph.py:43`, `test_d45_needs_tick.py:124,230` |
| D45-T3 / A3 | PASS | `context_builder.py:355-373`; `test_context_builder.py:72,91,108,121,146,169`; integration `test_d45_needs_tick.py:124` |
| D45-T4 / A4 | PASS | `activation_signals.cypher:14-15`; `activation.py:26-51,229-242`; `tick_engine.py:396-413,434-451,678-692`; `test_activation_signals.py:165-258`; `test_d45_tick.py:226-498`; integration `test_d45_needs_graph.py:168`, `test_d45_needs_tick.py:158,194` |
| D45-T5 / A5 | PASS | Diff contains no D35-a edge work and no new template/kind; `test_d45_storage.py:95` |
| D45-T5 / A6 | PASS | Re-stamp `d9ef0c8` dirty=False on 30+40 rows; provider pair verified from committed `summary.json`, `needs` 28/28 active turns |
| D45-T5 / A7 | PASS | lint/typecheck clean; 876 unit/contract/e2e; 127 integration/concurrency; `make audit` 0 fail |
| A8 | PASS | 24 changed paths all inside the allowed A8 set; forbidden-path diff empty |
| A9 | PASS | `tests/e2e/test_determinism.py`; `test_d39_character.py:456`; `test_d45_character.py:174`; `test_context_builder.py:91` |

## Blockers

None.

## Required remediation for this gate

None. The branch is ready for the architect to request human merge approval.

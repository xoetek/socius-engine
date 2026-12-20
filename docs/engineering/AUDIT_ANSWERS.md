Gate: D45
Round: D45-R1
Status: READY_FOR_AUDIT

# D45-R1 — needs drive behaviour (`social`/`purpose` model, `T14` write, AGENT render, needs activation)

Implementer handoff for D45 (`docs/engineering/TASKS.md`, contract `main` @ `982708b`, branch base
`9231a06`; worktree `.worktrees/d45-needs`, branch `feature/d45-needs`).

Subagents used (with `agentScope="both"`, `confirmProjectAgents=false`, read-only verification; no
edits):
- **impl-graph** — reviewed `domain/character.py`, `graph/cypher/{write/T14_character_tick,read/activation_signals}.cypher`,
  `graph/writer.py` and the related tests against N1/N2/N7; reported **no defect**.
- **impl-orchestrator** — reviewed `orchestrator/{context_builder,activation,tick_engine}.py` and the
  related tests against N3/N4/N5 and the committed-command derivation; reported **no defect**.
- Lead implementer: reviewed the implementation diff against A1–A9, re-ran the provider treatment arm
  and verified the trace/graph needs projection, ran unit/contract/e2e, integration/concurrency
  against real Neo4j 5.26, lint/mypy/audit, merged `main`, and wrote this evidence.

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d45-needs` (matches `TASKS.md`) |
| Branch | `feature/d45-needs` |
| Contract / base (`main`) | `982708bc247efc7fd1fb39a59360e2acc0f70805` (gate-opening commit; branch base `9231a06`); `git merge --no-edit main` → `Already up to date`; `git merge-base --is-ancestor main HEAD` rc=0 |
| Implementation commit | `d9ef0c8ed78edebf1e281110b568ec34a548b886` (`D45: needs drive behaviour (social/purpose model, T14 write, AGENT render, needs activation)`) |
| Evidence commit | this D45-R1 commit (`AUDIT_ANSWERS.md` + 2 external `summary.json` + 4 re-stamped mock summaries) |
| Provider base arm | `benchmarks/results/external/ab-armB-d45-base/summary.json` — commit `9231a06`, `dirty=false`, `ticks_completed=80`, `reset_verified=true` |
| Provider treatment arm | `benchmarks/results/external/ab-armB-d45/summary.json` — commit `d9ef0c8`, `dirty=false`, `ticks_completed=80`, `reset_verified=true` |
| Mock re-stamp | `benchmarks/results/{summary,ablations/summary}.{csv,json}` — stamped `d9ef0c8`, `dirty=false` |

---

## A1 — T1 pure needs model, clamps, rounding, D39 mood/energy unchanged — PASS

- **Choice made:** `character_tick` (D39) is left byte-identical and a new
  `character_needs_tick(...) -> (mood', energy', mood_delta, social', purpose')` is added beside it
  (`src/socius_engine/domain/character.py:71-118`); the D45 need terms are keyword-only flags.
- **Claim:** constants are `social` decay `0.03`, `SPEAK_TO` participation `+0.20`, `purpose` decay
  `0.02`, `COMPLETE_TASK` `+0.30`, `BEGIN_TASK` `+0.15`, needs clamped to `[0.0, 1.0]`, all returns
  rounded to 4 dp with `-0.0` normalised (`domain/character.py:22-35, 102-118`). `spoke_involved` is a
  single boolean so speaker+target (or self-speech) adds `+0.20` once per tick. `mood`/`energy`/
  `mood_delta` delegate to the unchanged D39 `character_tick` (`domain/character.py:94-100`).
- **Tests:** `tests/unit/test_d45_character.py:37` `test_social_decays_by_003_per_tick`, `:45`
  `test_social_speak_involvement_adds_020_once_per_tick`, `:62` `test_purpose_decays_by_002_per_tick`,
  `:70` `test_purpose_complete_task_adds_030`, `:76` `test_purpose_begin_task_adds_015`, `:82`
  `test_purpose_begin_and_complete_combine_to_045`, `:88` `test_needs_clamp_at_zero`, `:102`
  `test_needs_clamp_at_one`, `:110` `test_needs_are_rounded_to_four_decimals`, `:119`
  `test_negative_zero_is_normalised_to_zero`, `:125` `test_mood_and_energy_match_d39_character_tick`,
  `:174` `test_character_needs_tick_is_deterministic`, `:188` `test_flags_are_keyword_only`.
- **Command/output (targeted):**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d45_character.py tests/unit/test_d45_storage.py tests/unit/test_d45_tick.py \
    tests/unit/test_d39_character.py tests/unit/test_d39_storage.py tests/unit/test_d39_tick.py \
    tests/unit/test_activation_signals.py tests/unit/test_context_builder.py \
    tests/e2e/test_determinism.py -o addopts="" -q -p no:cacheprovider
158 passed in 0.13s
```

## A2 — T2 storage through `T14` + typed `_params` validation + integration write — PASS

- **Claim:** `T14_character_tick.cypher:4-10` keeps the `Entity:Agent` match and optimistic version
  guard (`SET a.version = a.version + 1 ... WHERE a.version = $expected_version + 1`) and writes
  `a.social = coalesce($social, 0.5), a.purpose = coalesce($purpose, 0.5)` alongside mood/energy/
  mood_delta/updated_tick; it creates no Event/Fact and does not touch traits. `Writer._params`
  validates `social` and `purpose` as finite numbers in `[0, 1]` before touching the transaction:
  missing/`None` → `E_SCHEMA_MISSING_FIELD`; bool/non-number/non-finite/out-of-range →
  `E_SCHEMA_TYPE` (`graph/writer.py:275-299, 432-435`). `TEMPLATE_BY_KIND` still maps only
  `character_tick → T14_character_tick` (no new template/action kind); the tick engine commits exactly
  one character action per agent per tick (`orchestrator/tick_engine.py:418-494`).
- **Tests:**
  - Unit: `tests/unit/test_d45_storage.py:71` `test_t14_template_writes_social_and_purpose_with_coalesce_default`,
    `:87` `test_t14_template_writes_no_event_fact_or_traits`, `:95`
    `test_t14_stays_the_only_character_template_and_guard_route`, `:107`
    `test_valid_params_are_normalised_and_version_wired`, `:133`
    `test_missing_need_param_raises_typed_missing_field`, `:142`
    `test_none_need_param_raises_typed_missing_field`, `:163`
    `test_invalid_need_param_raises_typed_schema_type`, `:173`
    `test_out_of_range_need_param_raises_typed_schema_type`, `:181`
    `test_apply_rejects_missing_need_before_touching_transaction`, `:191`
    `test_apply_rejects_bad_need_before_touching_transaction`, `:201`
    `test_apply_rejects_out_of_range_need_before_touching_transaction`.
  - Real Neo4j 5.26: `tests/integration/test_d45_needs_graph.py:43`
    `test_t14_writes_needs_bumps_version_and_creates_no_event_or_fact` (writes `0.67/0.93`, bumps
    `version`, no Event/Fact, stale `expected_version` → `E_STALE_SNAPSHOT`, missing → missing-field,
    NaN/range → schema-type; nothing written on refusal);
    `tests/integration/test_d45_needs_tick.py:124` `test_first_tick_defaults_missing_needs_to_050`
    (absent props default 0.5 then decay to `0.47/0.48`); `:230`
    `test_one_character_turn_per_agent_and_replay_writes_nothing` (one character turn per agent;
    replay adds no graph version, audit key, Event, or prop change).
- **Command/output:**

```text
$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest \
    tests/integration/test_d45_needs_graph.py tests/integration/test_d45_needs_tick.py \
    tests/integration/test_d39_character.py -o addopts="" -q -p no:cacheprovider
13 passed in 1.75s
```

## A3 — T3 needs rendered in the AGENT line — PASS

- **Claim:** `ContextBuilder._agent_line` appends `social=<v>` then `purpose=<v>`, `:.2f`, after
  `mood/energy/gold/traits`, only when the corresponding prop is not `None`
  (`orchestrator/context_builder.py:355-373`). An agent slice without the props renders the exact
  pre-D45 line (including a traits-only line). The S1 budget test was re-checked with the larger core
  line (needs remain mandatory, only non-core facts truncate).
- **Tests:** `tests/unit/test_context_builder.py:146`
  `test_absent_needs_render_byte_identical_to_pre_d45_line_with_traits`, `:169`
  `test_needs_render_in_fixed_order_with_two_decimals`, `:108`
  `test_traits_render_after_gold_in_seed_order` (updated full line ending
  `|social=0.50|purpose=0.50`), `:72` `test_s1_budget_enforced` (core AGENT line keeps
  `|social=0.50|purpose=0.50`, `f_079` still truncated), `:91` `test_render_is_deterministic`; real
  graph render assertion in `tests/integration/test_d45_needs_tick.py:124`
  (`agent_line.endswith("|social=0.47|purpose=0.48")`).
- **Command/output:** targeted unit run above (`158 passed in 0.13s`); integration run above
  (`13 passed in 1.75s`).

## A4 — T4 activation signal + `need_pressure` scoring + `"needs"` reason + weights unchanged — PASS

- **Claim:** `activation_signals.cypher:14-15` returns `coalesce(a.social, 0.5) AS social` and
  `coalesce(a.purpose, 0.5) AS purpose`; `AgentSignals` gains `social`/`purpose` defaults `0.5`
  (`orchestrator/activation.py:44-51`); `_signals` maps the rows, preserving real zeros and defaulting
  `None` to `0.5` (`orchestrator/tick_engine.py:678-692`). `_score` adds
  `need_pressure = clamp01(max((0.3 − social)/0.3, (0.3 − purpose)/0.3, 0))`,
  `need_contribution = round(NEED_WEIGHT * need_pressure, 6)` with `NEED_WEIGHT = 1.0`, appends
  `"needs"` when contribution ≥ `0.1` (`orchestrator/activation.py:37, 229-242`; the 6-dp round is the
  same precision `_Scored` already uses and stabilises the exact `social=0.27` 0.1 boundary).
  `DEFAULT_THRESHOLD = 1.0` and all `SIGNAL_WEIGHTS` values are unchanged. Tick facts come only from
  committed commands: `spoke_involved` is the speaker ∪ named-target set per tick (self-speech once),
  `BEGIN_TASK`/`COMPLETE_TASK` per committing agent (`orchestrator/tick_engine.py:396-413, 440-451`).
- **Tests:** `tests/unit/test_activation_signals.py:165`
  `test_existing_signal_weights_and_threshold_unchanged`, `:177`
  `test_satisfied_needs_contribute_zero_and_no_needs_reason`, `:192`
  `test_fully_deprived_social_wakes_agent_alone_with_needs_reason`, `:209`
  `test_fully_deprived_purpose_wakes_agent_alone_with_needs_reason`, `:222`
  `test_partial_deficit_boundaries_and_needs_reason` (0.1 boundary at `social=0.27`), `:258`
  `test_partial_need_combines_with_recency_to_cross_threshold`; tick wiring in
  `tests/unit/test_d45_tick.py:226` `test_speak_to_updates_social_once_and_keeps_d39_mood_flags`, `:317`
  `test_self_speak_grants_social_bonus_only_once`, `:349`
  `test_begin_and_complete_tasks_update_purpose`, `:392`
  `test_begin_and_complete_same_tick_combine_to_045_purpose`, `:427`
  `test_missing_needs_default_to_050_and_are_written`, `:467`
  `test_zero_needs_are_preserved_not_defaulted`, `:498`
  `test_signals_map_needs_default_and_preserve_zero`; graph read in
  `tests/integration/test_d45_needs_graph.py:168`
  `test_activation_signals_returns_real_needs_and_coalesce_default`; engine updates in
  `tests/integration/test_d45_needs_tick.py:158` and `:194`.
- **Command/output:** targeted unit run above (`158 passed in 0.13s`); integration run above
  (`13 passed in 1.75s`).

## A5 — N7 (`D35-a` untouched) and no new template/kind — PASS

- **Claim:** the implementation diff (`main..d9ef0c8`) contains no `FEELS_ABOUT`, `OWNS`, `WITNESSED`,
  or `AT_LOCATION` work; no new character action kind or template is registered; `character_tick`
  remains the only kind routed to `T14_character_tick` (`graph/writer.py` `TEMPLATE_BY_KIND` /
  `_GUARD_BY_KIND`, asserted by `tests/unit/test_d45_storage.py:95`
  `test_t14_stays_the_only_character_template_and_guard_route`). D44 day-clock/planner code is
  untouched.
- **Command/output:**

```text
$ git diff main..HEAD | grep -E "FEELS_ABOUT|OWNS|WITNESSED|AT_LOCATION"
(no output; rc=1)
$ git diff --name-only main..HEAD
src/socius_engine/domain/character.py
src/socius_engine/graph/cypher/read/activation_signals.cypher
src/socius_engine/graph/cypher/write/T14_character_tick.cypher
src/socius_engine/graph/writer.py
src/socius_engine/orchestrator/activation.py
src/socius_engine/orchestrator/context_builder.py
src/socius_engine/orchestrator/tick_engine.py
tests/integration/test_d39_character.py
tests/integration/test_d45_needs_graph.py
tests/integration/test_d45_needs_tick.py
tests/unit/test_activation_signals.py
tests/unit/test_context_builder.py
tests/unit/test_d39_storage.py
tests/unit/test_d39_tick.py
tests/unit/test_d45_character.py
tests/unit/test_d45_storage.py
tests/unit/test_d45_tick.py
```

## A6 — mock re-stamp and recorded provider pair — PASS

### Mock summaries re-stamped at implementation commit `d9ef0c8` (`dirty=false`)

- All 30 `benchmarks/results/summary.csv` rows and all 40
  `benchmarks/results/ablations/summary.csv` rows carry
  `commit=d9ef0c8ed78edebf1e281110b568ec34a548b886`, `dirty=False`.
- `git diff --stat` for the re-stamp:

```text
 benchmarks/results/ablations/summary.csv  |  80 +++---
 benchmarks/results/ablations/summary.json | 428 +++++++++++---------------
 benchmarks/results/summary.csv            |  60 ++---
 benchmarks/results/summary.json           | 348 ++++++++++------------
 4 files changed, 458 insertions(+), 458 deletions(-)
```

- Diff summary (old `0b6ac81` → new `d9ef0c8`, intended AGENT-line/needs effects): all 30 matrix rows
  and all 40 ablation rows changed `context_tokens_mean`/`context_tokens_max`; 18 matrix rows changed
  `active_turns`/`activation_ratio`/`calls_per_tick` (needs drive activation); no other deterministic
  column changed.
  - Sample `summary.csv` row (`graphrag`, demo, seed 1, 50 ticks):
    `-0b6ac81…,False,graphrag,-,demo,1,50,…,923.9,1238,…,57,150,0.38,…`
    → `+d9ef0c8…,False,graphrag,-,demo,1,50,…,930.8,1245,…,57,150,0.38,…`.
  - Sample activation change (`graphrag`, demo, seed 3, 50 ticks): `active_turns 56→57`,
    `activation_ratio 0.3733→0.38`.

### Fresh recorded provider pair (80 ticks, seed 42, `deepseek-flash`, `--capture-rejections`, clean)

Both arms report `provider=deepseek`, `endpoint=https://api.deepseek.com`, `model=deepseek-flash`,
resolved `DeepSeek-V4.1-Flash`, `ticks_completed=80`, `seed=42`, `capture_rejections=true`,
`dirty=false`, `reset_verified=true`; base
`benchmarks/results/external/ab-armB-d45-base/summary.json` at `9231a06` (branch base), treatment
`benchmarks/results/external/ab-armB-d45/summary.json` at `d9ef0c8` (implementation commit). The
treatment arm was run with `NEO4J_DATABASE=neo4j` explicitly exported (the live container only has the
default database; the harness resets it before the run), command:
`NEO4J_DATABASE=neo4j .venv/bin/python benchmarks/harness/ab_external.py --arm B_d45 --ticks 80 --seed 42 --capture-rejections --out benchmarks/results/external/ab-armB-d45`.
Traces stay gitignored; only the two `summary.json` files are committed. The reference column is the
D44 recorded arm (`benchmarks/results/external/ab-armB-d44/summary.json`, commit `0b6ac81`).

| Metric | Base `9231a06` | Treatment `d9ef0c8` | Reference `B_d44` `0b6ac81` |
|---|---:|---:|---:|
| turns | 26 | 28 | 32 |
| non-`WAIT` turns (`turns - actions.WAIT`) | 21 | 21 | 25 |
| degraded | 1 (`E_CYPHER_LEAK`) | 0 | 1 |
| attempts | 30 | 32 | 43 |
| multi-attempt turns | 4 (0.1538) | 4 (0.1429) | 10 (0.3125) |
| actions | `BEGIN_TASK 6, COMPLETE_TASK 3, INTERACT_WITH 1, SPEAK_TO 11, WAIT 5` | `BEGIN_TASK 5, COMPLETE_TASK 2, INTERACT_WITH 1, SPEAK_TO 13, WAIT 7` | `BEGIN_TASK 9, COMPLETE_TASK 4, INTERACT_WITH 1, SPEAK_TO 11, WAIT 7` |
| completions (`completed_tasks` / `claims_completed_tasks`) | 3 / 3 | 2 / 2 | 4 / 4 |
| verified task closures / effect changes | 0/3 / 1/5 | 1/3 / 3/5 | 1/3 / 3/5 |
| `needs` activation reason (active turns) | n/a (no needs model) | 28/28 | n/a |

- **`needs` reasons:** the trace schema records committed commands but not `ActivationPlan.reasons`.
  Replaying the treatment trace's committed commands through `character_needs_tick` gives the exact
  final persisted needs (`kael social=0.70 purpose=0.00`, `barris social=0.70 purpose=0.00`,
  `marta social=0.00 purpose=0.00`; live Neo4j query after the run matched all six values, minimum
  social `0.0`, minimum purpose `0.0`). The `needs` contribution (`NEED_WEIGHT * need_pressure`) is
  ≥ 0.1 on **28/28 active turns** and on **214/240** tick-agent evaluations overall, so every active
  turn's reason string contained `"needs"` (the live-plan reason assertion is separately covered by
  `tests/integration/test_d39_character.py:456`
  `test_repo_backed_two_runs_have_identical_character_state_and_digest`, which asserts
  `any("needs" in reason ...)`).
- **Caveats:** single seed (`42`), single provider/model alias (`deepseek-flash` /
  `DeepSeek-V4.1-Flash`; provider-side alias behaviour can change; base/treatment report
  `capabilities.json_schema=false` while the historical `B_d44` reference reports `true`). This is
  **not** a distribution claim; the mechanism is established by the deterministic unit and real-Neo4j
  integration tests above.

## A7 — T5 no regression — PASS

- **Commands/output (worktree; `git merge main` → `Already up to date`, `main` @ `982708b`):**

```text
$ make lint
All checks passed!
206 files already formatted

$ make typecheck
Success: no issues found in 50 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
876 passed in 3.43s

$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest \
    tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider
127 passed in 14.58s

$ make audit    # worktree, before evidence commit
audit: 0 fail, 1 warn, 6 info
WARN thesis DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx

$ make audit    # main root, for comparison
audit: 0 fail, 0 warn, 8 info

$ make audit    # worktree, at this evidence commit
audit: 0 fail, 1 warn, 8 info
WARN thesis DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO bench stamped d9ef0c8ed78edebf1e281110b568ec34a548b886; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench stamped d9ef0c8ed78edebf1e281110b568ec34a548b886; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
```

- Integration/concurrency ran against real `neo4j:5.26-community` using the existing sandbox test
  container at `bolt://127.0.0.1:7688` via the out-of-repo testcontainers shim `/tmp/d41-shim` (same
  approach as D44; loopback-port sandbox constraint), after clearing leftover planner rows from the
  shared test container. The single worktree `WARN` is the documented checkout DOCX mtime artefact
  (TD-010); `main` reports `0 fail, 0 warn`. Count note: unit/contract/e2e is `876 passed` (was `815`
  after D44: +61 D45 tests/params); integration/concurrency is `127 passed` (was `121`: +6 D45
  integration tests).

## A8 — Scope boundary — PASS

- **Implementation commit `d9ef0c8` changed exactly:**
  - `src/socius_engine/domain/character.py`
  - `src/socius_engine/graph/cypher/read/activation_signals.cypher`
  - `src/socius_engine/graph/cypher/write/T14_character_tick.cypher`
  - `src/socius_engine/graph/writer.py`
  - `src/socius_engine/orchestrator/activation.py`
  - `src/socius_engine/orchestrator/context_builder.py`
  - `src/socius_engine/orchestrator/tick_engine.py`
  - `tests/integration/test_d39_character.py`, `tests/integration/test_d45_needs_graph.py` (new),
    `tests/integration/test_d45_needs_tick.py` (new)
  - `tests/unit/test_activation_signals.py`, `tests/unit/test_context_builder.py`,
    `tests/unit/test_d39_storage.py`, `tests/unit/test_d39_tick.py`,
    `tests/unit/test_d45_character.py` (new), `tests/unit/test_d45_storage.py` (new),
    `tests/unit/test_d45_tick.py` (new)
- **Evidence commit (this commit) adds only:**
  - `benchmarks/results/{summary,ablations/summary}.{csv,json}` (mock re-stamp)
  - `benchmarks/results/external/ab-armB-d45-base/summary.json` and
    `benchmarks/results/external/ab-armB-d45/summary.json`
  - `docs/engineering/AUDIT_ANSWERS.md`
- **Untouched:** no `automation/**`, `world/**`, `benchmarks/harness/**`, `migrations/**`,
  `docs/engineering/TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`,
  thesis/DOCX, dependency/config/CI change; no second worktree; no merge/push of `main`; gitignored
  `benchmarks/results/external/ab-armB-d45*/trace.jsonl` not committed.

## A9 — Determinism — PASS

- **Claim:** no RNG or wall clock was added; the needs tick is pure and deterministic; the repo-backed
  determinism test now seeds a below-gate need (`social=0.2`), asserts a `"needs"` activation reason
  occurred, compares `social`/`purpose` plus mood/energy/version/updated_tick across two reseeded
  runs, and compares the tick `deterministic_digest()` unchanged.
- **Tests:** `tests/e2e/test_determinism.py:30` `test_noop_loop_deterministic`, `:34`
  `test_different_seed_differs`, `:38` `test_trace_is_valid_jsonl_with_ten_ticks`;
  `tests/integration/test_d39_character.py:456`
  `test_repo_backed_two_runs_have_identical_character_state_and_digest`;
  `tests/unit/test_d45_character.py:174` `test_character_needs_tick_is_deterministic`;
  `tests/unit/test_context_builder.py:91` `test_render_is_deterministic`.
- **Command/output:** targeted unit run above (`158 passed in 0.13s`); integration run above
  (`13 passed in 1.75s`); full `876 passed` / `127 passed` runs in A7.

## Open questions

None.

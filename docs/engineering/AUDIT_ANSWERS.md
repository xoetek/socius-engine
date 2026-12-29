# AUDIT_ANSWERS

Gate: D98
Round: D98-R1
Status: READY_FOR_AUDIT

Implementer handoff for **D98** (old-age death and memory — Living world roadmap #3), worktree
`.worktrees/d98-old-age-death`, branch `feature/d98-old-age-death`, contract root `main`
(`Gate: D98`, `Worktree: .worktrees/d98-old-age-death`, `Branch: feature/d98-old-age-death`,
`Lifecycle: implementing`, `ImplementerWrite: benchmarks/results`). Contract baseline is `main`
`ca8b0f5`; local `main` at handoff is `3fd8826` (D98 promotion + VSCode worktree record, docs-only
after `ca8b0f5`); `git merge main` from the worktree returned `Already up to date.`. Implementation
commit is `75572f8`; the follow-up commit on this branch carries the mock re-stamp and this evidence
file. Nothing was merged or pushed to `main`.

**Subagents used.** Dispatched with `agentScope="both"`, `confirmProjectAgents=false` (trusted
repo); no built-in `worker` or `tester` was used.
- `impl-graph` — domain enum/error/model/writes/mortality, `T28_death.cypher`, `C17`/`C18`,
  `activation_signals.cypher`, `writer.py` kind wiring + commit-time guard, `invariants.py`.
- `impl-orchestrator` — `tick_deaths.py`, tick namespace constants, engine/planner/character/S2/
  player wake/routine exclusions, validators actor/target `E_AGENT_DEAD`, `consistency.py` rules.
- The lead implementer reviewed both diffs, fixed the `T28_death` Cypher syntax/scope issues found
  on real Neo4j, wrote the D98 unit and integration tests, updated the existing test pins that
  the death pass and the two new checks legitimately moved, ran the gates, ran the mock re-stamp
  and wrote this evidence.

**D98-D2 reconciliation.** The BACKLOG row named `T26_death.cypher`, but `T26_speak_target_present`
already occupies the read registry (`graph/cypher/read/`). The new write template is
`T28_death.cypher` (D98-D2), registered in `TEMPLATE_BY_KIND["death"]`.

**Design notes.**
- **Mortality rule (D98-D3).** `old_age_death(session_seed, tick, agent_key, birth_tick, *,
  ticks_per_day, days_per_year)` is pure, rolls only at `tick % ticks_per_day == 0`, only for
  `life_stage_for(age_days(...)) == "elder"` (>= 55 y), and keys the uniform draw strictly on
  `(session_seed, day, agent_key)` via `derive_seed(session_seed, day_for(tick), "death")` then
  `rand_key(base, agent_key) / 2**64`. Hazard table (per rolled day, in years): 55-59 0.002,
  60-64 0.005, 65-69 0.012, 70-74 0.025, 75-79 0.05, 80-84 0.10, 85+ 0.20. No other death cause.
- **Death write location rule (D98-D4).** Current open `LOCATED_IN` location; if in transit (no
  open stay), `moving_from` (the last known location); else the most recent closed `LOCATED_IN`
  by `valid_to_tick DESC`. The five journey props are cleared so `C05` stays green.
- **No `AgentStatus.ABSENT` change.** `ABSENT` remains reserved/unused; only `alive` and `dead`
  are used.
- **No prompt change.** `AGENT`/day header/prompt text unchanged; no `status` fragment was added;
  the default engine death summary string is ASCII (`umiera z powodu starosci`) in
  `writer.py`/`tick_deaths.py` so no Polish-diacritic literal was added outside `prompts_pl.py`.

**Files changed** (`git diff --name-status main...HEAD` at the implementation commit `75572f8`, plus
the evidence/re-stamp commit):
- `src/socius_engine/domain/{enums,errors,models,writes,invariants}.py`, new
  `src/socius_engine/domain/mortality.py`
- new `src/socius_engine/graph/cypher/write/T28_death.cypher`, new
  `src/socius_engine/graph/cypher/checks/{C17_agent_death,C18_agent_dead_tasks}.cypher`,
  `src/socius_engine/graph/cypher/read/activation_signals.cypher`, `src/socius_engine/graph/writer.py`
- `src/socius_engine/orchestrator/{tick_constants,tick_engine,tick_lifecycle,tick_base,tick_world,tick_turns,tick_player,validators,consistency}.py`,
  new `src/socius_engine/orchestrator/tick_deaths.py`
- new `tests/unit/test_d98_old_age_death.py` (16 unit tests), new
  `tests/integration/test_d98_death.py` (9 integration tests)
- updated existing pins legitimately moved by D98: `tests/unit/test_d37_graph_units.py`
  (C1..C18, 18 checks, INV-18/INV-19), `tests/unit/test_queries.py` (18 check files, C01..C18),
  `tests/unit/test_d39_tick.py` (death pass adds a pre-activation `agent_core` read per agent),
  `tests/unit/test_d83_writer_depth.py` (unscripted `agent_core` guard read is transparent to the
  D83 template-order fake), `tests/integration/test_consistency_check.py` (16 -> 18 rules)
- `benchmarks/results/external/ab-d98-manifests/{base,new,eligibility}.json` (manifest neutral,
  `mock_restamp`), `benchmarks/results/{summary,ablations/summary}.{csv,json}` (mock re-stamp at
  `75572f8`), `docs/engineering/AUDIT_ANSWERS.md` (this handoff)

No `examples/**`, `migrations/**`, `automation/**`, `.pi/**`, `tools/**`, `Makefile`, `README.md`,
`TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, thesis/DOCX, `world/**`,
`scenarios/**` or dependency change. `scenarios/scale-20.json` is byte-identical to `main`
(sha256 `9e2843f84ee6c98d328442eb5f2599a6cc49c17a74f5f4777249751d886d779a` both sides).

**Feature firing in the recorded sample.** Defined deterministic sample: 100 agents aged 90
(hazard 0.20), seed 42, day 1 -> **19 deaths** (`test_recorded_death_count_in_defined_sample`);
same 100 keys aged 54 (not elder) over 5 days -> **0 deaths** (recorded negative).
Demo fixture end-to-end sample: seed 856, tick 0 -> **1 death** (marta, 58 y, rynek), verified on
real Neo4j with every D98-D4 clause (`test_engine_death_pass_commits_full_death_state_on_real_graph`);
the dead agent is excluded from scheduler/routine/character/planner/S2/player wake in the unit
sample (0 dead-agent turns/plans/rotations) and from `activation_signals` (2/3 rows returned,
marta absent). No provider pair was run (manifest neutral).

---

## A1 — model / enums / errors (D98-T1)

**Claim.** `EventKind.DEATH`, `ErrorCode.E_AGENT_DEAD` with a repair hint, optional validated
`Agent.died_tick`, and `"death"` in `WriteActionKind` with writer/T28 wiring are all present.

- `EventKind.DEATH`: `src/socius_engine/domain/enums.py:125`.
- `ErrorCode.E_AGENT_DEAD`: `src/socius_engine/domain/errors.py:77`; repair hint constant and
  `REPAIR_HINTS` entry: `src/socius_engine/domain/errors.py:116,121`.
- `Agent.died_tick: int | None = None` + before-validator (rejects bool/non-int):
  `src/socius_engine/domain/models.py:97-98,110-117`.
- `WriteActionKind` `"death"`: `src/socius_engine/domain/writes.py:51`.
- Writer wiring: `TEMPLATE_BY_KIND["death"] = "T28_death"` (`graph/writer.py:66`), in
  `_VERSION_GUARDED` (`:78`), not in `_LEASE_GUARDED` (`:100`), `_GUARD_BY_KIND["death"] =
  ("Agent", "agent")` (`:115`), `_death_params` (`:493-516`) and `_params` dispatch (`:1090`).

**Tests / command / output.** `tests/unit/test_d98_old_age_death.py`:
`test_error_code_agent_dead_and_repair_hint` (`:48`), `test_event_kind_death_closed` (`:55`),
`test_agent_died_tick_validates_optional_int` (`:62`),
`test_write_action_kind_death_and_writer_wiring` (`:72`).

```
.venv/bin/pytest tests/unit/test_d98_old_age_death.py -q -o addopts="" -p no:cacheprovider
16 passed in 0.13s
```

---

## A2 — mortality rule (D98-T2)

**Claim.** The rule is a pure, seed-deterministic once-per-day old-age roll keyed only on
`(session_seed, day, agent_key)`; only elders are eligible; the hazard curve is declared and
pinned; replay/re-seed recomputes the same death.

- Pure function + hazard table + day-boundary/elder gating:
  `src/socius_engine/domain/mortality.py:44-53,65-101` (`day = day_for(...)` `:86`,
  `age_days`/`life_stage_for` `:87-88`, day-boundary guard `:89-90`, elder guard `:91-92`,
  `derive_seed(session_seed, day, "death")` + `rand_key` `:99-100`, `draw < hazard` `:101`).
- No state/wall-clock/draw-order dependence; `derive_seed`/`rand_key` imported lazily `:97`.
- Death pass calls it once per alive elder at each tick, skips dead agents (never re-rolled):
  `src/socius_engine/orchestrator/tick_deaths.py:53-67` and `:80-150`.

**Tests / command / output.** `tests/unit/test_d98_old_age_death.py`:
`test_hazard_table_is_declared_and_monotonic` (`:97`),
`test_only_elders_eligible_and_age_boundary` (`:113`),
`test_roll_only_on_day_boundary_and_once_per_day` (`:125`),
`test_determinism_keyed_only_on_seed_day_and_agent_key` (`:138`),
`test_recorded_death_count_in_defined_sample` (`:150`, 19 deaths / 100 aged-90 agents; 0 deaths
for non-elders). Replay/reseed on real Neo4j:
`tests/integration/test_d98_death.py::test_death_pass_recomputes_identical_death_after_fresh_reseed`
(`:391`) — same seed/tick reproduces the same death Event key/summary/location and `died_tick=0`;
same-tick rerun is idempotent (one death Event) inside
`test_engine_death_pass_commits_full_death_state_on_real_graph` (`:141`).

---

## A3 — death write (D98-T3, D98-D4)

**Claim.** One engine-driven `T28_death` commit performs every death-state write in one
transaction through the gatekeeper, not lease-guarded, Agent-version CAS guarded.

- Template `src/socius_engine/graph/cypher/write/T28_death.cypher`:
  - Agent CAS: `:13-16`; (a) `status='dead'`, `died_tick=$tick`, `gold=0`: `:17`.
  - Death location resolution (open stay -> `moving_from` -> most recent closed): `:21-42`.
  - (b) close open `LOCATED_IN` (`valid_to_tick`, version/updated tick): `:45-50`; (c) clear all
    five journey props: `:54-55`.
  - (d) `death` Event key `'e_' + $turn_id + ':death'`, `kind='death'`, `source='system'`,
    `visibility='PUBLIC'`, location, actor + living co-located witnesses + `OCCURRED_AT`:
    `:58-77`.
  - (e) close `OWNS`, zero ownership/clear `owner_key`/`owner_id`/`visibility='PUBLIC'`, close
    item placement and open `LOCATED_IN` to location: `:81-108`.
  - (f) deterministic co-located living adult heir (`status='alive'`, open stay, adult age
    window, `ORDER BY heir.key LIMIT 1`): `:112-123`; reassign `ASSIGNED_TO` + `Task.assignee_key`
    `:129-149`; else `status='failed'`, `assignee_key=NULL`, close `ASSIGNED_TO` `:135-141`;
    returns `a.version` in every path `:156`.
  - (g) `KNOWS`/`CALLS`/family ties never touched (no clause for them).
- Writer kind wiring + params: `src/socius_engine/graph/writer.py:66,78,115,493-516,1090`;
  not lease-guarded: `graph/writer.py:100` (and `tick_constants.py:34-35` own namespace/lease
  owner).
- Engine pass call site: `src/socius_engine/orchestrator/tick_engine.py:343-344` — `_death_pass`
  runs at the arrival-pass slot before `_arrival_pass`, OBSERVE, ACTIVATE/planner/character/S2;
  one `ValidatedAction(kind="death")` commit via `gatekeeper.commit_turn(
  strict_graph_version=False, turn_namespace=..., lease_owner=...)`:
  `src/socius_engine/orchestrator/tick_deaths.py:80-140`.

**Tests / command / output.** `tests/integration/test_d98_death.py` (real Neo4j):
- `test_engine_death_pass_commits_full_death_state_on_real_graph` (`:141`): status/dead/died_tick
  /gold=0, closed `LOCATED_IN` (`valid_to_tick=0`), all five journey props null, `death` Event at
  `rynek` with `source=system`, actor marta + witness barris, items `i_list`/`i_ziola` public with
  no owner and open `LOCATED_IN` at rynek, no open `OWNS`, task `t_seed_herbs` reassigned to
  co-located living adult `barris` with new `ASSIGNED_TO` and closed old edge, KNOWS+CALLS intact,
  C05/C08/C15/C17/C18 green, replay idempotent (1 death Event).
- `test_death_fails_open_tasks_without_co_located_adult` (`:283`): no co-located adult -> task
  `failed` + `assignee_key NULL` + closed `ASSIGNED_TO`, only actor participates, checks green.
- `test_death_ignores_co_located_child_and_fails_tasks` (`:316`): co-located 10-year-old child is
  not an adult heir -> task failed, checks green.
- `test_death_in_transit_uses_last_known_location_and_clears_journey` (`:342`): in-transit death
  (closed stay + `moving_from='rynek'`, future arrival) -> Event/item location `rynek`, all five
  journey props cleared, task failed, C05/C08/C17/C18 green.

```
env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY -u DEEPSEEK_API_KEY -u OPENAI_API_KEY \
  SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider
243 passed in 52.67s
```

---

## A4 — dead-agent exclusions (D98-T4, D98-D5)

**Claim.** `self.agents` stays the static roster; a shared `_living_agents()` filter excludes dead
agents from scheduler/`fail_closed_plan`, routine records, character tick, daily planner, S2 pool,
player forced wake and graph-side activation signals.

- Shared helper: `src/socius_engine/orchestrator/tick_lifecycle.py:18-20`; dead set updated by
  `tick_deaths.py:53-57,150` and cleared on replay `tick_lifecycle.py:40-41`.
- Scheduler + `fail_closed_plan`: `tick_engine.py:344,422,424` receive `living`;
  forced wake filter `tick_engine.py:430` and `tick_player.py:40`;
  dead dialogue targets not queued for wake `tick_player.py:234`.
- Routine records: `tick_turns.py:259` excludes `_dead_agents`.
- Character tick: `tick_world.py:185-192` iterates living and defensively skips status dead;
  daily planner: `tick_world.py:315`.
- S2 pool/rotation: `tick_engine.py:769-770` passes `living` to both `maybe_spawn(agents=)` and
  `_s2_located_agents(living, signals)`; guarded by `if system2_active and living`.
- Graph-side signal read: `graph/cypher/read/activation_signals.cypher:4` (`WHERE a.status =
  'alive'`).

**Tests / command / output.** `tests/unit/test_d98_old_age_death.py`:
`test_dead_agent_excluded_from_scheduler_routine_character_planner_s2` (`:331`) asserts static
`engine.agents == [kael, barris, marta]`, living `[kael, barris]`, scheduler receives only
`(kael, barris)`, dead agent has 0 turns / 0 routine records / 0 character commits / 0 planner
tasks / absent from S2 `agents`+`located`; `test_fail_closed_plan_and_routine_exclude_dead_agent`
(`:378`) asserts fail-closed plan receives only living, `cognitive_active=0`,
`deferred_turns=2`, no dead routine/character/planner; `test_player_forced_wake_skips_dead_agent`
(`:395`). Integration:
`tests/integration/test_d98_death.py::test_activation_signals_query_excludes_dead_agent` (`:468`)
after a real death commit returns kael+barris only (marta absent).

---

## A5 — typed refusals + `at(...)` (D98-T5, D98-D6)

**Claim.** An actor or target that is dead is refused typed (`E_AGENT_DEAD`) at validation with a
repair hint, with a race-safe writer commit backstop; a bound `Player` keeps the binding and gets
`PlayerReceipt(status='rejected', reason='E_AGENT_DEAD')`; `at(agent, loc)` is false once the
`LOCATED_IN` stay closes at the death tick.

- Validator helper `_agent_is_dead` (`status='dead'` or non-null `died_tick`):
  `src/socius_engine/orchestrator/validators.py:229-241`.
- Dead-actor guard beside `E_IN_TRANSIT`, before the in-transit guard and reference loop:
  `validators.py:640-650` (also anchors Player dialogue/action validation via the bound agent).
- Dead-target guard in the reference loop: `validators.py:721-729`.
- Writer commit backstop: `graph/writer.py:281-310` (actor = turn.agent_key or
  `player_speak`/`player_introduce` `bound_agent_key`; targets = `speak` targets/`target_key`,
  `player_speak` `target_key`, `transfer_gold`/`transfer_item` `to_key`; skipped for `death` and
  `ambient_beat`) + `_guard_agent_alive` `graph/writer.py:455-490` raising
  `Conflict(code=ErrorCode.E_AGENT_DEAD, policy=REJECT, guard="agent_alive", node=key,
  expected="alive", actual="dead")`. No new Cypher file: it reuses static `agent_core`.
- `at(...)` false by construction: `T28_death` closes `LOCATED_IN` with `valid_to_tick=$tick`
  (`T28_death.cypher:45-50`); `domain/conditions.py` evaluator already checks active edges and
  `T22_condition_at.cypher` returns the task row as unmet at `tick >= valid_to_tick`.

**Tests / command / output.** Unit `tests/unit/test_d98_old_age_death.py`:
`test_validator_refuses_dead_actor` (`:469`), `test_validator_refuses_dead_target` (`:483` for
SPEAK_TO + PAY_GOLD), `test_at_condition_false_once_located_in_closed_at_death_tick` (`:501`:
`False` at closed tick 5, `True` at tick 4). Integration
`tests/integration/test_d98_death.py::test_writer_commit_time_dead_guard_and_at_condition_after_death`
(`:483`): direct `Writer.commit_turn` dead actor -> `Conflict E_AGENT_DEAD guard=agent_alive
node=marta`; dead target (kael pays dead marta) -> same typed guard node=marta; committed
`T22_condition_at` returns the `t_at_death` row as unmet after `T28_death`.
Player receipt integration
`tests/integration/test_d98_death.py::test_bound_player_gets_typed_agent_dead_receipts_and_keeps_binding`
(`:611`): bound `alice->marta`, a queued WAIT submitted while alive is rejected in the tick-0
`player_outcomes` with `reason=E_AGENT_DEAD` because the death pass commits first; after death
`submit_player_action` and `submit_player_message` both return `status='rejected'`,
`reason='E_AGENT_DEAD'`, the binding remains `alice<->marta` (`player_for_client` non-null), and
no pending turn is queued.

---

## A6 — consistency checks C17/C18 (D98-T6, D98-D7)

**Claim.** `C17_agent_death` (INV-18) and `C18_agent_dead_tasks` (INV-19) are new static checks,
registered in `INVARIANTS`/`CHECKS` (C1..C18) and `RULES`; clean graph green and deliberate
violations reported on real Neo4j.

- `C17_agent_death.cypher:1-18`: dead Agent requires `died_tick` non-null, `<= world tick`,
  `>= birth_tick`, no open `LOCATED_IN`, all five journey props null; alive Agent requires
  `died_tick IS NULL`.
- `C18_agent_dead_tasks.cypher:1-8`: no open (`open`/`in_progress`/`blocked`) task has an open
  `ASSIGNED_TO` edge from a dead Agent.
- Registration: `domain/invariants.py:144-157` (`INV-18`->`C17`, `INV-19`->`C18`), `CHECKS =
  range(1, 19)` at `:165`; `orchestrator/consistency.py:37-38` (`RULES["C17"]`, `RULES["C18"]`).

**Tests / command / output.** Unit
`tests/unit/test_d98_old_age_death.py::test_c17_c18_checks_registered_and_static` (`:522`).
Integration `tests/integration/test_d98_death.py::test_c17_c18_clean_graph_and_violations` (`:422`):
clean graph green; violations reported for dead-without-`died_tick` (`marta`), dead-with-open-
`LOCATED_IN` (`marta`, `open_location=rynek`), alive-with-`died_tick` (`kael`), and open task
assigned to dead (`t_seed_herbs`, `marta`). Full consistency on clean graph is also green through
`tests/integration/test_consistency_check.py` (`18` rules).

---

## A7 — digest / manifest / gates / re-stamp (D98-T7, D98-D8)

**No digest move.** No `TickReport` field was added (preferred branch of D98-D8); `deterministic_digest()`
is untouched, `tests/e2e/test_determinism.py` passes and the existing digest pin tests in the fast
suite pass unchanged (`2354 passed, 1 skipped`).

**Manifest neutral (`verdict: mock_restamp`, no provider pair).** Manifest pair recorded at
`benchmarks/results/external/ab-d98-manifests/{base,new,eligibility}.json`:
- `base.json` is the post-D97 manifest (`benchmarks/results/external/ab-d97-manifests/new.json`);
  `git diff f47806b..ca8b0f5 -- src world/demo_v1.json scenarios tools` is empty (only docs/workflow
  gates between the D97 code and D98 baseline), so the baseline code/prompt/fixture surface is
  identical.
- `diff -u base.json new.json` is empty; `hashes_equal: true`; `changed_hashes: []`;
  `changed_fields: []`; `reasons: []`; `pair_required: false`; `verdict: "mock_restamp"`
  (`eligibility.json:2-25`); manifest sha256 `67df60b3...` on both sides. No prompt/schema/fixture
  hash moved.

**Mock re-stamp.** `benchmarks/results/{summary,ablations/summary}.{csv,json}` regenerated at the
clean implementation commit `75572f8` (`commit=75572f83870756902475a7c04897949f7946b391`,
`dirty=False`; 30 + 40 rows). Both summaries are value-identical to the previous stamp apart from
`commit`/`wall_s` (`value_diffs 0` on all fields except `commit`,`wall_s`). The sandbox only
allows allowlisted loopback ports, so the real `socius bench` CLI was run against the existing
local `neo4j:5.26-community` test container on `:7688` via a `/tmp` wrapper that only substitutes
the container factory (the bench matrix, harness and writers are unchanged repo code); no repo
file was changed for this.

**Gates at final branch HEAD** (commands run from the worktree; provider keys unset):
- `make test-fast` -> `2354 passed, 1 skipped`
- `tests/integration` (real Neo4j `:7688`) -> `243 passed`
- `tests/concurrency` -> `6 passed`
- `make lint` -> `All checks passed!` / `354 files already formatted`
- `make typecheck` -> `Success: no issues found in 118 source files` and `... in 2 source files`
- `make test-prompts` -> `PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`
- `make audit` -> `audit: 0 fail, 0 warn, 12 info`; both bench rows `stamped
  75572f83870756902475a7c04897949f7946b391; only docs/artefacts changed since ...`; dead-ref 1843.

**Baseline-fails evidence (pre-gate `src/` restored from `main`, new tests kept).**
```
git stash push -u -- src
pytest tests/unit/test_d98_old_age_death.py -> 15 failed, 1 passed in 0.23s
pytest tests/integration/test_d98_death.py -> 9 failed in 0.88s
git stash pop
```
The single baseline-passing unit test is `test_at_condition_false_once_located_in_closed_at_death_tick`
— `evaluate_condition` already goes false once `LOCATED_IN` is closed at the tick; the test pins
that contract (the corresponding committed-graph/player/writer/death-pass tests all fail on
baseline). Every other new unit test (15/16) and all 9 integration tests fail before the gate.

---

## A8 — scope proof

- `git diff --name-status main...HEAD` contains only the files listed above: `src/socius_engine/**`,
  `tests/**`, `benchmarks/results/**` (declared via `ImplementerWrite: benchmarks/results`) and
  `docs/engineering/AUDIT_ANSWERS.md`.
- `scenarios/scale-20.json` byte-identical to `main` (sha256 `9e2843f8...`, diff lines 0);
  `world/demo_v1.json`, `examples/**`, `migrations/**`, `automation/**`, `.pi/**`, `tools/**`,
  `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`,
  thesis/DOCX are untouched. No new setting or dependency.
- `bash automation/workflow/check-role-scope.sh implementer main` -> `check-role-scope: OK
  (implementer, base=main)` (re-verified after the evidence/re-stamp commit).

---

## Open questions / caveats

- None blocking. The template-id reconciliation (`T26` in BACKLOG -> `T28_death.cypher`) is per
  D98-D2 and recorded here. `AgentStatus.ABSENT` remains reserved/unused per D98-D5. No provider
  pair was run because the manifest pair is neutral; the gate is mock-restamped per the bench-stamp
  rule. The only baseline-passing new test is the `at(...)` predicate pin explained in A7.

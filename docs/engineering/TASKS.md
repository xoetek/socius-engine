# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 open.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** is the open cleanup gate; the autonomy roadmap continues D45 → D46 → D47 → D48 → D49 → D50. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

**Owner standing delegation (2026-12-19):** the owner granted the architect standing permission to close the remaining slide-truth roadmap gates (D35 → D38 → D39 → D37, plus each gate's cleanup) autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option. **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL that needs a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded roadmap, a new owner decision not covered by the recorded recommended options, or a missing-evidence situation.

**Owner standing delegation — autonomy roadmap (2026-12-20):** the owner granted the architect the same standing permission for the **autonomy roadmap** (D44 → D45 → D46 → D47 → D48 → D49 → D50, plus each gate's cleanup): run the full cycle autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option recorded in `BACKLOG.md` § "Autonomy roadmap". **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL needing a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded autonomy roadmap, a new owner decision not covered by the recorded defaults, or a missing-evidence situation.

**Post-roadmap provider check (owner decision 2026-12-19, reaffirmed):** when **D37 and cleanup-D37** close, the next action is **one quick provider run** — a fresh recorded pair on a clean tree (`deepseek-flash`, 80 ticks, seed 42, resolved model id captured, `dirty=false`), an observability check of the gates just shipped, **not** a gate claim (single seed, single provider). Record the pair in `BACKLOG.md` § D17 and in the D37 merge record; do **not** close the roadmap without it.

---

## Slide-truth roadmap (owner decision, 2026-12-19 — top priority)

The owner asked that the claims made on the project slides ("czym ma być / po co / jak działa") become
**true in the tree**, not just designed. The 2026-12-19 source survey ([`SRC_SURVEY.md`](SRC_SURVEY.md))
identified the gaps and they are split into six ordered gates. **One gate is active at a time**; each
feature gate is followed by its cleanup gate; nothing after the active gate is authorized until the
architect promotes it into this file. Briefs for the queued gates live in
[`BACKLOG.md`](BACKLOG.md) § "Slide-truth roadmap".

| Order | Gate | Slide claim it makes true | Brief |
|---|---|---|---|
| 1 | **D34** (merged `749f5ee`; cleanup-D34 merged `9d1067c`) | Slajd 3.5 — System 2 asynchronously tidies memory | S2's commit is real and honestly counted (was a silent no-op: turn-id collision with S1) |
| 2 | **D36** (merged `6832a01`; cleanup-D36 merged `a02cc5c`) | Slajd 2.3 — agent knows only what it saw/heard; Slajd 3.1 — only stimulated agents wake (reworded per D42/B-a: stimulated agents wake first; a silence ceiling guarantees liveness) | knowledge-isolation correctness (fail-closed renderer, belief provenance, `LOCATION` scope, S2 ACL parity) + activation/stimulus correctness |
| 3 | **D35** (merged `cf39936`; cleanup-D35 merged `df286de`) | Slajd 1.3 — subjective memory: facts vs beliefs, mistakes, lies, gossip | belief write surface (`memory_proposals` → `KNOWS_ABOUT`), `evidence_event_id` as graph key, witness-scoped `SPEAK_TO`, explicit `assert_fact` refusal |
| 4 | **D38** (merged `ff357ee`; cleanup-D38 merged `7c1308e`) | Slajd 3.5 — System 2 updates long-term relations; Slajd 1.2 — relations matter | S2 kind dispatch (`RELATIONSHIP_DELTA` → `change_relation`), `T8` hardening, explicit refusals for `TASK_CREATION`/`GLOBAL_EVENT`, relations rendered in the S1 prompt |
| 5 | **D39** (merged `692998b`; cleanup-D39 merged `27da65e`) | Slajd 1.2 — personalities, needs, relations drive decisions | `traits` in the agent context + deterministic per-tick mood/energy dynamics through a static template with a real `mood_delta` |
| 6 | **D37** (merged `9ba5de9`; cleanup-D37 merged `6605b8a`) | Slajd 2.4 — computational scalability | product-CLI batching parity (`--batch-size`, `--scenario`), loadable `gen-world` (alias dump + adapter honours the fixture), honest `bench` (consistency computed, agents from fixture, harness in the dirty stamp), D25 label fix, CLI/unit test gaps, query parity for `repository`/`writer` |


**Owner decision (2026-12-19):** **D41** (decision-contract robustness — fix the measured degradation classes from the
2026-12-19 probe, with a fresh recorded provider pair) ran **before** the six roadmap gates below; D41 (`e3b646e`) and
cleanup-D41 (`06bdf2e`) are closed and archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). The roadmap
continues in the recorded order (D36 → D35 → D38 → D39 → D37); D41 follow-ups and one slide-wording decision are parked in
[`BACKLOG.md`](BACKLOG.md) (§ D41-a, § D42).
**Known wording exception (not code):** the slide's "Event Sourcing" is not what the tree does — it
records an event log plus deterministic replay from the recorded trace, and state is a mutable
versioned graph, not a fold of events. Recommended: reword the slide to "dziennik zdarzeń +
deterministyczny replay". Optional **D40** in `BACKLOG.md` if proper event sourcing is ever wanted.

---

Gate: D44
Worktree: .worktrees/chore-d44
Branch: chore/d44
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d44 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
Merge commit: 15a9653
Closed: 2026-12-20 — D44 accepted and merged (Round 85 PASS); cleanup-D44 now open
ImplementerWrite: —
Baseline: main `15a9653` (D44 merged; cleanup-D43 `853b878` merged; autonomy roadmap `8053018`; survey 2026-12-20 @ `b3bc07d`)

---

# D44 (active) — Day clock and deterministic daily plans (autonomy roadmap #1)

**Owner decision (2026-12-20):** the autonomy roadmap (`BACKLOG.md` § "Autonomy roadmap") starts with
**D44**, promoting **D1** (day clock and daily plans — deterministic first). **Decisions (architect,
recorded under the owner's standing delegation):**
- **A1 day and phases.** `ticks_per_day = 20`; `day = tick // ticks_per_day + 1` (**derived**, never
  stored as a node); four 5-tick phases `rano` (0–4), `poludnie` (5–9), `wieczor` (10–14), `noc`
  (15–19). The S1 prompt gains a top line `DZIEN <n> | faza=<phase>` right after the `SIM …` header.
- **A2 plan template (deterministic, no provider).** At the start of each day, for every agent,
  generate **0–1** planned task with `derive_seed(session_seed, day, agent)` from three archetypes:
  `talk` ("Porozmawiaj z <agent>" — target another agent in the fixture), `visit` ("Odwiedź
  <location>" — a fixture location), and `free` (no task — the mandatory free/social day). Only
  archetypes solvable with existing verbs (`SPEAK_TO`, `MOVE_TO`; no "deliver the herbs" until D48).
- **A3 task identity and cap.** task key `daily:<day>:<agent>:<slot>` (slot `0`, one per agent-day),
  `assignee = agent`, `created_by = planner`, `priority` fixed (5), `due_tick` = last tick of that day
  (day start + `ticks_per_day` − 1) → the existing `task_due` activation signal wakes the agent as the
  day closes. **Cap:** an agent with **≥2 open planned tasks** gets no new plan (existing seeded tasks
  do not count); an existing task with the day key makes generation a no-op (idempotent).
- **A4 `create_task` write path.** New static template `graph/cypher/write/T15_create_task.cypher`
  (MERGE a `Task` node with the A3 fields + `status='open'`, `version=1`, `created_tick=$tick` and an
  `ASSIGNED_TO` edge to the assignee; **no** Event/Fact), registered in `TEMPLATE_BY_KIND`, with a
  `_params` hook validating the fields with typed `TurnRejected`; committed by the engine through
  `TransactionGatekeeper.commit_turn(..., actions=…)` with its own `turn_namespace`/`lease_owner`
  (e.g. `planner`/`planner-worker`) — **never exposed to the LLM's action schema**, and **not**
  reachable via S2 `TASK_CREATION` (that stays refused until D47).
- **A5 engine hook.** `TickEngine.run_tick` runs the planner once per day boundary (before the turn
  loop), for all agents in sorted order; re-running a tick writes nothing new (idempotent by key);
  no provider call, no wall clock, no RNG outside `derive_seed`.
- **A6 evidence.** Prompt content changes (`DZIEN` line + planned tasks) → mock summaries re-stamped
  (`dirty=False`, diff shown) **and a fresh recorded provider pair** (base = branch base commit,
  treatment = implementation commit, 80 ticks, seed 42, `deepseek-flash`, clean tree) with the honest
  single-seed caveat; report non-`WAIT` turns, task actions, completions, degraded counts.

## Where this gate starts (read from the tree 2026-12-20, `main` @ `853b878`, survey in [`SRC_SURVEY.md`](SRC_SURVEY.md))

- Goals come only from the fixture: `world/demo_v1.json` tasks (`created_by: world_init|narrator`);
  `simulation/worldgen.py:79` generates `task_XXXX`; `socius run` creates none.
- `WriteActionKind` already lists `create_task` (`domain/writes.py:31`) with **no template**
  (`graph/writer.py` `TEMPLATE_BY_KIND`), so a validated action would raise `E_UNSUPPORTED_KIND`.
- S2 `TASK_CREATION` is refused (`orchestrator/synthesizer.py:402`) — stays refused in D44 (D47).
- `task_due` is a live activation signal (`graph/cypher/read/activation_signals.cypher` `task_due_in`
  → `orchestrator/activation.py` scoring); a task with `due_tick` therefore wakes its assignee.
- Prompt header: `context_builder.py:177` `header = f"SIM t={ctx.tick} d={ctx.depth} mode={mode}"`;
  sections/`_assemble` at `:254-283`; the `AGENT` line carries `traits=`/`mood`/`energy`/`gold` (D39).
- Engine-initiated commit precedent: D39's per-tick character update (`tick_engine.py:349-464`) and
  S2's `commit_turn(..., actions=…)` (`synthesizer.py:239-262`, `gatekeeper.py:56-60`).
- Existing tests to respect: `tests/unit/test_queries.py` (registry: 14 checks, `T13`/`T14` present,
  `T3_assert_fact` absent), `tests/unit/test_context_builder.py` (line-prefix allowlist, budget
  truncation, determinism), `tests/e2e/test_determinism.py`, `tests/unit/test_d39_*`.

## D44-T1. Day/phase derivation and prompt line (A1)

- Add a small pure helper (e.g. `domain/day_clock.py`) with `day_for(tick)`, `phase_for(tick)`,
  `phase_window(tick)` and unit tests at the boundaries (0, 4, 5, 19, 20, 39, 40).
- `context_builder.build` renders `DZIEN <n> | faza=<phase>` as the second header line (after `SIM …`)
  in the core bucket; deterministic; the line-prefix allowlist test and the budget truncation test are
  updated deliberately; re-render byte-identical.

## D44-T2. Deterministic daily plan template (A2, A3)

- Pure planner function: `(session_seed, day, agent, fixture_refs) → plan | None`, using
  `derive_seed(session_seed, day, agent)` from `simulation/rng.py`; archetype picked from
  `{talk, visit, free}`; `talk`/`visit` target chosen deterministically from the fixture's agents /
  locations (excluding the agent itself); `free` creates nothing.
- Cap: ≥2 open `created_by='planner'` tasks for the agent → `None`. Idempotency: task key
  `daily:<day>:<agent>:0`.
- Tests: same seed → same plan across runs; different day or agent → different deterministic pick
  (statistically demonstrated over a table of seeds/days/agents, not a single sample); every generated
  task has a fixture-existing target; `free` days create nothing; the cap holds; a seeded task does
  not count against the cap.

## D44-T3. `create_task` write path (A4)

- `T15_create_task.cypher` + `TEMPLATE_BY_KIND["create_task"]` + `_params` hook (typed `TurnRejected`
  for missing/invalid `task_key`/`assignee`/`title`/`priority`/`due_tick`, never `ParameterMissing`),
  `ASSIGNED_TO` edge to the assignee; no version guard needed for a MERGE-create (state that).
- The LLM action schema is untouched (no `create_task` action for the model); S2 `TASK_CREATION`
  remains refused.
- Tests (integration, real Neo4j): a `create_task` action creates the Task with the A3 fields and the
  `ASSIGNED_TO` edge; re-running writes no duplicate; consistency stays green; registry test includes
  `T15`.

## D44-T4. Day-boundary planner hook (A5)

- `TickEngine.run_tick`: on `tick % ticks_per_day == 0` (before the turn loop) run the planner for all
  agents in sorted order and commit the created tasks in one engine-initiated turn
  (`planner`/`planner-worker`); skips agents with no plan; failure is recorded, never aborts the tick.
- Tests: day boundary creates tasks for all agents (cap/free respected); non-boundary ticks create
  none; replay of the same tick writes nothing new; a tick with the planner unset/disabled behaves as
  before; `graph_version` increases by exactly the number of planner commits.

## D44-T5. Regression, re-stamp and recorded provider pair (A6)

- ruff/format/`mypy --strict` clean; unit/contract/e2e green (`680 passed` before this gate);
  integration/concurrency green against real Neo4j 5.26; `make audit` 0 fail; mock summaries
  re-stamped at the implementation commit (`dirty=False`, diff shown — the `DZIEN` line and planned
  tasks are the intended prompt change).
- **Recorded provider pair**: `ab-armB-d44-base` (branch base commit) and `ab-armB-d44` (implementation
  commit), 80 ticks, seed 42, `deepseek-flash`, `--capture-rejections`, both `dirty=false`; report
  turns / degraded / multi-attempt / non-`WAIT` turns / task actions / completions vs the base arm,
  with the single-seed caveat.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A9**: **A1** day/phase helper + rendered `DZIEN` line
(boundaries, determinism, allowlist/budget tests updated); **A2** planner determinism + archetype/target
validity + cap + `free` days; **A3** `T15_create_task.cypher` + `_params` typed validation + registry;
**A4** `create_task` integration (fields, `ASSIGNED_TO`, idempotent, consistency green, no LLM exposure);
**A5** day-boundary hook (all agents, once per day, replay-idempotent, failure recorded); **A6** provider
pair numbers + caveat; **A7** no regression (lint/format/mypy, unit/contract/e2e, integration/concurrency,
`make audit`); **A8** scope boundary (only `domain/{day_clock,writes,errors}.py` if needed,
`orchestrator/{context_builder,tick_engine,gatekeeper}.py`, `graph/{writer,queries}.py`,
`graph/cypher/write/T15_create_task.cypher`, `tests/**`, `benchmarks/results` re-stamp,
`benchmarks/results/external/ab-armB-d44*/summary.json`, `docs/engineering/AUDIT_ANSWERS.md`; no
`automation/**`, `world/**`, `benchmarks/harness/**`, `TASKS.md`, `BACKLOG.md`, `README.md` edit);
**A9** determinism (`tests/e2e/test_determinism.py` + repo-backed determinism + byte-identical re-render).

## Out of scope

- **D45** needs, **D46** stimulus/ambient, **D47** narrator-authored plans (`TASK_CREATION` stays
  refused), **D48** typed effects, **D49** movement realism, **D50** evaluation.
- No LLM-visible task creation; no plan for tasks needing verbs that do not exist; no new action type;
  no `gold`/economy change; no activation-threshold change; no provider call inside the planner.

## Definition of done

A1–A9 hold; every agent has a deterministic 0–1 planned task per day (or a documented `free` day and
the cap), rendered with `DZIEN n | faza=…`; tasks are created by a real `T15_create_task` write through
the gatekeeper on the day boundary (idempotent, capped, solvable); the recorded provider pair and the
mock re-stamp show the effect; `make audit` 0 fail; the auditor's PASS is the only thing that closes D44.

---

## D44 acceptance and merge record (architect, Round 85)

**Auditor verdict.** `AUDIT_REPORT.md` Round 85 (`Gate: D44`), audited commit
`26b67c53b7003dc1d3c95bfa03806d9fef8f476a`, branch tip `2b046b7a3628e9e4417df4e056ea43d16db6d944`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on `e6c9f58`; clean; `contains main=yes`.

**What shipped.** Day clock and deterministic daily plans (autonomy roadmap #1, promoting D1;
decisions A1–A6):
- **T1 day/phase + prompt line (A1)** — `domain/day_clock.py:55-83` `day_for(tick)=tick//20+1`,
  `phase_for` (`rano` 0–4, `poludnie` 5–9, `wieczor` 10–14, `noc` 15–19), absolute `phase_window`;
  `context_builder.py` renders `DZIEN <n> | faza=<phase>` after the `SIM` header.
- **T2 deterministic plan (A2, A3)** — `day_clock.py:86-261` `plan_daily_task(session_seed, day,
  agent, fixture_refs)` uses `derive_seed(session_seed, day, agent)`; archetypes `talk`/`visit`/`free`;
  key `daily:<day>:<agent>:0`; `due_tick` = day end; cap ≥2 open planned tasks; targets validated
  against the fixture.
- **T3 `create_task` write path (A4)** — `graph/cypher/write/T15_create_task.cypher` MERGE-creates the
  `:Entity:Task` (`status='open'`, `priority`, `due_tick`, `created_by`, `version`) with one
  `ASSIGNED_TO` edge and no Event/Fact; `graph/writer.py` template + typed `_params`; not exposed to
  the LLM; S2 `TASK_CREATION` still refused.
- **T4/T5 day-boundary hook (A5)** — `tick_engine.py:64-65` `planner`/`planner-worker`;
  `:192-193` invokes the planner only on `tick_id % 20 == 0` before the turn loop; `:489-586` iterates
  `sorted(self.agents)`, skips no-plan agents, commits via the gatekeeper; replay is a no-op.
- **Recorded provider pair (A6)** — base `ab-armB-d44-base` (`e6c9f58`) vs treatment `ab-armB-d44`
  (`0b6ac81`), both `dirty=false`, 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`:

| | turns | degraded | multi-attempt | actions | completed tasks |
|---|---|---|---|---|---|
| base | 25 | 6 | 7 | `BEGIN_TASK` 2, `COMPLETE_TASK` 2, `SPEAK_TO` 11, `WAIT` 9 | 2 |
| **treatment** | **32** | **1** | 10 | `BEGIN_TASK` **9**, `COMPLETE_TASK` **4**, `SPEAK_TO` 11, `WAIT` 7 | **4** |

  More turns, fewer degraded, and a real jump in task activity (the daily plan gives agents goals
  nobody authored). Single seed, single provider — no distribution claim.

Source files: `domain/day_clock.py` (new), `graph/cypher/write/T15_create_task.cypher` (new),
`graph/writer.py`, `orchestrator/{context_builder,tick_engine}.py`. Tests: `tests/unit/test_d44_day_clock.py`
(361), `test_d44_storage.py` (302), `test_d44_tick.py` (738), `tests/integration/test_d44_planner.py`
(486), plus context-builder/registry updates. Gate numbers: unit/contract/e2e **`815 passed`**,
integration/concurrency **`121 passed`** on real Neo4j 5.26, ruff/format/`mypy --strict` clean,
`make audit` 0 fail (DOCX mtime WARN only). Mock summaries re-stamped; both arm summaries tracked.

**Human approval.** `approvals.mjs merge-approve` record `M-mxvql2ep-c127` (`--gate D44`), approved by
**human** under the **standing owner delegation of 2026-12-20 (autonomy roadmap)**, bound to
`feature/d44-day-clock@2b046b7a3628e9e4417df4e056ea43d16db6d944`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `15a965354a5c894cea62b5fd8b8571bd07fe9f44`
(`--no-ff` of `feature/d44-day-clock` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d44-day-clock^{tree}
fe2064d37e0df24c657c93b2798824b364350f27  (merge tree == branch tree)
fe2064d37e0df24c657c93b2798824b364350f27
$ git diff --name-only 26b67c5 2b046b7
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `e6c9f58..15a9653`. **Post-merge CI: pending
verification** (owner to supply).

**Post-merge.** `.worktrees/d44-day-clock` removed; branch `feature/d44-day-clock` merged and deleted;
`.worktrees/chore-d44` (branch `chore/d44`) created; **cleanup-D44 opened**. Autonomy roadmap
continues with **D45** (needs drive behaviour) after cleanup-D44.

---

## Gate history index

Full text (D43/cleanup-D43, D37/cleanup-D37, D39/cleanup-D39, D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
D28/cleanup-D28, D27/cleanup-D27, D23, D25, D21, D20, D16, the X2/X1 gates, M9–M4) is in
[`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). This table is the index; it is not a contract.

| Gate | Verdict round | Outcome | Where |
|---|---|---|---|
| M4 inference client (API-only) | Round 10 | accepted | archive |
| M5 turn pipeline, S2 endpoint | Round 13 | accepted | archive |
| M6 activation, batching, scale, CI | Round 16 | accepted | archive |
| M7 replay, view, 50-tick evidence | Round 18 | accepted | archive |
| M8 consistency checker, baselines, matrix | Round 23 | accepted | archive |
| M9 submission readiness | Round 25 | accepted | archive |
| X1 external provider pilot | Round 26 | delivered post-submission; archived | archive |
| X2 narrator + repair A/B | Rounds 30–41 | accepted; merged `5b49a3e` | archive |
| cleanup-X2 | cleanup audits 1–2 | accepted; merged `79374c5` | archive |
| D16 decision-envelope normalisation | Round 44 | accepted; merged `99ef2b2` — no measured improvement | archive |
| D20 technical soundness | Round 46 | accepted; merged `a4c1d2a` — classes classified, degeneracy not improved | archive |
| D21 prompt-contract clarity | Round 48 | accepted; merged `5e1d837` — mechanism confirmed, ambiguity moved | archive |
| D25 measurement honesty | Round 49 | accepted; merged `1bfdbb6` — **no run ever changed the world**; A13 review gap | archive |
| D23 settleable debt | Round 51 | accepted as **negative result; not merged** (A15 `merge nothing`) | archive |
| D27 benchmark/test runtime | Round 52 | accepted; merged `8610093` — one-row bench 5.2 s, re-stamp 8.8 min, 0 diffs | archive |
| cleanup-D27 | cleanup Round 53 | accepted; merged `ce06d95` — docs-only, benchmark-neutral | archive |
| D28 CI green + notification hygiene | Round 54 | accepted; merged `96f0d29` — CI 9/10 (Windows `expand` test) | archive |
| cleanup-D28 | cleanup Round 55 | accepted; merged `753f61a` — docs-only, benchmark-neutral | archive |
| D29 CI Windows green + gate-watch hardening | Round 56 | accepted; merged `da80ce7` — A7 verified run `50518359301` 10/10 | archive |
| cleanup-D29 | cleanup Round 57 | accepted; merged `71d6ef2` — docs-only, benchmark-neutral | archive |
| D31 Docker socket without the TCP relay | Round 58 | accepted; merged `05e2ed8` — A8 RED run `50521434284` 9/10 (Windows `test-workflow.sh`) | archive |
| cleanup-D31 | cleanup Round 59 | accepted; merged `a2e1f02` — docs-only, benchmark-neutral | archive |
| D32 D31 A8 remediation | Rounds 60–61 | accepted; merged `fd5535e` — socket assertions + TD-025; A6 RED again (run `50524046958` 9/10, Windows step 8) | archive |
| cleanup-D32 | cleanup Round 62 | accepted; merged `fae4efb` — docs-only (TD-024/TD-025 done), benchmark-neutral | archive |
| D33 workflow ergonomics + Windows `test-workflow.sh` fix | Rounds 63/64/65 | accepted; merged `f5dbe87` — conductor sync, scope delta, cleanup naming, offline caches, README owner, riders; **A9 10/10 green** run `50527371115` (closes D32 A6) | archive |
| cleanup-D33 | cleanup Round 66 | accepted; merged `3461482` — docs-only (TD-028 done), benchmark-neutral | archive |
| D30 D23 agency capability (payment channel + settlement + handle parity) | Round 67 | accepted; merged `65791a0` — coin + `T10`/`T11`/`T12`, `i:`/`t:` handle parity, one prompt clause, mock re-stamp; **no claim the model pays**; pre-existing D25 generator-string test failure excluded | archive |
| cleanup-D30 | Round 68 | accepted; merged `182d207` — docs-only (TD-030 candidate), benchmark-neutral | archive |
| D34 System 2 reflection identity and honest commit | Round 69 | accepted; merged `749f5ee` — S2 identity (`:s2:`) + lease split, replay not counted as committed, digest S2-independent, mock re-stamp 0 behavioural diff | archive |
| cleanup-D34 | Round 70 | accepted; merged `9d1067c` — docs-only (TD-031 candidate), benchmark-neutral | archive |
| D41 decision-contract robustness | Round 71 | accepted; merged `e3b646e` — alias rename, unambiguous type inference, wrapper unwrap, `tone` coercion, `E_VERB_UNSUPPORTED` guard, provider pair `B_d41_base`/`B_d41`; **no rate-reduction claim** (sample emitted none of the three classes) | archive |
| cleanup-D41 | Round 72 | accepted; merged `06bdf2e` — docs-only (TD-032/TD-033 candidates), benchmark-neutral | archive |
| D36 knowledge isolation and tick correctness | Round 73 | accepted; merged `6832a01` — fail-closed renderer, belief provenance, `LOCATION` scope, S2 ACL parity, fail-closed signal read, real activation state + stimulus to prompt | archive |
| cleanup-D36 | Round 74 | accepted; merged `a02cc5c` — docs-only (TD-034/TD-035/TD-036 candidates), benchmark-neutral | archive |
| D35 subjective memory (belief writes + witness-scoped speech) | Round 75 | accepted; merged `cf39936` — `memory_proposals` → `KNOWS_ABOUT` write, graph-key evidence ids, `PARTICIPATED_IN` witnesses + tightened Event gate, `assert_fact` typed refusal | archive |
| cleanup-D35 | Round 76 | accepted; merged `df286de` — docs-only (TD-037 candidate, TD-030/TD-033 refreshed), benchmark-neutral | archive |
| D38 relationship dynamics + S2 long-term memory | Round 77 | accepted; merged `ff357ee` — per-kind S2 dispatch (no collapse), `RELATIONSHIP_DELTA` → `change_relation` with target/delta guards, explicit refusals, `T8` hardening, outgoing `trust=`/`aff=` in the prompt, S1 never writes `KNOWS` | archive |
| cleanup-D38 | Round 78 | accepted; merged `7c1308e` — docs-only (TD-038/TD-039/TD-040 candidates; TD-031/TD-034/TD-036 refreshed), benchmark-neutral | archive |
| D39 character (traits in context + deterministic mood/energy dynamics) | Round 79 | accepted; merged `692998b` — `traits=` in the AGENT line, pure `character_tick` model, `T14_character_tick.cypher` under version guard, per-tick gatekeeper update for all agents, `mood_delta` live in activation | archive |
| cleanup-D39 | Round 80 | accepted; merged `27da65e` — docs-only (TD-041/TD-042 candidates; TD-005/TD-035 refreshed), benchmark-neutral | archive |
| D37 product-CLI parity, batching, gen-world, bench honesty, D25 label, query parity | Round 81 | accepted; merged `9ba5de9` — `--batch-size` wired, `scale` scenario, loadable `gen-world`, computed `consistency_ok`, D25 generator label fixed (unit suite fully green), CLI smoke tests, no inline Cypher in repository/writer | archive |
| cleanup-D37 | Round 82 | accepted; merged `6605b8a` — docs-only (TD-043/TD-044 candidates; TD-017 done), benchmark-neutral | archive |
| D43 `memory_proposals` refusals turn-fatal | Round 83 | accepted; merged `6c1faee` — drop+record invalid proposals, truthful `predicate` schema, digest-neutral drop telemetry, commit-rejection report, provider pair (base 4 degraded/18 multi → treatment 0/4) | archive |
| cleanup-D43 | Round 84 | accepted; merged `853b878` — docs-only (TD-011 done, TD-045/TD-046 candidates), benchmark-neutral | archive |
| D44 day clock + deterministic daily plans (autonomy roadmap #1, promotes D1) | Round 85 | accepted; merged `15a9653` — `DZIEN` line, deterministic 0–1 daily plan, `T15_create_task` write, day-boundary planner; provider pair: turns 25→32, degraded 6→1, tasks begun 2→9, completed 2→4 | this file |
| cleanup-D44 | — | open (cleanup gate) | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

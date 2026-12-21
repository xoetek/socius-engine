# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 merged; D47 active (owner pass 2026-12-20).** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** merged `d4838f3` (Round 90 PASS, docs-only, benchmark-neutral; TD-050/TD-051/TD-052 candidates); **D47** (narrator-authored plans + D11/D15 riders + CI cost-hygiene rider) merged `4b95ba7` (Round 91 PASS, audited `3e48d3d`, branch tip `3e48d3d`); **cleanup-D47** is the active cleanup gate; the autonomy roadmap continues D48 → D49 → D50 → D51 → D52. Autonomy roadmap so far: D44 ✅, D45 ✅, D46 ✅, D47 ✅ (plus cleanups). **Owner direction 2026-12-21:** an **integration roadmap** (external engines, embedding vectors, dual-mode drivers) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Integration roadmap" — ordered gates D53 → D54 → D55 → D56 → D57 → D58 → D59 → D60, **executed after the autonomy roadmap**; nothing in it is authorized until the architect promotes each gate into this file. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

**Owner standing delegation (2026-12-19):** the owner granted the architect standing permission to close the remaining slide-truth roadmap gates (D35 → D38 → D39 → D37, plus each gate's cleanup) autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option. **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL that needs a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded roadmap, a new owner decision not covered by the recorded recommended options, or a missing-evidence situation.

**Owner direction (2026-12-20, recorded — not started):** the **action-channel split** (world-state typed effects vs shared-observation improv events vs private beliefs vs engine-internal state) and two new roadmap gates — **D51** (improvised acts + declarative task conditions) and **D52** (affordances + intent resolution) — are recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" (with the routing rule and open questions). Nothing is authorized or started.

**Owner hold (2026-12-20): LIFTED 2026-12-20** — the owner gave the pass ("Ok, you may now continue") and the delegation below resumes for D47–D52.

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




---

Gate: D47
Worktree: .worktrees/chore-d47
Branch: chore/d47
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d47 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup-audit
ImplementerWrite: —
Merge commit: 4b95ba7
Closed: 2026-12-21 — D47 accepted and merged (Round 91 PASS); cleanup-D47 now open
Baseline: main `4b95ba7` (D47 merged; cleanup-D46 `d4838f3` merged; integration roadmap recorded 2026-12-21)

---


## D46 triage note (architect, 2026-12-20)

The implementer reported **BLOCKED** on one item only: `world/demo_v1.json` cannot receive its 4–6
`ambient_beats` entries because `world/` is in the implementer sandbox `denyWrite` and the gate header
did not declare it. This is a **policy** blocker, not an external one, so the policy is fixed here:
1. the gate header now declares `ImplementerWrite: benchmarks/results, world/demo_v1.json` (the
   sandbox generator and `check-role-scope.sh` both honour that header; same pattern as D23);
2. the D46 contract text had been archived by mistake in the D46-opening commit (the archive ran after
   the splice) — it is restored below verbatim; the implementer had implemented against the archived
   copy, which is byte-identical;
3. the implementer is re-run to add the beats to `world/demo_v1.json`, then **re-run the recorded
   provider pair** (the previous treatment arm showed 0 ambient events because the fixture had no
   beats) and rewrite `AUDIT_ANSWERS.md` to `READY_FOR_AUDIT`.

Nothing else in the contract changes.

---

# D47 (active) — Narrator-authored plans (autonomy roadmap #4), D11/D15 riders, CI cost hygiene

**Owner decision (2026-12-20):** owner pass given ("Ok, you may now continue"); autonomy roadmap #4,
promoting **D2** (narrator-generated daily plans) and **D12** (expanded narrator powers — the
`TASK_CREATION` half), with riders **D11** (determinism claim wording) and **D15** (S2 commit vs agent
turn contention), plus the **CI cost-hygiene rider** decided earlier. **Decisions (architect):**
- **N1 `TASK_CREATION` payload contract.** `System2Proposal(kind="TASK_CREATION")` carries in
  `payload` (`decision.py:396-411`, already capped at 16 keys): `{"title": str ≤ 80, "assignee":
  agent_key, "priority": int 0..10, "due_tick": int}`; a per-kind validator beside the
  `RELATIONSHIP_DELTA` helpers (`synthesizer.py:348-386`) enforces: `title` non-empty ≤ 80;
  `assignee` is an **Agent in the S2 snapshot** (`ctx.nodes`), else `E_REF_UNKNOWN_AGENT`;
  `priority` 0..10; `tick < due_tick <= tick + ticks_per_day` (bounded horizon); **`created_by`
  is always `"narrator"`** (never inherits the `"planner"` default, `writer.py:372-377`). Mapped to
  `ValidatedAction(kind="create_task", params={task_key, assignee, title, priority, due_tick,
  created_by: "narrator", source: "system"})`; task key **`narrator:<tick>:<assignee>`**; reuses
  `T15_create_task.cypher` (no new template). **Cap:** at most **1 open narrator task per agent** in
  addition to the planner's 2; the cap is enforced in the S2 validator (counted from the agent's
  open tasks), so it cannot be bypassed; `graph/cypher/read/tasks.cypher` gains `created_by` so the
  planner and narrator caps are counted on the stored value, not just the `daily:` prefix.
- **N2 D15 rider — S2 commits at the tick barrier.** S2 inference/validation stay async
  (`maybe_spawn`, `synthesizer.py:155-175`), but the **commit** moves into the next tick's barrier:
  `TickEngine.run_tick` commits a staged S2 action **first**, before the day planner and the turn
  loop, with `strict_graph_version=False`; an unfinished/absent staged action is skipped and counted
  (`system2_skipped`). No S2 commit can interleave with an S1 turn's prepare→commit window or the
  planner's strict commit (D15 option 1, `BACKLOG.md` § D15). The integration test that pins post-hoc
  S2 commits (`tests/integration/test_d34_s2_reflection.py:192-249`) is rewritten to the barrier
  ordering — not deleted.
- **N3 D11 rider — the claim says what the tree does.** Wording pass (no code change): replace any
  "deterministic simulation/agents/same seed ⇒ same run" phrasing at the listed sites with the
  contract's language (orchestrator deterministic given state + events + seed; agents sampled; a run
  is reproducible from its recorded decision log; byte-identity only in the replay/mock profile):
  `README.md:3,16`, `docs/thesis/ch3.md:19,63`, `docs/thesis/ch5.md:31`,
  `docs/engineering/architecture/part2-orchestrator.md:267,593`, `part4-sim-eval.md:160`,
  `part3-inference-ft.md:418,517`, `src/socius_engine/__init__.py:1` docstring. The
  `docs/thesis/*.pages`/DOCX is regenerated by the architect in housekeeping if the wording lands
  there (implementer edits only the `.md`, never the DOCX).
- **N4 CI cost-hygiene rider.** `.github/workflows/ci.yml`: trigger **`workflow_dispatch` only**
  (drop `push` and `pull_request`), add a workflow-level `concurrency` group with
  `cancel-in-progress: true`, keep the 3-OS `workflow-scripts` matrix on dispatch runs. `WORKFLOW.md`
  records the new rule: **the architect dispatches one `ci.yml` run on `main` per gate merge** and
  records the run id + job count in the merge record. Rationale: 29 consecutive push runs were
  refused unstarted on Actions billing while every docs push cost a 10-job email; per-push CI
  returns only behind a `paths` filter if it is ever wanted again.
- **N5 evidence.** Recorded provider pair **with S2 on** (`ab_external.py --arm B_d47_base|B_d47
  --ticks 80 --seed 42 --s2 --capture-rejections`): base = branch base `f063a15`, treatment =
  implementation commit, both `dirty=false`; report turns / degraded / multi-attempt /
  `system2_calls|committed|rejected` / narrator `create_task` tasks created / `E_STALE_SNAPSHOT`
  count (target: zero S2-vs-turn staleness in the treatment), single-seed caveat.
- **N6 `GLOBAL_EVENT` stays refused** (typed `E_UNSUPPORTED_KIND`); the `S2_CONTRACT_HINT` drops it
  from the advertised kinds (it currently lies, `synthesizer.py:45`) — `tests/unit/test_rejection_diagnostics.py:256-272`
  is updated deliberately.

## Where this gate starts (read from the tree 2026-12-20, `main` @ `f063a15`, survey in [`SRC_SURVEY.md`](SRC_SURVEY.md))

- S2 path: `orchestrator/synthesizer.py` — `S2_CONTRACT_HINT` (`:42-50`, advertises four kinds),
  `_FORBIDDEN_KINDS` (`:53-63`), `validate_system2_proposal` (`:77-100`), `validated_actions_for`
  (`:388-421`: `REFLECTION → reflect`, `RELATIONSHIP_DELTA → change_relation`, **`TASK_CREATION` /
  `GLOBAL_EVENT` → `E_UNSUPPORTED_KIND` at `:402-403`**), `MemorySynthesizer.run` (`:184-286`,
  snapshot `:190-196`, `strict_graph_version=False` commit `:258-260`).
- D44 planner + `create_task`: `domain/day_clock.py` (`plan_daily_task` `:180-244`,
  `is_open_planner_task` `:247-261`), `graph/cypher/write/T15_create_task.cypher`,
  `writer.py:47,336-420` (`_create_task_params`; `created_by` defaults to `"planner"` at `:372-377`;
  `create_task` is not version/lease guarded), `tick_engine.py:740-836` `_daily_plans`
  (`strict_graph_version=True`, `planner`/`planner-worker`, day boundary `:275-276`).
- `tasks.cypher:4` returns `{key, title, status, priority, due_tick, assignee}` — **no `created_by`**.
- D15: tick order `tick_engine.py:272-386` — turns `:320-323`, `seal_tick` `:340`, dispatch `:345`,
  `maybe_spawn` `:386` (S2 reflects `agents[0]` only); first commit in a tick is strict
  (`writer.py:140-148`), S2/character/ambient use `False`, planner uses `True`.
- Recorded D15 evidence: `ab-armB-s2-final/summary.json:92-116` (`E_STALE_SNAPSHOT: 3`, `turns 20`,
  `degraded 5`; `metrics.errors` omits the stale count — fix the aggregation in T5).
- D11 claim sites: `README.md:3,16`, `docs/thesis/ch3.md:19,63`, `docs/thesis/ch5.md:31`,
  `docs/engineering/architecture/part2-orchestrator.md:267,593`, `part4-sim-eval.md:160`,
  `part3-inference-ft.md:418,517`, `src/socius_engine/__init__.py:1`.
- CI: `.github/workflows/ci.yml:3-6` (`push` main + `pull_request`), no workflow-level
  `concurrency:` (the `concurrency` at `:53` is a job name), `workflow-scripts` matrix `:66-70`.
- Tests that pin the current refusals: `tests/unit/test_d38_s2.py:127-131,356-357,458-479`,
  `tests/integration/test_d38_relationships.py:285-320`,
  `tests/unit/test_rejection_diagnostics.py:250-289`, `tests/integration/test_d34_s2_reflection.py:192-249`.

## D47-T1. `TASK_CREATION` becomes a real narrator plan (N1, N6)

- Per-kind validator + `create_task` mapping as specified in N1; `title`/`assignee`/`priority`/
  `due_tick` validated with typed refusals (`E_REF_UNKNOWN_AGENT`, `E_SCHEMA_MISSING_FIELD`,
  `E_SCHEMA_TYPE`); `created_by` always `"narrator"`; key `narrator:<tick>:<assignee>`.
- Cap: ≥1 open `created_by == "narrator"` task for the assignee → typed refusal (counted). Extend
  `tasks.cypher` + `is_open_planner_task` so both caps use the stored `created_by`.
- `S2_CONTRACT_HINT` advertises `REFLECTION|RELATIONSHIP_DELTA|TASK_CREATION` only; `GLOBAL_EVENT`
  stays refused typed.
- Tests: valid `TASK_CREATION` → `create_task` action with the exact params; all refusal cases;
  cap respected; planner cap unaffected by narrator tasks; real-Neo4j integration: the task exists
  with `ASSIGNED_TO`, `created_by='narrator'`, no Event/Fact.

## D47-T2. S2 commits at the tick barrier (N2, D15)

- Stage the validated S2 action (proposal → actions → decision identity) in `MemorySynthesizer`;
  `TickEngine.run_tick` commits the staged action **first** in the next tick (before the day planner
  and the turn loop), `strict_graph_version=False`, namespace `s2`/lease `s2-worker` unchanged; an
  un-staged tick skips and counts; failure recorded, never aborts the tick.
- Rewrite `tests/integration/test_d34_s2_reflection.py:192-249` to the barrier order; add: an S1
  turn after an S2 commit in the same tick keeps its strict version guard green; no S2 commit
  interleaves with a turn's prepare→commit window; `system2_*` counters still digest-excluded and the
  reflection Event is committed once (replay-safe).
- Planner strict commit no longer loses a race to a trailing S2 commit (regression test).

## D47-T3. D11 wording pass (N3)

- Edit the claim sites listed in N3 to the contract's language; no behaviour change; a doc test or
  grep-pin (optional) that the retired "deterministic simulation"/"same seed ⇒ same run" phrasing is
  gone from those files.

## D47-T4. CI cost-hygiene rider (N4)

- `.github/workflows/ci.yml`: `on: workflow_dispatch` only; workflow-level
  `concurrency: {group: ci-${{ github.ref }}, cancel-in-progress: true}`; jobs unchanged otherwise.
- `docs/engineering/WORKFLOW.md`: post-merge CI rule (architect dispatches one run per gate merge
  and records run id + job count); `make audit` stays the local gate.

## D47-T5. Evidence and regression (N5)

- Fix the summary error aggregation so `E_STALE_SNAPSHOT`/degraded codes appear in `metrics.errors`
  (D15 caveat) — `benchmarks/harness/ab_external.py` if needed (note: harness edits are normally out
  of scope; for this gate `ab_external.py` **is** allowed if the fix is one small aggregation).
- ruff/format/`mypy --strict` clean; unit/contract/e2e green (`913 passed` before this gate);
  integration/concurrency green against real Neo4j 5.26 (134+); `make audit` 0 fail; mock summaries
  re-stamped only if prompt content moved (state it).
- **Recorded provider pair with `--s2`**: `ab-armB-d47-base` (`f063a15`) and `ab-armB-d47`
  (implementation commit), 80 ticks, seed 42, `deepseek-flash`, `--capture-rejections`, both
  `dirty=false`; report turns/degraded/multi, `system2_calls|committed|rejected`, narrator tasks
  created, `E_STALE_SNAPSHOT` count, single-seed caveat.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** T1 payload validation + mapping
(params, `created_by='narrator'`, key, refusals); **A2** T1 cap (narrator ≤1 open, planner ≤2
unaffected) + `tasks.cypher` `created_by`; **A3** T1 integration (task node, `ASSIGNED_TO`, no
Event/Fact) + `S2_CONTRACT_HINT` now truthful; **A4** T2 barrier commit (order, skip accounting,
rewritten test, no interleaving, planner race gone); **A5** T3 wording sites (before/after); **A6**
T4 CI file + WORKFLOW note; **A7** provider pair numbers + caveat + `metrics.errors` fix; **A8** no
regression (lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit`); **A9** scope
boundary (only `orchestrator/{synthesizer,tick_engine}.py`, `domain/{decision,errors,ontology?}.py`,
`graph/cypher/read/tasks.cypher`, `graph/repository.py` if the read signature changes,
`benchmarks/harness/ab_external.py` (aggregation only), `.github/workflows/ci.yml`,
`docs/engineering/WORKFLOW.md`, `docs/engineering/architecture/*.md`, `docs/thesis/*.md`, `README.md`
(non-milestone-row wording), `src/socius_engine/__init__.py`, `tests/**`,
`benchmarks/results` re-stamp, `benchmarks/results/external/ab-armB-d47*/summary.json`,
`docs/engineering/AUDIT_ANSWERS.md`; no `automation/**`, `TASKS.md`, `BACKLOG.md` edit); plus A10
determinism (S2 turn identity, digest exclusion, replay).

## D47-R1 triage — BLOCKED resolved by architect (2026-12-21)

The implementer's R1 handoff (`088ae2e`, `AUDIT_ANSWERS.md` status BLOCKED) is clean on code:
A1–A4, A6, A8, A10 PASS (unit/contract/e2e `963 passed`, integration/concurrency `138 passed`,
ruff/format/mypy clean, mock re-stamp `16c7277`, `make audit` 0 fail). Two blockers, both resolved
here — **nothing waived, no gate check weakened**:

- **B1 (policy) — N3 wording sites in `README.md` and `docs/thesis/**`.** Both files are outside the
  implementer sandbox (`.pi/local-sandbox.json` role policy + `check-role-scope.sh:96,98`: the
  implementer never edits `README.md`, and `docs/thesis` belongs to the architect write surface).
  **Resolution:** the architect applies the exact three-file wording patch from `AUDIT_ANSWERS.md`
  (README.md:3,16; `docs/thesis/ch3.md`:19,63; `docs/thesis/ch5.md`:31), rebuilds the DOCX with
  `tools/pages_to_docx.py`, and commits it on `main`. **N3 split stands:** implementer =
  architecture parts 2/3/4 + `src/socius_engine/__init__.py` (done in `6c26b11`); architect =
  `README.md` + `docs/thesis/*.md` + DOCX. The DOCX is regenerated, never hand-edited.
- **B2 (external/environment) — recorded `--s2` provider pair.** Both role-sandbox base attempts
  aborted mid-stream with `ssl.SSLError: [SSL] record layer failure` (proxy TLS flakiness, not a
  code or harness failure; the harness trace showed 68 and 54 ticks). **Resolution:** the architect
  runs the pair from outside the role sandbox (same harness, same params, clean checkouts):
  `B_d47_base` at `f063a15` and `B_d47` at the gate tip, 80 ticks, seed 42, `--s2`,
  `--capture-rejections`; summaries committed under `benchmarks/results/external/ab-armB-d47*`
  (`ImplementerWrite: benchmarks/results` already covers them). Numbers recorded below in the
  triage note when the runs finish; single-seed caveat applies.

**What the implementer does on the re-run:** verify the architect-applied sites against A5 (the
concatenated N3 grep pin still passes), cite the committed provider summaries in A7 with the
numbers + caveat, re-run the fast suites if anything moved, and rewrite `AUDIT_ANSWERS.md` to
`READY_FOR_AUDIT` with A1–A10 referencing the architect commits. **A7 is satisfied only by the
committed `ab-armB-d47-base` and `ab-armB-d47` summary files** — a BLOCKED or partial pair is not.
**A9 scope** now also includes the architect-applied `README.md`, `docs/thesis/ch3.md`,
`docs/thesis/ch5.md` and the rebuilt `docs/thesis/praca inzynierska Marcin Nisio.docx` (architect
commits on `main`, merged into the branch by the conductor).

## Out of scope

- **D48** typed effects/gold, **D49** movement realism, **D50** evaluation/dialogue quality,
  **D51** improvised acts/conditions, **D52** affordances/intent; `GLOBAL_EVENT` writes; narrator
  `RELATIONSHIP_DELTA` changes (D38 behaviour stays); S2 reflecting other agents than `agents[0]`;
  planner algorithm changes (D44 intact); `System2Reflection`/`TaskProposal` removal (dead-candidate,
  cleaner).

## Definition of done

A1–A10 hold; S2 `TASK_CREATION` produces a real capped narrator plan task through the gatekeeper at
the tick barrier; no S2 commit can interleave with an S1 turn or the planner; the claim wording says
what the tree does; CI runs on demand with concurrency; the recorded `--s2` provider pair and the
re-stamp (if any) show the effect; `make audit` 0 fail; the auditor's PASS is the only thing that
closes D47.

---

## D47 acceptance and merge record (architect, Round 91)

**Auditor verdict.** `AUDIT_REPORT.md` Round 91 (`Gate: D47`), audited commit
`d334426fb044ae0fcc92c93ee98e881f405f59c3`, branch tip `3e48d3dc926a716287f3fde240b43f546535b8e2`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`.

**What shipped.** Narrator-authored plans (autonomy roadmap #4; promotes D2/D12; riders D11/D15 and the
CI cost-hygiene rider):
- **T1 `TASK_CREATION` is a real narrator plan** — `synthesizer.py:50-61,510-566` validates the payload
  (`title`/`assignee`/`priority`/`due_tick`, horizon `tick < due_tick <= tick + 20`, agent membership)
  and maps it to `create_task` with key `narrator:<tick>:<assignee>`, `created_by="narrator"`,
  `source="system"`; `NARRATOR_MAX_OPEN=1` cap via stored `created_by` (`day_clock.py:48-49,258-282`,
  `tasks.cypher:4`), new typed `E_TASK_CAP_EXCEEDED`, `GLOBAL_EVENT` still refused.
- **T2 S2 commits at the tick barrier** — `synthesizer.py:118-125,215-307,337-403` stages only;
  `tick_engine.py:223-233,430-445` commits the S2 barrier before OBSERVE/planner/turns; skips counted in
  `system2_skipped`; replay idempotency and digest independence preserved.
- **T3 D11 wording** — every N3 claim site (README `:3-7,18-22`, thesis `ch3.md:19,63`, `ch5.md:31`,
  architecture parts 2/3/4, `src/socius_engine/__init__.py:1-5`) states the orchestrator-determinism
  contract; DOCX rebuilt by the architect on `main` at `3591f08`.
- **T4 CI cost hygiene** — `.github/workflows/ci.yml:3-8` `workflow_dispatch` only + concurrency group
  with cancel-in-progress; jobs/matrix unchanged; `WORKFLOW.md:429-439` records the on-demand rule.
- **T5 metrics aggregation + recorded `--s2` pair** — `ab_external.py:127-140` merges
  `degraded_reasons` into `metrics.errors`; both summaries tracked.

**Recorded provider pair (`--s2`, 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`, `dirty=false`).**
`ab-armB-d47-base` (`f063a15`) vs `ab-armB-d47` (`768ae64`, code identical to `6c26b11`):
turns 65 → **75**, degraded 5 → **2**, multi-attempt 26 → 19, attempts 97 → 97, transport failures
4 → **0**, tick mean 11.7 s → **7.2 s**, TTFT p50 2943 → 3002 ms, p95 6156 → 4739 ms; S2 rejected 8 in
both, **committed 0 in both** (`E_EVIDENCE_UNRESOLVED` 6, `E_REF_UNKNOWN_AGENT` 2 on treatment) — the
sample therefore did not exercise a successful narrator `TASK_CREATION`; that path is covered by the
deterministic tests. Single seed, single provider, one sample; stated as a caveat, not a claim.

**Auditor's non-blocking notes (A9).** `TASKS.md` A9's path enumeration omitted
`domain/day_clock.py` even though T1 requires editing its helper; a quoted worked-example prompt
fragment `deterministycznej symulacji` survives at `part3-inference-ft.md:300`, outside the N3 site
list. Neither affects behaviour, scope or the definition of done; no remediation requested.

**Checks (auditor round).** `make audit` `0 fail, 0 warn, 8 info`; lint clean (`214 files formatted`);
`mypy --strict` clean (50 files); unit/contract/e2e **963 passed**; integration/concurrency
**138 passed** on real Neo4j 5.26; mock stamp `6c26b11` valid.

**Human approval.** `approvals.mjs merge-approve` record `M-mxxmhu6t-56c3`, `--by human`, note
“explicit human approval in chat 2026-12-21 ('Then merge D47'); autonomy roadmap standing delegation
2026-12-20”, bound to `feature/d47-narrator-plans@3e48d3dc926a716287f3fde240b43f546535b8e2`;
`merge-gate.sh --require-human-approval` → `OK`.

**Merge record (no post-merge audit).** Merge commit `4b95ba731d17b834f69f4b61edbf14f58b574b9c`
(`--no-ff` of `feature/d47-narrator-plans` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d47-narrator-plans^{tree}
778f718d9a8372dcaea82fd19178e7623975650b  (merge tree == branch tree)
778f718d9a8372dcaea82fd19178e7623975650b
$ git diff --name-only d334426..4b95ba7
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | grep d47
benchmarks/results/external/ab-armB-d47-base/summary.json
benchmarks/results/external/ab-armB-d47/summary.json
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `3591f08..4b95ba7`.

**Post-merge.** `.worktrees/d47-narrator-plans` removed; branch `feature/d47-narrator-plans` deleted;
`.worktrees/chore-d47` (branch `chore/d47`) created; **cleanup-D47 opened**. **Owner direction
2026-12-21:** the **integration roadmap** (external engines / embedding vectors / dual-mode drivers,
D53–D60) is recorded in `BACKLOG.md` § “Integration roadmap”, to be executed **after** the autonomy
roadmap; nothing in it is promoted here. The autonomy roadmap continues with **D48** (not authorized
until promoted).

---

## Gate history index

Full text (D46/cleanup-D46, D45/cleanup-D45, D44/cleanup-D44, D43/cleanup-D43, D37/cleanup-D37, D39/cleanup-D39, D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D44 day clock + deterministic daily plans (autonomy roadmap #1, promotes D1) | Round 85 | accepted; merged `15a9653` — `DZIEN` line, deterministic 0–1 daily plan, `T15_create_task` write, day-boundary planner; provider pair: turns 25→32, degraded 6→1, tasks begun 2→9, completed 2→4 | archive |
| cleanup-D44 | Round 86 | accepted; merged `9231a06` — docs-only (TD-047/TD-048 candidates), benchmark-neutral | archive |
| D45 needs drive behaviour (autonomy roadmap #2) | Round 87 | accepted; merged `742cd2f` — `social`/`purpose` needs (pure model, `T14` write, AGENT render, `"needs"` activation signal); provider pair: turns 26→28, degraded 1→0, speech 11→13, completions 3→2 | archive |
| cleanup-D45 | Round 88 | accepted; merged `4c81fdf` — docs-only (TD-049 candidate), benchmark-neutral | archive |
| D46 stimulus loop + ambient world (autonomy roadmap #3, promotes D36-a/D14) | Round 89 | accepted; merged `f992262` — committed `SPEAK_TO` stimulates target+witnesses next tick (`event_participants.cypher`), deterministic ambient beats (`EventKind.AMBIENT`, `T16_ambient_beat.cypher`, location-visible, no wake); provider pair turns 33→60, `SPEAK_TO` 13→22, degraded 5→4 | archive |
| cleanup-D46 | Round 90 | accepted; merged `d4838f3` — docs-only (TD-050/TD-051/TD-052 candidates), benchmark-neutral | archive |
| D47 narrator-authored plans + D11/D15 riders + CI cost-hygiene rider | Round 91 | accepted; merged `4b95ba7` — narrator `TASK_CREATION` validated + capped (`created_by`), S2 commits at the tick barrier, D11 wording at all N3 sites, CI `workflow_dispatch` + concurrency, `errors` aggregation fix; provider pair turns 65→75, degraded 5→2, S2 committed 0 in sample (caveat) | this file (pending housekeeping) |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

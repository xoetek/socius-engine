# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 open.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** is the open cleanup gate; the autonomy roadmap continues D46 → D47 → D48 → D49 → D50. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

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




---

Gate: D45
Worktree: .worktrees/chore-d45
Branch: chore/d45
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d45 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
Merge commit: 742cd2f
Closed: 2026-12-20 — D45 accepted and merged (Round 87 PASS); cleanup-D45 now open
ImplementerWrite: —
Baseline: main `742cd2f` (D45 merged; cleanup-D44 `9231a06` merged; autonomy roadmap `8053018`)

---

# D45 (active) — Needs drive behaviour (autonomy roadmap #2)

**Owner decision (2026-12-20):** autonomy roadmap #2 (`BACKLOG.md` § "Autonomy roadmap"), under the
standing delegation. **Decisions (architect, recorded explicitly):**
- **N1 needs model (exact).** Two new needs on the Agent node, both satisfaction ∈ `[0, 1]`, missing
  value defaults to **0.5**: `social` and `purpose`. Per tick, per agent (pure function, same shape as
  D39 `character_tick`):
  - `social' = clamp01(social − 0.03 + 0.20 · [agent participated in a committed SPEAK_TO this tick, as
    speaker or named target — at most once per tick])`;
  - `purpose' = clamp01(purpose − 0.02 + 0.30 · [agent committed COMPLETE_TASK this tick] + 0.15 ·
    [agent committed BEGIN_TASK this tick])`;
  - `energy` and `mood` keep the D39 rules unchanged; everything rounded to 4 dp.
- **N2 storage.** Extend `graph/cypher/write/T14_character_tick.cypher` to write `a.social = $social`
  and `a.purpose = $purpose` alongside mood/energy/mood_delta (missing values `coalesce(..., 0.5)`); the
  `_params` hook validates both as finite numbers in `[0, 1]` with a typed `TurnRejected`. One
  character action per agent per tick — no new template, no new action kind.
- **N3 rendering.** `ContextBuilder._agent_line` appends `social=<v>|purpose=<v>` (2 dp, fixed order,
  only when the prop is present) after the existing `mood`/`energy`/`gold`/`traits` fields; a slice
  without the props renders exactly as before.
- **N4 activation.** `graph/cypher/read/activation_signals.cypher` returns
  `coalesce(a.social, 0.5) AS social, coalesce(a.purpose, 0.5) AS purpose`; `AgentSignals` gains
  `social`/`purpose` (default 0.5); `ActivationScheduler._score` adds
  `need_pressure = clamp01(max((0.3 − social)/0.3, (0.3 − purpose)/0.3, 0))`, contribution
  `NEED_WEIGHT (1.0) × need_pressure`, reason `"needs"` when that contribution ≥ **0.1** (the mood
  gate style). All existing weights, gates and `DEFAULT_THRESHOLD = 1.0` stay unchanged — a fully
  deprived need (0.0) reaches the threshold alone; partial deficits combine with recency/other signals.
- **N5 determinism.** No RNG, no wall clock; repo-backed determinism test updated to include the new
  props and activation reasons; digest unchanged.
- **N6 evidence.** Prompt content changes (`social=`/`purpose=` in the AGENT line) → mock summaries
  re-stamped (`dirty=False`, diff shown) **and a fresh recorded provider pair** (base = branch base
  commit, treatment = implementation commit, 80 ticks, seed 42, `deepseek-flash`, clean tree) with the
  single-seed caveat: report turns, degraded, multi-attempt, non-`WAIT` turns, `"needs"` reasons.
- **N7 `D35-a` stays parked** (no `FEELS_ABOUT`/`OWNS`/`WITNESSED`/`AT_LOCATION` edge work here).

## Where this gate starts (read from the tree 2026-12-20, `main` @ `9231a06`)

- D39 character model: `domain/character.py:30-60` `character_tick(mood, energy, *, was_active,
  spoke_target_of_agent, completed_task_by_agent) -> (mood', energy', mood_delta)`; constants above it
  (`_ACTIVE_ENERGY_DECAY = 0.02`, `_RESTING_ENERGY_GAIN = 0.04`, `_MOOD_DRIFT = 0.05`,
  `_EVENT_MOOD_BONUS = 0.15`, clamps, `_round4`).
- Storage: `graph/cypher/write/T14_character_tick.cypher:1-11` (version-guarded, `a.mood`, `a.energy`,
  `a.mood_delta`, `a.updated_tick`), `graph/writer.py` `_params` validation for `character_tick`,
  `orchestrator/tick_engine.py` per-tick character commit (`char`/`char-worker`, all agents, replay
  idempotent).
- Rendering: `orchestrator/context_builder.py` `_agent_line` (mood/energy/gold/traits, D39);
  allowlist/budget tests in `tests/unit/test_context_builder.py`.
- Activation: `graph/cypher/read/activation_signals.cypher` (`mood_delta`, `task_due_in`,
  `co_located`, think clock), `orchestrator/activation.py:22-28` `SIGNAL_WEIGHTS`
  (`mood_delta: 1.0`), `:197-234` `_score`, `:38` `AgentSignals`; `tick_engine.py` `_signals` mapping.
- D44 added `domain/day_clock.py` and the day-boundary planner — D45 does not change them.
- Tests to respect: `tests/unit/test_d39_character.py`, `test_d39_tick.py`, `test_d39_storage.py`,
  `tests/integration/test_d39_character.py`, `tests/unit/test_activation_signals.py`,
  `tests/unit/test_activation.py`, `tests/e2e/test_determinism.py`.

## D45-T1. Needs in the pure character model (N1)

- Extend (or add beside) `character_tick` to take `social`/`purpose` and the tick's action facts
  (`spoke_involved`, `began_task`, `completed_task`) and return `(mood', energy', mood_delta,
  social', purpose')`; keep the D39 arguments/outputs intact for existing callers/tests (add a new
  function or defaulted params — state which).
- Unit tests: decay per tick; +0.20 on `SPEAK_TO` participation (once per tick when both speaker and
  target); +0.30 `COMPLETE_TASK` / +0.15 `BEGIN_TASK`; clamps at 0/1; 4-dp rounding; energy/mood
  unchanged from D39.

## D45-T2. Storage through T14 (N2)

- `T14_character_tick.cypher` writes `a.social`/`a.purpose` (coalesce 0.5 when absent), same
  expected-version guard; `writer.py` `_params` validates both in `[0, 1]` (missing/None →
  `E_SCHEMA_MISSING_FIELD`, bad/non-finite/out-of-range → `E_SCHEMA_TYPE`, typed `TurnRejected`).
- Tests: unit validation cases; integration: one character turn writes the new props and bumps
  `version`; a slice/agent without the props defaults to 0.5; replay writes nothing.

## D45-T3. Needs rendered in the AGENT line (N3)

- `_agent_line` appends `social=<v>|purpose=<v>` (2 dp) when present, after `traits=`; absent → old
  line byte-identical; determinism/byte-identical re-render.
- Tests: D39/D44 context-builder fixtures updated for the new fields; a slice without props renders
  the old line; the S1 budget truncation test re-checked (core line grew).

## D45-T4. Needs drive activation (N4)

- `activation_signals.cypher` returns `social`/`purpose`; `AgentSignals`/`tick_engine._signals` map
  them; `_score` adds the `need_pressure` contribution and the `"needs"` reason; existing weights,
  gates and threshold untouched.
- Tests (`tests/unit/test_activation_signals.py` + new): satisfied needs contribute 0 (no `"needs"`
  reason); a deficit ≥ threshold on one need wakes the agent alone; partial deficits combine (e.g.
  need + recency); the `"needs"` reason appears; `activation_signals` integration read returns real
  values from the graph; existing mood/task_due/co-location tests stay green.

## D45-T5. Regression, re-stamp and recorded provider pair (N6)

- ruff/format/`mypy --strict` clean; unit/contract/e2e green (`815 passed` before this gate);
  integration/concurrency green against real Neo4j 5.26 (121+); `make audit` 0 fail; mock summaries
  re-stamped at the implementation commit (`dirty=False`, diff shown — the AGENT line grew); repo-backed
  determinism test green.
- **Recorded provider pair**: `ab-armB-d45-base` (branch base `9231a06`) and `ab-armB-d45`
  (implementation commit), 80 ticks, seed 42, `deepseek-flash`, `--capture-rejections`, both
  `dirty=false`; report turns / degraded / multi-attempt / non-`WAIT` turns / actions / completions vs
  the base arm and the `B_d44` reference, with the single-seed caveat.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A9**: **A1** T1 needs model rules/clamps/rounding +
energy/mood unchanged; **A2** T2 `T14` extension + `_params` typed validation + integration write;
**A3** T3 rendered `social=`/`purpose=` (present/absent, deterministic, budget test updated);
**A4** T4 activation signal + `need_pressure` scoring + `"needs"` reason + unchanged existing weights;
**A5** N7 (`D35-a` untouched) and no new template/kind; **A6** provider pair numbers + caveat;
**A7** no regression (lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit`);
**A8** scope boundary (only `domain/character.py`, `graph/cypher/{write/T14_character_tick,read/activation_signals}.cypher`,
`graph/writer.py`, `orchestrator/{context_builder,activation,tick_engine}.py`, `tests/**`,
`benchmarks/results` re-stamp, `benchmarks/results/external/ab-armB-d45*/summary.json`,
`docs/engineering/AUDIT_ANSWERS.md`; no `automation/**`, `world/**`, `benchmarks/harness/**`,
`TASKS.md`, `BACKLOG.md`, `README.md` edit); **A9** determinism (`tests/e2e/test_determinism.py` +
repo-backed determinism incl. the new props and reasons).

## Out of scope

- **D46** stimulus loop/ambient world, **D47** narrator plans, **D48** effects/economy, **D49** movement,
  **D50** evaluation; **D35-a** edge kinds; new agent action types; changing `DEFAULT_THRESHOLD` or any
  existing weight; `gold`; day-clock/planner behaviour from D44; `mood`/`energy` rule changes.

## Definition of done

A1–A9 hold; `social`/`purpose` evolve deterministically each tick (coalesce 0.5 default), are written
by the extended `T14` template under the version guard with typed validation, are rendered in the AGENT
line, and feed a live `"needs"` activation contribution that can wake a deprived agent without touching
existing signal weights; the recorded provider pair and mock re-stamp show the effect; `make audit`
0 fail; the auditor's PASS is the only thing that closes D45.

---

---

## D45 acceptance and merge record (architect, Round 87)

**Auditor verdict.** `AUDIT_REPORT.md` Round 87 (`Gate: D45`), audited commit
`08ff89287befdce6637d2a95e0a0a1970badf6a2`, branch tip `dc5aa0135ca131c30da61a05323f799b4c9bef2b`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on `982708b`; clean; `contains main=yes`.

**What shipped.** Needs drive behaviour (autonomy roadmap #2; decisions N1–N7):
- **T1 needs model (N1)** — `domain/character.py` extended: `social`/`purpose` ∈ `[0,1]` (default 0.5),
  `social' = clamp01(social − 0.03 + 0.20·[SPEAK_TO participation once])`,
  `purpose' = clamp01(purpose − 0.02 + 0.30·[COMPLETE_TASK] + 0.15·[BEGIN_TASK])`; D39 mood/energy rules
  unchanged; 4-dp rounding; pure, no RNG.
- **T2 storage (N2)** — `graph/cypher/write/T14_character_tick.cypher` writes `a.social`/`a.purpose`
  (coalesce 0.5) alongside mood/energy/mood_delta; `graph/writer.py` `_params` validates both ∈ `[0,1]`
  with typed `TurnRejected`; one character action per agent per tick, no new template/kind.
- **T3 rendering (N3)** — `orchestrator/context_builder.py` `_agent_line` appends
  `social=<v>|purpose=<v>` (2 dp) when present; absent → old line byte-identical.
- **T4 activation (N4)** — `activation_signals.cypher` returns social/purpose; `orchestrator/activation.py`
  adds `need_pressure = clamp01(max((0.3−social)/0.3, (0.3−purpose)/0.3, 0))`, weight 1.0, reason
  `"needs"` when contribution ≥ 0.1; existing weights/gates/threshold untouched.
- **T5 evidence (N6)** — mock summaries re-stamped and a recorded provider pair:
  base `ab-armB-d45-base` (`9231a06`) vs treatment `ab-armB-d45` (`d9ef0c8`), both `dirty=false`,
  80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`:

| | turns | degraded | multi-attempt | attempts | `SPEAK_TO` | `BEGIN_TASK` | `COMPLETE_TASK` | `WAIT` |
|---|---|---|---|---|---|---|---|---|
| base | 26 | 1 | 4 | 30 | 11 | 6 | 3 | 5 |
| **D45** | 28 | **0** | 4 | 32 | **13** | 5 | 2 | 7 |

  Honest read: more turns, more speech, zero degraded, multi-attempt unchanged — task completions did
  **not** rise (3→2); single seed, single provider, no distribution claim.

**N7** `D35-a` untouched. Gate numbers: unit/contract/e2e **`876 passed`**, integration/concurrency
**`127 passed`** on real Neo4j 5.26, ruff/format/`mypy --strict` clean, `make audit` `0 fail`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxvucayf-10cf` (`--gate D45`), approved by
**human** under the **standing owner delegation of 2026-12-20 (autonomy roadmap)**, bound to
`feature/d45-needs@dc5aa0135ca131c30da61a05323f799b4c9bef2b`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `742cd2f17d6f1b0e91d0e48bc848cd52b67e397e`
(`--no-ff` of `feature/d45-needs` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d45-needs^{tree}
bcbef31ba0b4fe77151486a7ebfa661b393cc076  (merge tree == branch tree)
bcbef31ba0b4fe77151486a7ebfa661b393cc076
$ git diff --name-only 08ff892 dc5aa01
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `982708b..742cd2f`. **Post-merge CI: BLOCKED on GitHub
Actions billing** — since 2026-12-19T23:30:55Z every run fails with 0 executed steps and the
annotation *"The job was not started because recent account payments have failed or your spending
limit needs to be increased"*; owner action needed; local clean-clone re-run of every CI job is green.

**Post-merge.** `.worktrees/d45-needs` removed; branch `feature/d45-needs` merged and deleted;
`.worktrees/chore-d45` (branch `chore/d45`) created; **cleanup-D45 opened**. Autonomy roadmap
continues with **D46** (stimulus loop + ambient world) after cleanup-D45. Housekeeping note: the
D45-opening commit `6bfe748` had corrupted `TASKS.md` (a heredoc leaked Python into the gate-history
area and dropped the index); repaired here by restoring the index from `9231a06` and cutting the junk.

---

## Gate history index

Full text (D44/cleanup-D44, D43/cleanup-D43, D37/cleanup-D37, D39/cleanup-D39, D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D45 needs drive behaviour (autonomy roadmap #2) | Round 87 | accepted; merged `742cd2f` — `social`/`purpose` needs (pure model, `T14` write, AGENT render, `"needs"` activation signal); provider pair: turns 26→28, degraded 1→0, speech 11→13, completions 3→2 | this file |
| cleanup-D45 | — | open (cleanup gate) | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

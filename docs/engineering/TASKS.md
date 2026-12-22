# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 merged; D47 active (owner pass 2026-12-20).** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** merged `d4838f3` (Round 90 PASS, docs-only, benchmark-neutral; TD-050/TD-051/TD-052 candidates); **D47** (narrator-authored plans + D11/D15 riders + CI cost-hygiene rider) merged `4b95ba7` (Round 91 PASS, audited `3e48d3d`, branch tip `3e48d3d`); **cleanup-D47** merged `b0fb8d5` (Round 93 PASS, docs-only, benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit, remediated by conductor sync + Round 93); **D48** (typed world effects — autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) merged `b61f5b0` (Round 94 PASS, audited `142f332`, branch tip `e072d48`); **cleanup-D48** merged `5115742` (Round 95 PASS, docs-only, benchmark-neutral; TD-055..TD-057 candidates); **D49** (movement realism — autonomy roadmap #6, promotes D5) merged `93a2338` (Round 96 PASS, audited `b4af883`, branch tip `e24f5de`); **cleanup-D49** merged `7cd1801` (Round 97 PASS, docs-only, benchmark-neutral; TD-058..TD-063 candidates); **D70** (provider-run efficiency — V1 prompt-diff classifier, V4 matrix workers, V5 budgets + degraded-rate reporting, V6 eligibility rule, V3 pre-run procedure, riders R-a/R-b) merged `450f920` (Round 99 PASS, audited `fefbb82`, branch tip `d1dca16`); **cleanup-D70** merged `3764132` (Round 100 PASS, docs-only, benchmark-neutral; TD-009 done, TD-064/TD-065 candidates); **D50** (living-simulation evaluation + dialogue quality — promotes D13/D22/D21-a; riders D17 + degradation target) merged `8c6950d` (Round 101 PASS, audited `686a110`, branch tip `c4fa97c`); **cleanup-D50** merged `84caeb5` (Round 103 PASS after Round 102 FAIL on an unapproved `src/` comment edit + stale audit quote, remediated; TD-066..TD-071 candidates); **D51** (improvised acts + declarative task conditions) merged `15078dc` (Round 104 PASS, audited `9a25311`, branch tip `3137bbe`); **cleanup-D51** merged `08ad95a` (Round 105 PASS, docs-only, benchmark-neutral; TD-055 done, TD-072..TD-075 candidates); **D52** (affordances + intent resolution) merged `735e0f0` (Round 106 PASS, audited `3b350e9`, branch tip `5891b80`); **cleanup-D52** merged `38a8930` (Round 107 PASS, docs-only, benchmark-neutral; TD-076..TD-079 candidates); **the autonomy roadmap is complete** (D44–D52 + D70, each with its cleanup); **D53** (embedding API and adapter loading — with riders P1-expanded packaging, P4-trimmed worker-only compose, P6a DB user split) merged `0869471` (Round 108 PASS, audited `b103bf3`, branch tip `ca6ba66`); **cleanup-D53** merged `f913a08` (Round 109 PASS, docs-only, benchmark-neutral; TD-080..TD-086 candidates); **D54** (recorded ingress, adapter failures, tick budget — with rider P3-slice conformance kit) merged `042891a` (Round 111 PASS after Round 110 FAIL remediated, audited `fac50f6`, branch tip `0562ada`); **cleanup-D54** merged `399b8ce` (Round 112 PASS, docs-only, benchmark-neutral; TD-087..TD-089 candidates); **D55** (interactive driver profile — host-paced ticks, latency probe, median/p95 tick metric, save/rewind) merged `aa9a805` (Round 113 PASS, audited `a4158f4`, branch tip `ce8b625`); **cleanup-D55** merged `61e5df9` (Round 117 PASS after Rounds 115/116 PARTIAL remediated, docs-only, benchmark-neutral; TD-090..TD-094 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D56** (societal scale mode: off-stage routine, society metrics, provider scale probe — integration roadmap #4, promotes D18 off-stage routine half, rider D17 scale half) merged `d02ff11` (Round 118 PASS, audited `11e034f`, branch tip `c3706ca`); **cleanup-D56** is the active cleanup gate; the **integration roadmap** continues D57 → D60. Roadmaps so far: D44 ✅, D45 ✅, D46 ✅, D47 ✅, D48 ✅, D49 ✅, D70 ✅, D50 ✅, D51 ✅, D52 ✅, D53 ✅, D54 ✅ (plus cleanups). **Owner direction 2026-12-21:** an **integration roadmap** (external engines, embedding vectors, dual-mode drivers) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Integration roadmap" — ordered gates D53 → D54 → D55 → D56 → D57 → D58 → D59 → D60, **executed after the autonomy roadmap**; nothing in it is authorized until the architect promotes each gate into this file. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

**Owner hold (2026-12-21): LIFTED 2026-12-21** — the owner gave the pass ("Alright, so I am going to sleep and you may start doing your job"); the standing delegation below resumes for **D70 → D50 → D51 → D52 → D53–D60 → D61–D64/D68/D69/D67** (plus each cleanup). Recorded while held (owner decision 2026-12-21, under the standing delegation): the D70 brief carries the V5 degraded-rate/per-reason reporting fields and **riders R-a** (in-turn regenerate on `REGENERATE`-class `Conflict` with a fresh snapshot + one capped retry) and **R-b** (rejection detail: guard/node/expected/actual); the degradation placement names D50 (ceiling on reducible reasons + multi-seed protocol — **no 10 % per-run threshold**: owner dropped that number 2026-12-21), D51 (unmet-condition visibility), D52 (affordances gate closure) and D62 (deep `conflicts` truth).

**Owner standing delegation (2026-12-19):** the owner granted the architect standing permission to close the remaining slide-truth roadmap gates (D35 → D38 → D39 → D37, plus each gate's cleanup) autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option. **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL that needs a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded roadmap, a new owner decision not covered by the recorded recommended options, or a missing-evidence situation.

**Owner direction (2026-12-20, recorded — not started):** the **action-channel split** (world-state typed effects vs shared-observation improv events vs private beliefs vs engine-internal state) and two new roadmap gates — **D51** (improvised acts + declarative task conditions) and **D52** (affordances + intent resolution) — are recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" (with the routing rule and open questions). Nothing is authorized or started.

**Owner hold (2026-12-20): LIFTED 2026-12-20** — the owner gave the pass ("Ok, you may now continue") and the delegation below resumes for D47–D52.

**Owner standing delegation — autonomy roadmap (2026-12-20):** the owner granted the architect the same standing permission for the **autonomy roadmap** (D44 → D45 → D46 → D47 → D48 → D49 → D50, plus each gate's cleanup): run the full cycle autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option recorded in `BACKLOG.md` § "Autonomy roadmap". **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL needing a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded autonomy roadmap, a new owner decision not covered by the recorded defaults, or a missing-evidence situation.

**Owner standing delegation — all roadmaps (2026-12-21):** the owner granted the architect standing
permission to run **all three recorded roadmaps** autonomously to completion — the remainder of the
**autonomy roadmap** (D49 → D50 → D51 → D52), the **integration roadmap** (D53 → D54 → D55 → D56 →
D57 → D58 → D59 → D60), and the **post-roadmap + maintainability queue** (D61 → D62 → D63 → D64 →
D68 → D69 → D67; D66 is a pointer), **plus each gate's cleanup**. For every gate: promote it into
this file with the architect's recommended option recorded in [`BACKLOG.md`](BACKLOG.md) (and for
D51/D52 answer the recorded open questions with the architect's recommended default, recorded
explicitly in the gate's decisions at promotion), run implementer → auditor → remediation via the
conductor, record the human merge approval citing this delegation, run
`merge-gate.sh --require-human-approval`, merge/push `main`, do the contract housekeeping, open the
cleanup worktree and the next gate. **Stop and wait for the owner** on anything unexpected: an
auditor FAIL/PARTIAL needing a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a
merge conflict, a new owner decision not covered by the recorded defaults, or missing evidence.
The three roadmaps execute strictly in order; nothing outside them is authorized.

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

Gate: D56
Worktree: .worktrees/chore-d56
Branch: chore/d56
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d56 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
ImplementerWrite: —
Merge commit: d02ff11
Closed: 2026-12-22 — D56 accepted and merged (Round 118 PASS); cleanup-D56 now open
Baseline: main `d02ff11` (D56 merged; cleanup-D55 `61e5df9` merged; D57 is the next gate after cleanup-D56; integration roadmap continues D57 → D60; post-roadmap queue D61–D64/D68/D69/D67 recorded in `BACKLOG.md` — not authorized)

---

---


---

# D56 (active) — Societal scale mode: off-stage routine + society metrics + provider scale probe (integration roadmap #4)

**Owner direction (2026-12-21):** the engine runs both as a **societal batch simulation** (large-scale
behaviour, the individual is a distribution sample) and as an **interactive host-driven simulation**
(a few visible agents are the product, the rest of the society ticks in the background) — two driver
profiles over the same kernel. **Promotes D18** (off-stage routine half, option 4) and carries the
**scale half of the D17 rider**. `main` baseline `61e5df9`.

**Decisions (architect, 2026-12-22 at promotion):**

- **D56-D1 — scale size.** The recorded provider-backed probe runs at **20 agents** (the BACKLOG
  recorded default); the mock scale harness stays at **200+ agents**. No provider run at 200+ is
  attempted or claimed in this gate.
- **D56-D2 — the off-stage routine is a deterministic engine pass, not a model call.** Deferred
  (non-active) agents get one bounded routine micro-action per tick from a **closed kind set**,
  chosen by `simulation/rng.py` (`derive_seed(session_seed, tick, agent_key)`); **no prompt or schema
  change**; **no second write of the D45 character state** (mood/energy/social/purpose are already
  drifted for every agent in `_character_updates`); the routine record is reported per tick, counted
  in the society metrics, **covered by `deterministic_digest()`** (not excluded like diagnostics), and
  replay-identical — no wall clock. Active agents emit no routine record.
- **D56-D3 — society metrics are additive.** New keys in `metrics_from_reports` (the bench/probe
  summaries inherit them); existing keys are preserved and historical committed summaries are not
  retro-edited; the D50 `evaluation` thread block is **reused**, not duplicated.
- **D56-D4 — provider scale probe shape (D17 scale half).** 20 agents, seeds **42 and 43**, one
  provider `deepseek-flash` (resolved model id captured), clean tree (`dirty=false`), declared budget
  **≤ 2,500,000 tokens** with a hard stop rule and honest `budget_ok` / `incomplete` fields. If the
  guard fires, the implementer records the honest partial result and asks the architect (approval
  queue) for a size change — it does not silently shrink the probe. Numbers are reported; **no
  pass/fail threshold** is attached to any of them.
- **D56-D5 — no dead knobs.** `benchmarks/harness/scale.py --cognitive-budget` (accepted, never
  applied) is either wired through to the scheduler/tick engine or removed; `Settings.cognitive_budget`
  is likewise wired or documented as unused. Pick one per knob and pin it with a test.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `61e5df9`)

- `ActivationScheduler.activate` emits only `ACTIVE` / `ASLEEP`
  (`src/socius_engine/orchestrator/activation.py:143-146`); `CognitiveState.ROUTINE` exists
  (`domain/enums.py:59`) and `tick_engine._turn` has a ROUTINE branch that no live path reaches
  (`tick_engine.py:990-1000`); the turn loop iterates `plan.active` only (`tick_engine.py:406,509`),
  so a deferred agent produces **no report row**.
- Deferred agents **already** drift deterministically through `_character_updates`
  (`tick_engine.py:1223-1350`, `domain/character.py:61-118`), receive D46 stimuli
  (`activation.py:88-90`), get D44 daily plans (`tick_engine.py:417-419`), and are excluded only by
  in-transit isolation (`activation.py:101`) and the `next_think_tick` cooldown (`:106`);
  anti-starvation is `max_silence_ticks = 10` + `crc32(agent) % 10` (`:181-184`).
- `metrics_from_reports` (`benchmarks/harness/metrics.py:2120-2299`) reports tick duration
  p50/p95/mean/max, `turns`, `degraded`, `degraded_rate`, `conflict_retry`, `actions`, `outcome`,
  `degeneracy`, `evaluation` — and **no** turns/tick, **no** per-world-day throughput, **no**
  trust-graph shape, **no** `activation_ratio` (that exists per tick as `TickReport.activation_ratio`,
  `domain/decision.py:347`, and in ad-hoc rows only). D50 thread keys already exist
  (`metrics.py:1644-1689,1857-1859`).
- `benchmarks/harness/scale.py` is mock-only (`--real-provider` raises, `:187-188`), runs 200/1000
  agent generated fixtures with a different vocabulary; `--cognitive-budget` is dead (`:78,168,181`).
- `benchmarks/harness/ab_external.py` hardcodes `AGENTS = ("kael","barris","marta")` (`:105`) and
  `WORLD = world/demo_v1.json` (`:106`), stamps `"scenario": "demo-42"` (`:415`), and has **no**
  `--scenario` / `--agents` / `--batch-size` / `--budget-tokens`; `--workers` is arm concurrency
  (`:693-699`); token accounting exists (`_UsageMeter:226-302`) but there is no stop rule.
- `simulation/worldgen.py:31-99` emits no `CONNECTS` routes, items, facts or ambient beats;
  `_default_ambient_beats` returns `()` for any non-demo roster (`tick_engine.py:189-190`);
  `scenarios/generated/scale-42.json` = 200 agents / 20 locations / 399 edges / 10 tasks;
  `world/demo_v1.json` = 3 agents.
- Pins to keep green: `tests/unit/test_activation_signals.py:165` (exact signal weights / threshold),
  `tests/unit/test_d50_evaluation.py:264,819` (metrics / summary key presence),
  `tests/integration/test_scale_world.py:90` (`activation_ratio < 0.5` at 40 agents),
  `tests/unit/test_d37_bench.py:176` (no demo-roster fallback), `tests/unit/test_d36_tick.py:185`
  (ROUTINE branch), `tests/e2e/test_determinism.py` (digest/replay identity),
  `tests/integration/test_d55_interactive_profile.py` (digest/replay).

## D56-T1. Deterministic off-stage routine (promotes D18 option 4)

- A deferred agent (classified ASLEEP by the scheduler, including transit- and cooldown-excluded
  agents) gets **exactly one** routine record per tick it was not active: `(tick, agent_key,
  routine_kind)` with `routine_kind` from a **closed, documented set** (e.g. `rest`, `keep`, `drift`,
  `tend` — the implementer names them in `domain/`), chosen deterministically from
  `derive_seed(session_seed, tick, agent_key)`.
- The routine is **reported** on the tick (`TickReport`, either `agents[]` rows with
  `action_type="ROUTINE"` — matching the existing unreachable branch — or a dedicated field; the
  choice is recorded in `AUDIT_ANSWERS.md`) and **counted** in the society metrics.
- **No prompt/schema change; no provider call; no additional character-state write** (assert in a test
  that the D45 character writes for a tick are identical with and without the routine pass).
- **Digest + replay:** the routine record is covered by `deterministic_digest()`; a replay of the same
  tick sequence is byte-identical; a tampered routine record changes the digest (negative test).
- **Determinism tests:** same seed + tick + agent → same kind; a different seed → a different
  distribution over a sample; two runs produce identical routine records.

## D56-T2. Society metrics block

Additive keys in `metrics_from_reports` (so `socius bench`, `scale.py` and the probe summary all
carry them) under a documented block or flat prefix — the implementer chooses and pins it:

- `turns_per_tick` (turns / ticks; 0-safe on empty reports);
- `task_throughput_per_world_day` (completed tasks per world-day, day length from
  `domain/day_clock.TICKS_PER_DAY` — not a new constant);
- **trust-graph shape** — edges, mean degree, density (or the honest subset the data supports:
  relationship/KNOWS edges and deltas; say where it is computed if not from reports alone);
- **speech distribution** — utterances, distinct speakers, by-speaker counts (reuse the `degeneracy`
  block's speaker data, do not recompute a competing definition);
- **active / routine ratio** — mean `activation_ratio` and the routine-agent share per tick;
- **social-thread survival** — **reuse** the D50 `evaluation` keys; do not duplicate them under a
  second name.

Empty reports yield 0 / empty blocks (no exceptions); existing metric keys and their pinned tests are
unchanged.

## D56-T3. Scale world fixture + harness honesty

- A deterministic **20-agent fixture** exists in the tree for the recorded probe (generated via
  `worldgen` or a checked-in scenario, e.g. `scenarios/generated/scale-20.json`) with locations,
  `CONNECTS` routes, items, and **satisfiable** tasks (the D18 lesson: no unsatisfiable conditions;
  routes present so `MOVE_TO` is not `E_LOCATION_UNREACHABLE`), and a test that it runs with the
  mock path and with activation (`activation_ratio < 1.0`, deterministically).
- `benchmarks/harness/scale.py`: the `--cognitive-budget` knob is wired or removed (D56-D5); its
  summary reports the society block (or discloses in the evidence why its vocabulary differs, with no
  silent second definition of the same number).
- `benchmarks/harness/ab_external.py` gains `--scenario` / fixture path (agent roster derived from the
  fixture, not hardcoded), `--batch-size` passthrough, and `--budget-tokens` with a **stop rule**
  (`budget_ok` / `incomplete` reported honestly, same shape as `latency_probe.py:627-634`); the
  existing flag matrix keeps working and its pinned tests stay green.

## D56-T4. Recorded provider scale probe (rider D17, scale half)

- One clean recorded invocation of `ab_external.py` (command quoted verbatim) at **20 agents**,
  seeds **42, 43**, one provider `deepseek-flash` with the resolved model id captured, `dirty=false`,
  budget guard **≤ 2,500,000 tokens** (D56-D4), `--capture-rejections`, default (non-interactive)
  profile, batch size recorded.
- The committed summary (under `benchmarks/results/external/…`) records: size (20 agents), ticks per
  seed, turns, **calls / attempts / tokens used vs the declared budget** (`budget_ok`, `incomplete`),
  wall seconds and cost, **per-role model tier** (`s1` / `s2` resolved ids), degraded turns and
  reasons, `activation_ratio`, the society block from T2, and the routine counts per tick from T1.
- If the budget guard fires before the run completes, the implementer records the honest partial and
  requests a decision through the approval queue — no silent resize (D56-D4).

## D56-T5. Evidence and regression

- **Manifest pair:** no prompt/schema change is intended (T1–T4 touch no prompt text, schema, repair
  instruction, budget or dispatch); if any change turns out to be prompt-affecting, **stop and ask**
  via the approval queue (the cross-cutting rule then requires a recorded provider pair). With an
  identical manifest the eligibility verdict is `mock_restamp`: base/new manifest pair + eligibility
  committed under `benchmarks/results/external/ab-d56-manifests/`, and the mock summaries re-stamped
  at the implementation commit (`dirty=false`). Because deferred agents now emit routine records, the
  mock rows' metric values are expected to move — the re-stamp diff is recorded honestly (not claimed
  "only commit/wall_s").
- `ruff check .`, `ruff format --check .`, `mypy --strict src/socius_engine` clean; unit/contract/e2e,
  integration and concurrency suites green; `make audit` `0 fail`; `check-role-scope.sh implementer
  main` OK.

## Evidence format for this gate

`AUDIT_ANSWERS.md` answers, each with **claim + `file:line` + test name + command + output**:
- **A1** off-stage routine: closed kind set, determinism/replay/digest tests, no prompt/schema/character
  double-write;
- **A2** society metrics: the new keys with values on a small synthetic report set, empty-report
  safety, existing keys unchanged, D50 thread reuse;
- **A3** 20-agent fixture + `scale.py` knob decision + `ab_external` new flags with their tests;
- **A4** the recorded 20-agent provider probe: command, budget used vs declared, per-role model tier,
  wall/cost, degraded rate/reasons, activation ratio, society block, routine counts;
- **A5** manifest pair + eligibility + mock re-stamp diff (what moved and why);
- **A6** no-regression suite output + the pins listed above;
- **A7** honest reading: what the scale probe shows and does not (single provider, two seeds, 20 agents
  only, no 200+ provider claim, any zero activation recorded as a negative result, budget/wall
  caveats);
- **A8** scope boundary (`check-role-scope.sh`, docs-only evidence aside);
- **A9** digest/back-compat: what in `TickReport`/digest changed and why, pinned existing digest tests
  updated with rationale (a behaviour change is expected here);
- **A10** tech-debt observations (not fixed in the gate).

## Out of scope

D57 (clock granularity / sub-tick profiles); D58 (multi-client fan-out, wire protocol); D59 (human
participant mode); D60 (world geometry); a second provider (stays parked in D17); a built-in UI or
transport; any prompt/schema/repair change; new economy/content systems beyond the fixture the probe
needs; re-running or editing historical provider arms/summaries; provider runs at 200+ agents;
changing the default non-interactive profile; new graph write kinds beyond what the routine needs.

## Definition of done

A1–A10 hold; deferred agents emit a deterministic, reported, digest-covered routine record with no
model call; the society metrics block exists in `metrics_from_reports` and in the committed probe
summary; the 20-agent fixture is deterministic and task-solvable; the recorded 20-agent provider probe
(2 seeds, one provider) is committed within its declared 2.5 M-token budget with honest
`budget_ok`/`incomplete`; manifest identical → `mock_restamp` with the re-stamp diff recorded;
`make audit` 0 fail; the auditor's PASS is the only thing that closes D56.

---

## D56 acceptance and merge record (architect, Round 118)

**Auditor verdict.** `AUDIT_REPORT.md` Round 118 (`Gate: D56`), audited commit
`11e034f71a7d8d994f96a8cce848242f82e273d6`, branch tip
`c3706ca1bb684227689a2abcc423455b134c7f8b` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.

**Runner note.** The first implementer step was killed by the 30-minute role wall-clock timeout
(exit 143) mid-probe; the loop was resumed with `timeout=10800` and completed cleanly. The earlier
partial trace was discarded by the rerun; the recorded artifacts are the completed ones.

**What shipped.** Integration roadmap #4 + the scale half of D17:
- **T1 / D2 off-stage routine** — `domain/routine.py` closed set `("rest","keep","drift","tend")`
  chosen by `derive_seed(session_seed, tick, agent_key)`; one sorted `TickReport.routine` record per
  deferred agent (active agents emit none; fail-closed defers all); **digest-covered** (not excluded);
  replay-identical; **no second character-state write** (pinned by
  `test_character_writes_identical_with_and_without_routine_pass`); no prompt/schema change.
- **T2 / D3 society metrics** — additive `society` block in `metrics_from_reports`:
  `turns_per_tick`, `task_throughput_per_world_day` (uses `domain.day_clock.TICKS_PER_DAY`),
  `trust_graph` (`graph_shape.cypher` + `available:false` when no snapshot),
  `speech` (reuses `degeneracy.by_speaker`), `activation_routine` (mean ratio, routine per tick,
  kinds), `social_threads` pointer to D50 `evaluation` (no duplicate values).
- **T3 / D5 fixture + harness** — `scenarios/scale-20.json` equals
  `worldgen.generate_fixture(20, seed=42)` byte-for-byte (separate RNG stream; adds `CONNECTS`
  chain, task-owned items + `item_owned` conditions, facts; satisfiable tasks); `scale.py
  --cognitive-budget` wired (default 160) and `Settings.cognitive_budget` passed by the API/CLI;
  `ab_external.py` `--scenario`, `--batch-size`, `--budget-tokens` with stop rule and honest
  `budget_ok`/`incomplete`.
- **T4 / D4 recorded probe** — 20 agents, 20 ticks, seeds 42/43, `deepseek-flash` →
  `DeepSeek-V4.1-Flash` (S1 and S2 same model), `batch_size=4`, `dirty=false`, commit `1f928d6`:
  turns 169/182, calls 208/208, tokens **1,218,440 / 1,227,380 = 2,445,820 of the declared
  2,500,000** (`budget_ok=true`, `incomplete=false`), wall 471.2 s / 471.3 s, `cost.usd=null`
  disclosed, degraded **7 / 4** (4.14% / 2.20%, all `E_SCHEMA_TYPE`), society turns/tick 8.45/9.10,
  throughput 14/16 per world-day, trust graph 20 nodes / 19 edges / 0 relationship deltas (static —
  probe ran with S2 on but no committed deltas; disclosed), speech 99/113 utterances, routine
  231/218 records; **ticks 0–9 had 0 active agents in both arms** (routine-only, ~0.13 s/tick) —
  disclosed as a negative/limitation.
- **T5 manifest + re-stamp** — manifest pair byte-identical (`4cac7b21…`), eligibility
  `mock_restamp` (`activation_count: 2`), mock summaries re-stamped at `1f928d6` (30 + 40 rows,
  `dirty=false`; only the new `society` column plus `commit`/`wall_s` moved — recorded honestly).

**Checks (auditor round).** ruff check/format clean (260 files); `mypy --strict` clean (93 files);
unit/contract/e2e **1266 passed**; integration **173**; concurrency **6**; `make audit` 0 fail /
1 documented DOCX-mtime WARN / 9 info; scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxywah3h-44e5`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D56 Round 118 PASS.
`merge-gate.sh --require-human-approval feature/d56-societal-scale` → `OK`.

**Merge record (no post-merge audit).** Merge commit `d02ff1100c298321fd0a0465ebdcaea50d52e414`
(`--no-ff` of `feature/d56-societal-scale` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d56-societal-scale^{tree}
a3b3ce9c353122f2af28f3110160b5c7fab5470a  (merge tree == branch tree)
a3b3ce9c353122f2af28f3110160b5c7fab5470a
$ git diff --name-only 11e034f..d02ff11
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `9f3dbd1..d02ff11`.

**Post-merge.** `.worktrees/d56-societal-scale` removed; branch `feature/d56-societal-scale` deleted;
`.worktrees/chore-d56` (branch `chore/d56`) created; **cleanup-D56 opened**.

---

## Gate history index

Full text (D49/cleanup-D49, D48/cleanup-D48, D47/cleanup-D47, D46/cleanup-D46, D45/cleanup-D45, D44/cleanup-D44, D43/cleanup-D43, D37/cleanup-D37, D39/cleanup-D39, D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D47 narrator-authored plans + D11/D15 riders + CI cost-hygiene rider | Round 91 | accepted; merged `4b95ba7` — narrator `TASK_CREATION` validated + capped (`created_by`), S2 commits at the tick barrier, D11 wording at all N3 sites, CI `workflow_dispatch` + concurrency, `errors` aggregation fix; provider pair turns 65→75, degraded 5→2, S2 committed 0 in sample (caveat) | archive |
| cleanup-D47 | Round 93 | accepted; merged `b0fb8d5` — docs-only (TD-039 done, TD-053/TD-054 candidates), benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit | archive |
| D48 typed world effects (autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) | Round 94 | accepted; merged `b61f5b0` — `DROP`/`USE`/`PAY_GOLD`, item placement, `T21_delivery_guard`, E11 verb-default removal, `i_ziola` fixture; provider pair turns 82→90, degraded 4→24 (10 `E_TASK_REQUIREMENT_UNMET`, 8 `E_SCHEMA_TYPE`, 5 stale), `PAY_GOLD` 3, no committed completion of `t_seed_herbs` in sample | archive |
| cleanup-D48 | Round 95 | accepted; merged `5115742` — docs-only (TD-055..TD-057 candidates, line refs), benchmark-neutral | archive |
| D49 movement realism (autonomy roadmap #6, promotes D5) | Round 96 | accepted; merged `93a2338` — `CONNECTS` routes + `travel_ticks` validation, deterministic min-tick path, `MOVE_TO` journey (`T18_move`), engine arrival pass (`T19_arrive`, `move-worker`, `arrival_errors`), in-transit isolation (C05 + activation), context exit list; provider pair turns 129→73, degraded 49→30, `MOVE_TO` 0→8 (8 arrivals, 0 in transit at tick 80) | archive |
| cleanup-D49 | Round 97 | accepted; merged `7cd1801` — docs-only (TD-058..TD-063 candidates, line refs), benchmark-neutral | archive |
| D70 provider-run efficiency (V1 prompt-diff classifier, V4 matrix workers, V5 budgets + degraded-rate/reason reporting, V6 eligibility rule, V3 pre-run procedure, riders R-a/R-b) | Round 99 | accepted; merged `450f920` — V1 manifest+eligibility (manifest pair equal, no prompt change), V4 `--workers`/per-arm DB/backoff/recovery, V5 `usage`/`incomplete`/`degraded_rate`/`degraded_reasons`/`conflict_retry`, V6+V3 in `WORKFLOW.md`, R-a regenerate + R-b guard/node/expected/actual; pair base 161de51 → 4e9d3e9: degraded 33/77 → 14/64, `E_STALE_SNAPSHOT` 20 → 6, `conflict_retry` 8 | archive |
| cleanup-D70 | Round 100 | accepted; merged `3764132` — docs-only (TD-009 done, TD-064/TD-065 candidates, line refs), benchmark-neutral | archive |
| D50 living-simulation evaluation + dialogue quality (autonomy roadmap #7, promotes D13/D22/D21-a; riders D17 + degradation target) | Round 101 | accepted; merged `8c6950d` — `evaluation` block (task completion/non-WAIT/moves/speeches/effect+stimulus/threads), 2×2 four-arm matrix (`A_none`/`B_det`/`C_narr`/`D_both`) × 3 seeds = 12 arms, D22 prompt clause (**negative result**: truncation/schema rejections rose, `six_gram_reuse` fell), D21-a window 18 / threshold 0.65, degradation split (transport excluded, pooled rate/reasons, deterministic/scripted 0); exact A7 numbers in `AUDIT_ANSWERS.md` + `matrix-summary.json` | archive |
| cleanup-D50 | Round 103 | accepted; merged `84caeb5` — docs-only after remediation (Round 102 FAIL: unapproved `src/` comment edit reverted, stale audit quote fixed; TD-066..TD-071 candidates, line refs), benchmark-neutral | archive |
| D51 improvised acts + declarative task conditions (autonomy roadmap #8; open questions answered in the contract; unmet-condition visibility + `E_TASK_REQUIREMENT_UNMET` precheck rider) | Round 104 | accepted; merged `15078dc` — `IMPROVISE` (what ≤ 200) → single `action` Event (`T17_improv_event`, witnesses, CAS, replay no-op, event-only write), witness stimulus next tick + visibility, closed condition DSL (`at`/`item_at`/`item_owned`/`debt_amount`) + 4 read guards + legacy `deliver_item` compile, task-line condition status + repairable precheck with commit-time backstop; pair base 84caeb5 → 092690a: degraded 56/107 → 49/124 (0.5234 → 0.3952), 8→0 `E_TASK_REQUIREMENT_UNMET`, `improv_commits=0` (negative activation, stated) | archive |
| cleanup-D51 | Round 105 | accepted; merged `08ad95a` — docs-only (TD-055 done, TD-072..TD-075 candidates, line refs), benchmark-neutral | archive |
| D52 affordances + intent resolution (autonomy roadmap #9 — last autonomy gate; owner degradation rider: affordances gate closure) | Round 106 | accepted; merged `735e0f0` — `DOSTĘPNE` affordance block (`TAKE`/`DROP`/`USE`/`GIVE`, `SPEAK_TO`/`PAY_GOLD`, `BEGIN_TASK`, `COMPLETE_TASK` only when the condition is satisfied), structured `INTENT` (verb/object/target/quantity) + fixture `intent_synonyms` table (16 demo verbs) + pure deterministic resolver → existing typed path, `E_INTENT_UNSUPPORTED` repairable no-write, replay records raw intent + resolved action without re-inference (digest-excluded), `intent_*` metrics; pair base 08ad95a → 67175fa: degraded 30/113 (0.2655) → 32/105 (0.3048); `intent_commits=0` (negative activation, stated) | archive |
| cleanup-D52 | Round 107 | accepted; merged `38a8930` — docs-only (TD-076..TD-079 candidates, line refs), benchmark-neutral | archive |
| D53 embedding API + adapter loading (integration roadmap #1; riders P1-expanded packaging, P4-trimmed worker-only compose, P6a DB user split) | Round 108 | accepted; merged `0869471` — public `api/` surface + reference host loop (mock-digest parity with `socius run`), `--adapter module:Class` + `socius_engine.adapters` entry-point group + `ADAPTER_PROTOCOL_VERSION` handshake with typed refusal, P1 (`py.typed`, `LICENSE`, URLs, `dev` extra, wheel force-include + `importlib.resources` data paths, mypy strict on 87 files, clean-venv wheel quickstart), P4 (worker-only `--profile app`, healthchecks, graceful shutdown, `Makefile:55`), P6a (`socius_ro`/`socius_rw` provisioning + role wiring + 4 docstrings; Communities enforce via `READ_ACCESS` + credentials, disclosed); manifest pair identical → `mock_restamp`, no provider pair; unit/contract/e2e `1172 passed`, integration `169`, concurrency `6` | archive |
| cleanup-D53 | Round 109 | accepted; merged `f913a08` — docs-only (TD-080..TD-086 candidates, line refs), benchmark-neutral | archive |
| D54 recorded ingress + adapter failures + tick budget (integration roadmap #2; rider P3-slice conformance kit export) | Round 111 | accepted; merged `042891a` — recorded external ingress (deterministic id = hash(session,tick,ordinal,payload), tick-derived `occurred_at`, bounded/redacted payload), digest rule (`external_events`/`adapter_failures` excluded; existing digests pinned), typed `adapter_failures` per adapter call + drain skip accounting + metrics, `deadline_ms` enforced (typed `timeout`, no hang), replay with recorded ingress **same payload as live** (Round 110 FAIL fixed in `8c4f407`), P3-slice `socius_engine.testing` conformance runner + skeleton + quickstart; manifest pair identical → `mock_restamp`; unit/contract/e2e `1205`, integration `169`, concurrency `6` | archive |
| cleanup-D54 | Round 112 | accepted; merged `399b8ce` — docs-only (TD-087..TD-089 candidates, refs), benchmark-neutral | archive |
| D55 interactive driver profile (integration roadmap #3: host-paced ticks, latency probe, median/p95 tick metric, save/rewind) | Round 113 | accepted; merged `aa9a805` — host-paced `step()`/`submit_external_event()` through D54 ingress (deterministic id, tick `occurred_at`, digest-excluded), interactive profile default-off (repair cap 1, S2 off interactive barrier, throttle `every_n`), `tick_duration_ms_p50`/`_p95` beside mean/max, `save_session`/`rewind` bundle with pre-reset digest-chain validation + adapter-free replay, recorded probe 80 ticks / 2 seeds / `DeepSeek-V4.1-Flash` 476,330 of 600,000 tokens (p50 4,088–5,495 ms, p95 8,932–10,918 ms; pooled S2-on +2.07% → default S2-off; S2 activation negative, disclosed), manifest pair identical → `mock_restamp`; unit/contract/e2e `1222`, integration `172`, concurrency `6` | archive |
| cleanup-D55 | Round 117 | accepted; merged `61e5df9` — docs-only, benchmark-neutral after Rounds 115/116 PARTIAL remediated (TD-076 ref refreshed `turn.py:1295-1301`, TD-079 removed from the unchanged row); TD-090..TD-094 candidates | archive |
| D56 societal scale mode: off-stage routine + society metrics + provider scale probe (integration roadmap #4, promotes D18 off-stage routine half, rider D17 scale half) | Round 118 | accepted; merged `d02ff11` — deterministic off-stage `TickReport.routine` (closed kinds rest/keep/drift/tend via `derive_seed`, one per deferred agent, digest-covered, replay-identical, no character double-write), additive `society` block (turns/tick, task throughput per world-day, trust-graph shape, speech, activation/routine, D50 threads reused), 20-agent `scenarios/scale-20.json` + worldgen routes/items/facts, dead knobs wired (`--cognitive-budget`, `Settings.cognitive_budget`), `ab_external --scenario/--batch-size/--budget-tokens`; recorded probe 20 agents × 20 ticks × seeds 42/43 / `DeepSeek-V4.1-Flash` 2,445,820 of 2,500,000 tokens, degraded 7/4 (4.1%/2.2%), turns/tick 8.45/9.10, throughput 14/16 per world-day, trust graph static (S2 off, disclosed); manifest identical → `mock_restamp`; unit/contract/e2e `1266`, integration `173`, concurrency `6` | this file |
| cleanup-D56 | — | active | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

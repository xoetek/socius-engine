# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. **Every gate's evidence states whether the gate's own feature actually fired in the recorded sample, as a count; a zero is recorded as a negative result, not a caveat.** "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 merged; D47 active (owner pass 2026-12-20).** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** merged `d4838f3` (Round 90 PASS, docs-only, benchmark-neutral; TD-050/TD-051/TD-052 candidates); **D47** (narrator-authored plans + D11/D15 riders + CI cost-hygiene rider) merged `4b95ba7` (Round 91 PASS, audited `3e48d3d`, branch tip `3e48d3d`); **cleanup-D47** merged `b0fb8d5` (Round 93 PASS, docs-only, benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit, remediated by conductor sync + Round 93); **D48** (typed world effects — autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) merged `b61f5b0` (Round 94 PASS, audited `142f332`, branch tip `e072d48`); **cleanup-D48** merged `5115742` (Round 95 PASS, docs-only, benchmark-neutral; TD-055..TD-057 candidates); **D49** (movement realism — autonomy roadmap #6, promotes D5) merged `93a2338` (Round 96 PASS, audited `b4af883`, branch tip `e24f5de`); **cleanup-D49** merged `7cd1801` (Round 97 PASS, docs-only, benchmark-neutral; TD-058..TD-063 candidates); **D70** (provider-run efficiency — V1 prompt-diff classifier, V4 matrix workers, V5 budgets + degraded-rate reporting, V6 eligibility rule, V3 pre-run procedure, riders R-a/R-b) merged `450f920` (Round 99 PASS, audited `fefbb82`, branch tip `d1dca16`); **cleanup-D70** merged `3764132` (Round 100 PASS, docs-only, benchmark-neutral; TD-009 done, TD-064/TD-065 candidates); **D50** (living-simulation evaluation + dialogue quality — promotes D13/D22/D21-a; riders D17 + degradation target) merged `8c6950d` (Round 101 PASS, audited `686a110`, branch tip `c4fa97c`); **cleanup-D50** merged `84caeb5` (Round 103 PASS after Round 102 FAIL on an unapproved `src/` comment edit + stale audit quote, remediated; TD-066..TD-071 candidates); **D51** (improvised acts + declarative task conditions) merged `15078dc` (Round 104 PASS, audited `9a25311`, branch tip `3137bbe`); **cleanup-D51** merged `08ad95a` (Round 105 PASS, docs-only, benchmark-neutral; TD-055 done, TD-072..TD-075 candidates); **D52** (affordances + intent resolution) merged `735e0f0` (Round 106 PASS, audited `3b350e9`, branch tip `5891b80`); **cleanup-D52** merged `38a8930` (Round 107 PASS, docs-only, benchmark-neutral; TD-076..TD-079 candidates); **the autonomy roadmap is complete** (D44–D52 + D70, each with its cleanup); **D53** (embedding API and adapter loading — with riders P1-expanded packaging, P4-trimmed worker-only compose, P6a DB user split) merged `0869471` (Round 108 PASS, audited `b103bf3`, branch tip `ca6ba66`); **cleanup-D53** merged `f913a08` (Round 109 PASS, docs-only, benchmark-neutral; TD-080..TD-086 candidates); **D54** (recorded ingress, adapter failures, tick budget — with rider P3-slice conformance kit) merged `042891a` (Round 111 PASS after Round 110 FAIL remediated, audited `fac50f6`, branch tip `0562ada`); **cleanup-D54** merged `399b8ce` (Round 112 PASS, docs-only, benchmark-neutral; TD-087..TD-089 candidates); **D55** (interactive driver profile — host-paced ticks, latency probe, median/p95 tick metric, save/rewind) merged `aa9a805` (Round 113 PASS, audited `a4158f4`, branch tip `ce8b625`); **cleanup-D55** merged `61e5df9` (Round 117 PASS after Rounds 115/116 PARTIAL remediated, docs-only, benchmark-neutral; TD-090..TD-094 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D56** (societal scale mode: off-stage routine, society metrics, provider scale probe — integration roadmap #4, promotes D18 off-stage routine half, rider D17 scale half) merged `d02ff11` (Round 118 PASS, audited `11e034f`, branch tip `c3706ca`); **cleanup-D56** merged `7a22c83` (Round 119 PASS, docs-only, benchmark-neutral; TD-095..TD-102 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D57** (clock granularity for dual mode — integration roadmap #5) merged `617e030` (Round 120 PASS, audited `a24afc2`, branch tip `30d0976`); **cleanup-D57** merged `640688a` (Round 121 PASS, docs-only, benchmark-neutral; TD-103..TD-109 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D58** (multi-client frontends: fan-out, ingress, sessions — integration roadmap #6, promotes D9; D7 not promoted) merged `644654f` (Round 122 PASS, audited `d2e2147`, branch tip `9008f64`); **cleanup-D58** merged `f643903` (Round 123 PASS, docs-only, benchmark-neutral; TD-110..TD-123 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D59** (participant mode: human as first-class participant — integration roadmap #7, promotes D8) merged `d0a4224` (Round 125 PASS after Round 124 FAIL remediated, audited `f6876ca`, branch tip `ce5b83d`); **cleanup-D59** merged `751a751` (Round 126 PASS, docs-only, benchmark-neutral; TD-124..TD-134 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D60** (world geometry adapter, optional — the last integration-roadmap gate, promotes D6) merged `71ed5ed` (Round 127 PASS, audited `c2e1845`, branch tip `bcb0ac7`); **cleanup-D60** merged `db22a3f` (Round 128 PASS, docs-only, benchmark-neutral; TD-135..TD-138 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) — **the integration roadmap (D53 → D60) is complete**. **D61** (tech-debt wave + cleanup-inside-the-gate policy — post-roadmap queue item #1) merged `5f369ca` (Round 129 PASS, audited `d82f7a2`, branch tip `a0cddf3`); **cleanup-D61** is the active cleanup gate (flips the resolved TD rows); the post-roadmap queue continues D62 → D64 → D68 → D69 → D67 (D66 pointer). Roadmaps so far: D44 ✅, D45 ✅, D46 ✅, D47 ✅, D48 ✅, D49 ✅, D70 ✅, D50 ✅, D51 ✅, D52 ✅, D53 ✅, D54 ✅ (plus cleanups). **Owner direction 2026-12-21:** an **integration roadmap** (external engines, embedding vectors, dual-mode drivers) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Integration roadmap" — ordered gates D53 → D54 → D55 → D56 → D57 → D58 → D59 → D60, **executed after the autonomy roadmap**; nothing in it is authorized until the architect promotes each gate into this file. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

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

Gate: D61
Worktree: .worktrees/chore-d61
Branch: chore/d61
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d61 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
ImplementerWrite: —
Merge commit: 5f369ca
Closed: 2026-12-22 — D61 accepted and merged (Round 129 PASS); cleanup-D61 now open (TD-register flips)
Baseline: main `5f369ca` (D61 merged; cleanup-D60 `db22a3f` merged; D62 is the next gate after cleanup-D61; post-roadmap queue D62 → D64 → D68 → D69 → D67 recorded in `BACKLOG.md` — under the 2026-12-21 standing delegation)

---

---



---

# D61 (active) — Tech-debt wave + cleanup-inside-the-gate policy (post-roadmap queue #1)

**Purpose:** write down and enforce the policy that lets a feature gate neutral-clean dead code
inline (bounded, declared, revert-tested), land the verified tech-debt wave, and add the universal
**feature-activation evidence** sentence folded from the proposal's D65. **The verified list at
promotion is below — two of the BACKLOG's named TDs (TD-009, TD-035) were already resolved by
earlier gates.**

**Decisions (architect, 2026-12-22 at promotion — verified against the tree @ `db22a3f`):**

- **D61-D1 — cleanup-inside-the-gate allowance (policy + machine check).** A feature gate may
  declare `CleanupAllowance:` in its `TASKS.md` header: the implementer may then neutral-clean
  **only files the gate already touches**, **deletions/dedupe/rename only** (no added executable
  lines), **≤ 40 changed lines**, declared before the gate opens. `automation/workflow/check-role-scope.sh`
  enforces it on the implementer delta (path ∩ gate-touched files, deletion-only, ≤ 40 lines — fail
  otherwise); `automation/tests/test-workflow.sh` gains pass/fail cases (declared clean passes;
  undeclared path fails; a `+` executable line fails; >40 lines fails). `docs/engineering/WORKFLOW.md`
  states the rule under "Benchmark-neutral cleanup" and cross-references "Cleaner rules"; **each
  deletion carries a revert test in the gate's suite** (an evidence rule the auditor checks, not
  diff-checkable). **Who flips the TD rows:** the implementer stays hard-denied `TECH_DEBT.md` (the
  scope guard enforces main's copy), so the **cleanup-D61 cleaner** flips the resolved rows from the
  implementer's `AUDIT_ANSWERS.md` evidence (row id → commit → revert test); the feature gate does
  the deletions and the evidence, the cleanup gate writes the register.
- **D61-D2 — the verified TD wave.** Landed at promotion (TB = `TECH_DEBT.md`; every row keeps its
  ID — no deletions, so archive citations stay valid; statuses flip to `done`/`rejected` with
  evidence):
  - **already `done`, no work:** TD-009 (D70), TD-035 (D54 deterministic ingress ids/ordering
    already implemented and pinned).
  - **delete (verified dead code, ≤3 lines each):** TD-031 (`synthesizer.py:514-515`), TD-033
    (`gatekeeper.py:359`), TD-037 (`validators.py:81-86`), TD-038 (`synthesizer.py:686`), TD-047
    (`writer.py:789` unused `task_id` binding), TD-051 (`tick_engine.py:1652-1653`), TD-053
    (`synthesizer.py:417-418`); plus the 8 dead-**test** items TD-041, TD-042, TD-050, TD-070,
    TD-085, TD-098, TD-104, TD-135.
  - **architect decisions on the four decision rows:** **TD-034** — delete
    `ContextBuilder._authorised` (test-only caller; replace the direct pin with a public-path
    equivalent or drop it with the reason recorded). **TD-043** — delete
    `GraphRepository.neighbours_s2` and its registry-test entry (dead read query). **TD-014** —
    delete `ScriptedAdapter.world_fixture_payload` (dead; fix docstring references) unless a test
    uses it as an oracle, in which case keep it, fix the docstring and mark the row `rejected` with
    the reason. **TD-015** — delete the write-only `_seed`/`_event_cursor` fields of
    `ScriptedAdapter`.
  - **register-only (no code):** TD-040, TD-052, TD-054 → status `**rejected** — documented
    two-layer hardening (intentional duplication; a shared helper crosses the S2/writer boundary)`
    with cross-references.
  - **deferred:** **TD-008** (the `pytest` dev-dependency bump) — explicitly deferred to **D69**
    (dependency work is not cleanup work).
  - **TD-010:** fix the non-conforming status cell; the DOCX half is TD-010b (D3).
- **D61-D3 — TD-010b: DOCX freshness by content hash, not mtime.** Replace the mtime comparison in
  `tools/audit_repo.py:134-146` with a sha256 digest of `tools/pages_to_docx.py` + `docs/thesis/ch*.md`
  recorded in `docs/thesis/DOCX_NOTES.md`; WARN (same severity) when the recorded digest is missing
  or stale; add the missing unit test for the checker on a tmp tree (same content + different mtime
  → no WARN; changed content → WARN). No DOCX rebuild in this gate.
- **D61-D4 — TD-044: the machine-checked inline-Cypher exception list.** Widen the existing AST scan
  (`tests/unit/test_d37_graph_units.py:52-63`, today only `repository.py`/`writer.py`) to all of
  `src/socius_engine/**/*.py` with an explicit allow-list of the verified 27 literals: `graph/migrations.py`
  2, `graph/maintenance.py` 2, `graph/seed.py` 18, `orchestrator/conflict_suite.py` 5 (each with a
  one-line reason); the test fails when a file exceeds its allowance or a new file adds inline
  Cypher. Fix the stale `:109` → `:119` reference in the TD-044 row. Migrating the 27 queries to
  `cypher/**` templates is **out of scope** (a behaviour-risky refactor, not a policy gate).
- **D61-D5 — feature-activation evidence policy (folded from the proposal's D65).** One sentence in
  `docs/engineering/WORKFLOW.md` "Evidence format" (mirrored in the `TASKS.md` header evidence
  sentence): *"Every gate's evidence states whether the gate's own feature actually fired in the
  recorded sample, as a count; a zero is recorded as a negative result, not a caveat."* The V6
  provider-run section stays the manifest-pair specialisation.
- **D61-D6 — no new runtime behaviour, no prompt change.** D61 ships deletions, policy, tooling and
  tests only: **the D61 feature-activation count is 0 — recorded as a negative result** per the new
  policy; manifest pair identical → `mock_restamp` only if the audit's stamp rule requires it (the
  deletions are neutral under `_benchmark_neutral`; if no re-stamp is required, record that with the
  audit evidence instead of a cosmetic re-stamp).

## Where this gate starts (read from the tree 2026-12-22, `main` @ `db22a3f`, D61 survey)

- `TECH_DEBT.md` (1197 lines): **132 rows — 110 `candidate`, 18 `done`, 3 `rejected`, 1
  non-conforming (TD-010)**; rows are retained and status-flipped when resolved (precedent TD-001/002/
  005/009), so "delete a TD" means *apply the change and flip the Status cell*. The BACKLOG list
  shrinks: TD-009 and TD-035 are `done`; 11 named rows are open and their cited lines re-verified.
- **Cleanup policy today**: `WORKFLOW.md:383-401` ("Benchmark-neutral cleanup"), `:713-725` ("Cleaner
  rules"), `:189-196` decision classes; `check-role-scope.sh:44-114` is **path-only** (implementer
  denied `TECH_DEBT.md`/`TASKS.md`/`BACKLOG.md`/`AUDIT_REPORT.md`/`README.md`/`*.docx`; benchmark
  artefacts allowed only when declared in `ImplementerWrite`); **no line-count / gate-touched /
  deletion-only check exists**; `automation/tests/test-workflow.sh:243-292,715-733` is the only test
  of the guard; `prepare-worktree-sandbox.py:118-125` reads `ImplementerWrite` only.
- **TD-044**: registry `graph/queries.py` + `cypher/{read,write,checks}`; guard covers only two files
  (`tests/unit/test_d37_graph_units.py:52-63`); **27 inline literals** in `graph/migrations.py:62,93`,
  `graph/maintenance.py:20,27`, `graph/seed.py:184-459` (18), `orchestrator/conflict_suite.py:93,103,
  119,148,201` (5; TD row's `:109` is stale).
- **TD-010b**: `tools/audit_repo.py:134-146` compares mtimes only (`WARN "DOCX is older than its
  sources"`); `docs/thesis/DOCX_NOTES.md` exists as the natural digest host; **no unit test covers
  `tools/audit_repo.py`**.
- **Activation evidence**: `WORKFLOW.md:759-765` (V6) mentions `--activation-count` only for the
  manifest-pair vote; the universal "Evidence format" (`:783-795`) and `TASKS.md:5` have no activation
  clause; practice exists only in merge records ("`improv_commits=0` (negative activation, stated)").
- Pins to touch knowingly: `tests/unit/test_queries.py:20` (TD-043 removal), `tests/unit/test_context_builder.py:351`
  (TD-034 removal), `tests/unit/test_d37_graph_units.py` (TD-044 allow-list), plus the suites.

## D61-T1. Cleanup-inside-the-gate allowance: header field, guard, tests, prose

`CleanupAllowance:` parsed from the active gate header; `check-role-scope.sh` implementer branch
enforces declared-files ∩ gate-touched, deletion-only (dedupe/rename allowed, no added executable
lines), ≤ 40 changed lines; `automation/tests/test-workflow.sh` pass/fail cases; `WORKFLOW.md` prose
(+ "revert test" evidence rule + the cleaner-flips-the-TD-row rule). Note: the guard that runs at
gate check time is main's copy, so the new `CleanupAllowance` enforcement takes effect for gates
after D61 — D61 itself carries the header field and the implementation.

## D61-T2. The TD wave (verified list)

The 7 dead-code deletions + 8 dead-test deletions + the four architect decisions (TD-034, TD-043,
TD-014, TD-015) + the register-only TD-040/052/054 reclassification list + the TD-010 status fix
item + TD-008 deferred to D69, each with a revert test (an assertion that fails if the symbol
returns) and a row-by-row evidence table in `AUDIT_ANSWERS.md` (`TD id → commit → test`). **The
cleanup-D61 cleaner** applies those flips to `TECH_DEBT.md` (the implementer does not edit that
file); TD-009/TD-035 are noted as already done and need no flip.

## D61-T3. TD-010b content-hash DOCX freshness + its unit test

`tools/audit_repo.py` digest check against `docs/thesis/DOCX_NOTES.md`; deterministic tmp-tree tests
(mtime-only change → no WARN; content change → WARN; missing digest → WARN); commit the current
digest so `make audit` stays `0 fail, 0 warn`.

## D61-T4. TD-044 machine-checked exception list

Repo-wide AST inline-Cypher scan with the explicit allow-list (27 literals in 4 files, with reasons);
stale TD-044 ref fixed; test proves an over-allowance or a new offender fails.

## D61-T5. Activation-evidence policy sentence + evidence

`WORKFLOW.md` "Evidence format" + `TASKS.md` header sentence; D61's own activation count recorded as
0 (negative result); manifest pair identical → `mock_restamp` only if the stamp rule requires it;
ruff/mypy/suites/`make audit` 0 fail/scope OK.

## Evidence format for this gate

`AUDIT_ANSWERS.md` answers, each with **claim + `file:line` + test name + command + output**:
- **A1** allowance policy: header field, guard enforcement (pass/fail cases from `test-workflow.sh`),
  WORKFLOW prose, the cleaner-flips-the-TD-row rule, revert-test rule;
- **A2** TD wave: each deletion/decision with its revert test and a `TD id → commit → test` table
  for the cleanup-D61 cleaner to flip; TD-014 outcome recorded; TD-040/052/054 register-only list;
  TD-008 deferred; TD-009/TD-035 noted done;
- **A3** TD-010b: hash check + `DOCX_NOTES.md` digest + the new unit tests;
- **A4** TD-044: repo-wide scan + allow-list + negative test (new offender fails);
- **A5** activation-evidence policy sentence + D61's activation count 0 as a negative result;
- **A6** manifest/stamp status (identical pair; re-stamp only if required) + suites/lint/mypy/audit;
- **A7** honest reading (no new behaviour, no prompt change, what was NOT cleaned and why);
- **A8** scope boundary (`check-role-scope.sh`, no D62+ scope, no new deps);
- **A9** digest/back-compat (no pin moved except the two knowingly touched tests; rationale);
- **A10** tech-debt observations (not fixed in-gate).

## Out of scope

TD-008 dependency bump (deferred to D69); migrating the 27 inline Cypher literals to templates;
deduplicating TD-040/TD-052/TD-054 (register-only here); the remaining ~90 TD candidates (40
refactors + 29 behavioural/API/platform rows — triaged later); new runtime features; prompt/schema
changes; DOCX rebuild; D62+ queue items; new dependencies.

## Definition of done

A1–A10 hold; `CleanupAllowance:` is enforced by the guard and tested, documented in WORKFLOW; the
verified TD wave lands with revert tests and the cleanup-D61 cleaner flips the resolved TD rows
(TD-009/TD-035 noted done, TD-008 deferred); DOCX freshness is content-hashed with a test; the inline-Cypher
guard is repo-wide with an explicit allow-list; the activation-evidence sentence is in WORKFLOW and
the TASKS header and D61's own count is 0 (negative result); suites/lint/mypy/`make audit` are green;
the auditor's PASS is the only thing that closes D61.

---

## D61 acceptance and merge record (architect, Round 129)

**Auditor verdict.** `AUDIT_REPORT.md` Round 129 (`Gate: D61`), audited commit
`d82f7a2ef812f5ba9a187e5ef23c8e3ea9d6799b`, branch tip
`a0cddf3c338b79c29525ef64f6a036d558e9f942` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none` (two non-blocking follow-ups, both handled:
see below).

**What shipped.** Post-roadmap queue item #1:
- **T1 / D1 cleanup-inside-the-gate allowance** — `CleanupAllowance:` header field; `check-role-scope.sh`
  parses the comma-separated path list and enforces on the implementer delta (declared ∩
  gate-touched, deletions/dedupe/rename only, no added executable lines, ≤ 40 changed lines;
  undeclared deletion-only changes fail); `automation/tests/test-workflow.sh` gained the four
  required pass/fail cases (all green); `WORKFLOW.md` states the rule plus the revert-test evidence
  rule and the cleaner-flips-the-TD-row rule.
- **T2 / D2 the verified TD wave** — 7 dead-code deletions (TD-031, 033, 037, 038, 047, 051, 053)
  + 8 dead-test cleanups (TD-041, 042, 050, 070, 085, 098, 104, 135), each with a revert test in
  `tests/unit/test_d61_tech_debt.py`; architect decisions applied (TD-034 `_authorised` gone,
  TD-043 `neighbours_s2` + its cypher/registry entry gone, TD-014 `world_fixture_payload` gone,
  TD-015 write-only `_seed`/`_event_cursor` gone); only two added `src/` lines
  (`# type: ignore[return]`, `ctx = fresh` equivalent to the deleted always-true guard).
- **T3 / D3 TD-010b** — `tools/audit_repo.py` hashes `tools/pages_to_docx.py` + `docs/thesis/ch*.md`
  and compares against `DOCX_SOURCE_SHA256` in `docs/thesis/DOCX_NOTES.md`; WARN on missing/stale
  digest; **mtime comparison removed**; new `tests/unit/test_audit_repo.py` (4 tests). The DOCX WARN
  in fresh checkouts is gone (`make audit: 0 fail, 0 warn, 9 info`).
- **T4 / D4 TD-044** — repo-wide AST inline-Cypher scan with an explicit allow-list of the 27
  literals in 4 files (migrations 2, maintenance 2, seed 18, conflict_suite 5), each with a reason;
  negative tests fail on a new offender or an over-allowance.
- **T5 / D5 activation-evidence policy** — the sentence is in `WORKFLOW.md` "Evidence format" and
  (mirrored in this commit per the auditor's follow-up) in the `TASKS.md` header evidence sentence:
  *"Every gate's evidence states whether the gate's own feature actually fired in the recorded
  sample, as a count; a zero is recorded as a negative result, not a caveat."* **D61's own
  activation count is 0 — recorded as a negative result** (policy/tooling/deletions only).
- **Manifest** — identical (`ab-d61-manifests`, `mock_restamp`), mock re-stamped at `32706d3`
  (`dirty=false`, only `commit`/`wall_s` moved).

**Checks (auditor round).** ruff check/format clean (274 files); `mypy --strict` clean (97 files);
unit/contract/e2e **1378 passed**; integration+concurrency **199 passed**; workflow-script tests
green (`automation/tests/test-workflow.sh`); `make audit` 0 fail, 0 warn; scope OK.

**Auditor follow-ups (both closed).** (1) The architect mirrored the activation-evidence sentence
into the `TASKS.md` header and reconciled the stale `TECH_DEBT.md declarable` / `status flips`
wording in D61's A1/DoD — done in this commit. (2) The **cleanup-D61 cleaner** flips the resolved
TD rows from the `AUDIT_ANSWERS.md` A2 table (TD-031/033/037/038/047/051/053, TD-034/043/014/015,
TD-041/042/050/070/085/098/104/135), fixes TD-010's non-conforming status cell, marks TD-008
deferred to D69, notes TD-009/TD-035 already done, reclassifies TD-040/052/054 rejected (two-layer
hardening), and corrects TD-044's stale `:109 → :119` reference.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz6ddsz-93e4`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D61 Round 129 PASS.
`merge-gate.sh --require-human-approval feature/d61-tech-debt-wave` → `OK`.

**Merge record (no post-merge audit).** Merge commit `5f369caad01d40edb4fe93bdb4281f91ad752fa9`
(`--no-ff` of `feature/d61-tech-debt-wave` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d61-tech-debt-wave^{tree}
# trees identical (checked at merge)
$ git diff --name-only d82f7a2..5f369ca
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `2c3e47f..5f369ca`.

**Post-merge.** `.worktrees/d61-tech-debt-wave` removed; branch `feature/d61-tech-debt-wave` deleted;
`.worktrees/chore-d61` (branch `chore/d61`) created; **cleanup-D61 opened** (TD-register flips).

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
| D56 societal scale mode: off-stage routine + society metrics + provider scale probe (integration roadmap #4, promotes D18 off-stage routine half, rider D17 scale half) | Round 118 | accepted; merged `d02ff11` — deterministic off-stage `TickReport.routine` (closed kinds rest/keep/drift/tend via `derive_seed`, one per deferred agent, digest-covered, replay-identical, no character double-write), additive `society` block (turns/tick, task throughput per world-day, trust-graph shape, speech, activation/routine, D50 threads reused), 20-agent `scenarios/scale-20.json` + worldgen routes/items/facts, dead knobs wired (`--cognitive-budget`, `Settings.cognitive_budget`), `ab_external --scenario/--batch-size/--budget-tokens`; recorded probe 20 agents × 20 ticks × seeds 42/43 / `DeepSeek-V4.1-Flash` 2,445,820 of 2,500,000 tokens, degraded 7/4 (4.1%/2.2%), turns/tick 8.45/9.10, throughput 14/16 per world-day, trust graph static (S2 off, disclosed); manifest identical → `mock_restamp`; unit/contract/e2e `1266`, integration `173`, concurrency `6` | archive |
| cleanup-D56 | Round 119 | accepted; merged `7a22c83` — docs-only, benchmark-neutral (TD-095..TD-102 candidates; approval-queue EPERM so no deletion applied) | archive |
| D57 clock granularity for dual mode (integration roadmap #5) | Round 120 | accepted; merged `617e030` — validated `ticks_per_day` (default 20, `4..240`, multiple of 4, fail-closed) in `Settings` / `create_engine` / `socius run --ticks-per-day`; derived clock parameterised with `PHASE_LENGTH = ticks_per_day // 4` and index-safe `phase_for`; `DZIEN` render, day-boundary planner, S2 horizon + formatted contract hint, ambient cadence `max(1, tpd // 4)` and D56 society throughput all follow one clock; `TickReport.ticks_per_day` additive + digest-excluded (default digests byte-identical); session `profile` carries it and `rewind` refuses a mismatch before reset; default-20 manifest identical → `mock_restamp` (only `commit`/`wall_s` moved); 1-tick manifest blindness disclosed; unit/contract/e2e `1312`, integration+concurrency `183` | archive |
| cleanup-D57 | Round 121 | accepted; merged `640688a` — docs-only, benchmark-neutral (TD-103..TD-109 candidates; approval-queue EPERM so no deletion applied) | archive |
| D58 multi-client frontends: fan-out, ingress, sessions (integration roadmap #6, promotes D9; D7 not promoted) | Round 122 | accepted; merged `644654f` — one enforced writer (`DriverLock` in-process + advisory file, session-scoped trace paths, real `INV-04` tick-cursor guard in `L5_seal_tick.cypher`); cursor read view (`TraceView`/`TraceCursor`/`TraceViewPage`/`WorldStateSnapshot`) + streaming `socius view --from-tick/--limit`; ingress `client_id`+`idempotency_key` with typed receipts (`accepted/duplicate/rejected/deferred`), bounded pending queue, per-client FIFO; `ClientBindingRegistry` one client per agent, bundle persistence + pre-reset rewind refusal; atomic session bundles; old callers' digests byte-identical; manifest identical → `mock_restamp` (only `commit`/`wall_s` moved); unit/contract/e2e `1329 passed`, integration+concurrency `188 passed` | archive |
| cleanup-D58 | Round 123 | accepted; merged `f643903` — docs-only, benchmark-neutral (TD-110..TD-123 candidates; approval-queue EPERM so no deletion applied) | archive |
| D59 participant mode: human as first-class participant (integration roadmap #7, promotes D8) | Round 125 (Round 124 FAIL remediated) | accepted; merged `d0a4224` — `Player` = a client bound to one agent (never an Agent, no god mode), `submit_player_message` (human dialogue `:Event` with a player actor through the validator/gatekeeper/Writer chain, deterministic ids, replay, digest-covered), `submit_player_action` (possession through the **full** validator chain, own namespace/lease owner, replaces the agent's S1 turn, atomic admission across `await` after the Round 124 race fix, exactly one `player_outcomes` entry), opt-in private speech (`PRIVATE` + `owner_id`, no witness edges, listener-only stimulus, leak audit; trace authoritative and disclosed), spectator = read-only `TraceView`; `TickReport.player_outcomes` additive + digest-excluded; manifest identical → `mock_restamp` (only `commit`/`wall_s` moved); unit/contract/e2e `1334 passed`, integration/concurrency `197 passed` | archive |
| cleanup-D59 | Round 126 | accepted; merged `751a751` — docs-only, benchmark-neutral (TD-124..TD-134 candidates; approval-queue EPERM so no deletion applied) | archive |
| D60 world geometry adapter (optional — last integration-roadmap gate, promotes D6) | Round 127 | accepted; merged `71ed5ed` — adapter-owned coordinate mapping (`simulation/coordinates.py`), additive default-off `AdapterCapabilities.supports_coordinates`, conformance check, deterministic reference coordinate adapter, host-supplied optional `target_position` payload seam, core-purity proofs (identical prompt and `deterministic_digest()` with/without coordinates); no `MoveTo`/schema change (would move `action_schema_sha256` + default digest); no line-of-sight, `get_observations()` still unconsumed, historical traces untouched (disclosed); manifest identical → `mock_restamp` (only `commit`/`wall_s` moved); unit/contract/e2e `1348 passed`, integration+concurrency `199 passed` | archive |
| cleanup-D60 | Round 128 | accepted; merged `db22a3f` — docs-only, benchmark-neutral (TD-135..TD-138 candidates; approval-queue EPERM so no deletion applied) | archive |
| D61 tech-debt wave + cleanup-inside-the-gate policy (post-roadmap queue #1) | Round 129 | accepted; merged `5f369ca` — `CleanupAllowance:` gate header + `check-role-scope.sh` enforcement (declared ∩ gate-touched, deletions/dedupe/rename only, ≤40 lines) + 4 workflow-script cases + WORKFLOW prose; verified TD wave (7 dead-code + 8 dead-test deletions, TD-034/043/014/015 decisions, each with a revert test); TD-010b DOCX freshness by sha256 digest in `DOCX_NOTES.md` + `tests/unit/test_audit_repo.py`; TD-044 repo-wide AST inline-Cypher scan with the explicit 27-literal/4-file allow-list + negative tests; activation-evidence sentence in WORKFLOW (mirrored in the TASKS header); manifest identical → `mock_restamp` (only `commit`/`wall_s` moved); D61 activation count 0 (negative result, per the new policy); unit/contract/e2e `1378 passed`, integration+concurrency `199 passed`, workflow-script tests green | this file |
| cleanup-D61 | — | active | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

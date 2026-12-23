# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. **Every gate's evidence states whether the gate's own feature actually fired in the recorded sample, as a count; a zero is recorded as a negative result, not a caveat.** "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 merged; D47 active (owner pass 2026-12-20).** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** merged `d4838f3` (Round 90 PASS, docs-only, benchmark-neutral; TD-050/TD-051/TD-052 candidates); **D47** (narrator-authored plans + D11/D15 riders + CI cost-hygiene rider) merged `4b95ba7` (Round 91 PASS, audited `3e48d3d`, branch tip `3e48d3d`); **cleanup-D47** merged `b0fb8d5` (Round 93 PASS, docs-only, benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit, remediated by conductor sync + Round 93); **D48** (typed world effects — autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) merged `b61f5b0` (Round 94 PASS, audited `142f332`, branch tip `e072d48`); **cleanup-D48** merged `5115742` (Round 95 PASS, docs-only, benchmark-neutral; TD-055..TD-057 candidates); **D49** (movement realism — autonomy roadmap #6, promotes D5) merged `93a2338` (Round 96 PASS, audited `b4af883`, branch tip `e24f5de`); **cleanup-D49** merged `7cd1801` (Round 97 PASS, docs-only, benchmark-neutral; TD-058..TD-063 candidates); **D70** (provider-run efficiency — V1 prompt-diff classifier, V4 matrix workers, V5 budgets + degraded-rate reporting, V6 eligibility rule, V3 pre-run procedure, riders R-a/R-b) merged `450f920` (Round 99 PASS, audited `fefbb82`, branch tip `d1dca16`); **cleanup-D70** merged `3764132` (Round 100 PASS, docs-only, benchmark-neutral; TD-009 done, TD-064/TD-065 candidates); **D50** (living-simulation evaluation + dialogue quality — promotes D13/D22/D21-a; riders D17 + degradation target) merged `8c6950d` (Round 101 PASS, audited `686a110`, branch tip `c4fa97c`); **cleanup-D50** merged `84caeb5` (Round 103 PASS after Round 102 FAIL on an unapproved `src/` comment edit + stale audit quote, remediated; TD-066..TD-071 candidates); **D51** (improvised acts + declarative task conditions) merged `15078dc` (Round 104 PASS, audited `9a25311`, branch tip `3137bbe`); **cleanup-D51** merged `08ad95a` (Round 105 PASS, docs-only, benchmark-neutral; TD-055 done, TD-072..TD-075 candidates); **D52** (affordances + intent resolution) merged `735e0f0` (Round 106 PASS, audited `3b350e9`, branch tip `5891b80`); **cleanup-D52** merged `38a8930` (Round 107 PASS, docs-only, benchmark-neutral; TD-076..TD-079 candidates); **the autonomy roadmap is complete** (D44–D52 + D70, each with its cleanup); **D53** (embedding API and adapter loading — with riders P1-expanded packaging, P4-trimmed worker-only compose, P6a DB user split) merged `0869471` (Round 108 PASS, audited `b103bf3`, branch tip `ca6ba66`); **cleanup-D53** merged `f913a08` (Round 109 PASS, docs-only, benchmark-neutral; TD-080..TD-086 candidates); **D54** (recorded ingress, adapter failures, tick budget — with rider P3-slice conformance kit) merged `042891a` (Round 111 PASS after Round 110 FAIL remediated, audited `fac50f6`, branch tip `0562ada`); **cleanup-D54** merged `399b8ce` (Round 112 PASS, docs-only, benchmark-neutral; TD-087..TD-089 candidates); **D55** (interactive driver profile — host-paced ticks, latency probe, median/p95 tick metric, save/rewind) merged `aa9a805` (Round 113 PASS, audited `a4158f4`, branch tip `ce8b625`); **cleanup-D55** merged `61e5df9` (Round 117 PASS after Rounds 115/116 PARTIAL remediated, docs-only, benchmark-neutral; TD-090..TD-094 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D56** (societal scale mode: off-stage routine, society metrics, provider scale probe — integration roadmap #4, promotes D18 off-stage routine half, rider D17 scale half) merged `d02ff11` (Round 118 PASS, audited `11e034f`, branch tip `c3706ca`); **cleanup-D56** merged `7a22c83` (Round 119 PASS, docs-only, benchmark-neutral; TD-095..TD-102 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D57** (clock granularity for dual mode — integration roadmap #5) merged `617e030` (Round 120 PASS, audited `a24afc2`, branch tip `30d0976`); **cleanup-D57** merged `640688a` (Round 121 PASS, docs-only, benchmark-neutral; TD-103..TD-109 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D58** (multi-client frontends: fan-out, ingress, sessions — integration roadmap #6, promotes D9; D7 not promoted) merged `644654f` (Round 122 PASS, audited `d2e2147`, branch tip `9008f64`); **cleanup-D58** merged `f643903` (Round 123 PASS, docs-only, benchmark-neutral; TD-110..TD-123 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D59** (participant mode: human as first-class participant — integration roadmap #7, promotes D8) merged `d0a4224` (Round 125 PASS after Round 124 FAIL remediated, audited `f6876ca`, branch tip `ce5b83d`); **cleanup-D59** merged `751a751` (Round 126 PASS, docs-only, benchmark-neutral; TD-124..TD-134 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D60** (world geometry adapter, optional — the last integration-roadmap gate, promotes D6) merged `71ed5ed` (Round 127 PASS, audited `c2e1845`, branch tip `bcb0ac7`); **cleanup-D60** merged `db22a3f` (Round 128 PASS, docs-only, benchmark-neutral; TD-135..TD-138 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) — **the integration roadmap (D53 → D60) is complete**. **D61** (tech-debt wave + cleanup-inside-the-gate policy — post-roadmap queue item #1) merged `5f369ca` (Round 129 PASS, audited `d82f7a2`, branch tip `a0cddf3`); **cleanup-D61** merged `79b43ee` (Round 130 PASS, docs-only, benchmark-neutral — 21 TD rows flipped to done, TD-008 deferred to D69, TD-040/052/054 rejected, TD-139..TD-142 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **Owner direction 2026-12-22: a run-quality roadmap (D71 → D77) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Run-quality roadmap" and delegated to the architect — it runs next; the post-roadmap queue (D62 → D63 → D64 → D68 → D69 → D67, D66 a pointer) resumes after it.** **D71** (measurement truth + probe protocol v2 — run-quality roadmap #1) merged `ae24bef` (Round 131 PASS, audited `ffa7f1d`, branch tip `609936b`); **cleanup-D71** merged `31d5aa5` (Round 132 PASS — TD-143 dead-wrapper deletion + register flips, benchmark-neutral; TD-144/TD-145 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D72** (manifest gap closure — run-quality roadmap #2) merged `1b5bbf9` (Round 133 PASS, audited `f262671`, branch tip `c31ade4`); **cleanup-D72** merged `122cee4` (Round 134 PASS — register-only, benchmark-neutral; TD-146/TD-147 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D73** (identity & naming hygiene — run-quality roadmap #3) merged `2ebebc0` (Round 135 PASS, audited `3da590e`, branch tip `8ce22af`; recorded 80-tick pair — **negative naming result**: `id_leakage` 12.3 % → 16.0 %, degraded 5.9 % → 4.4 %); **cleanup-D73** merged `7944e64` (Round 137 PASS after Round 136 PARTIAL remediated — TD-155/TD-156 refs; TD-148..TD-157 candidates, benchmark-neutral). **D74** (question follow-through — run-quality roadmap #4) merged `6935980` (Round 138 PASS, audited `e39e4f3`, branch tip `ed56d0c`; pair: **`answered_lexical@5` 42.7 % → 69.5 %**, `answered_any@5` 52.2 % → 79.0 %, `id_leakage` 16.0 % → 9.3 %, activation count 7; degraded 4.4 % → 6.2 % disclosed); **cleanup-D74** merged `f09aafc` (Round 139 PASS — additive D74 tests + TD-158..TD-164, benchmark-neutral). **D75** (staggered activation: per-tick active budget — run-quality roadmap #5) merged `b538825` (Round 140 PASS, audited `42a84f0`, branch tip `b085fea`; pair: max active 20 → 8, 60/80 ticks at cap 8, tokens 7.70 M → 3.93 M, degraded 6.2 % → 2.3 %, tick p95 40.6 s → 28.6 s; negatives disclosed); **cleanup-D75** merged `56074fd` (Round 141 PASS — additive pacing fallback test + TD-165..TD-171, benchmark-neutral). **D76** (S2 short-horizon social updating — run-quality roadmap #6) merged `32ec76b` (Round 142 PASS, audited `cdb07cb`, branch tip `82b2287`; pair: S2 commits 5/15 → 14/14, `E_EVIDENCE_UNRESOLVED` 9 → 0, but committed `RELATIONSHIP_DELTA` = **0** — negative result recorded); **cleanup-D76** merged `c74b68a` (Rounds 143/144 PASS — S2 fallback test + TD-172..TD-178, benchmark-neutral). **D77** (verification probe at protocol v2 — run-quality roadmap #7) merged `9355b9e` (Round 146 PASS after Round 145 PARTIAL remediated, audited `7a829c6`, branch tip `6a067df`; D71 → D77 close-out: tokens/tick −41 %, lexical answerhood 39 % → 52 %, name validity 0.877 → 0.937, max active 20 → 8, S2 commits 5 → 11; negatives: speech id leakage 19 % → 26 %, `RELATIONSHIP_DELTA` 0, closures 49 → 42); **cleanup-D77** merged `ac2267d` (Round 147 PASS — register-only, TD-179..TD-181 candidates): **the run-quality roadmap (D71 → D77) is complete** (with the autonomy D44–D52+D70 and integration D53–D60 roadmaps). **D62** (tick plumbing truth + prompt/validator consistency — post-roadmap queue) merged `d3d2440` (Round 148 PASS, audited `4b9e61a`, branch tip `3e2c6ee`; `stage_ms`/`conflicts`/`commit_tx_id` real + digest-excluded, conflict tuple end to end, `E_CONTEXT_STALE` live, T7 ownership placed+unplaced, `utterance` alias collapsed; one digest note: the exclude-set change moved the pinned digest once — corrected and recorded); **cleanup-D62** merged `5a99720` (Round 150 PASS after Round 149 PARTIAL remediated — TD-182 line ref; TD-182..TD-189 candidates, benchmark-neutral; the first cleaner pass wrote the stale D77 evidence and the loop re-ran it). **D63** (contract/telemetry compression + module split — post-roadmap queue #3) is the active gate; the post-roadmap queue continues D63 → D64 → D68 → D69 → D67. Roadmaps so far: D44 ✅, D45 ✅, D46 ✅, D47 ✅, D48 ✅, D49 ✅, D70 ✅, D50 ✅, D51 ✅, D52 ✅, D53 ✅, D54 ✅ (plus cleanups). **Owner direction 2026-12-21:** an **integration roadmap** (external engines, embedding vectors, dual-mode drivers) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Integration roadmap" — ordered gates D53 → D54 → D55 → D56 → D57 → D58 → D59 → D60, **executed after the autonomy roadmap**; nothing in it is authorized until the architect promotes each gate into this file. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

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

Gate: D63
Worktree: .worktrees/d63-contract-split
Branch: feature/d63-contract-split
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/d63-contract-split (AUDIT_ANSWERS.md, AUDIT_REPORT.md, CLEANUP_ANSWERS.md, TECH_DEBT.md)
Lifecycle: feature
ImplementerWrite: src/socius_engine, tests, benchmarks/results, docs/engineering, pyproject.toml, Makefile, automation/tests
Baseline: main `5a99720` (cleanup-D62 `5a99720` merged; D63 is post-roadmap queue #3 — behaviour-neutral refactor; queue D63 → D64 → D68 → D69 → D67)

---

---



---

# D63 (active) — Contract/telemetry compression + module split (post-roadmap queue)

**Purpose (post-roadmap queue #3, effort L):** the two heat sinks — `turn.py` (**1,846 lines**) and
`tick_engine.py` (**2,205 lines**) — get split into cohesive units; `AgentTurnReport`'s ~18
hand-listed diagnostics fields become **one structured diagnostics sub-model whose digest exclusion
is by construction**; bare ticket-coded comments in the touched files become "why" comments; the
Polish prompt/domain strings are externalised into one module with **byte-identical rendered
prompts**; and two light static gates land (mypy on the key test helpers; a ratcheted complexity
ceiling). **Behaviour-neutral: identical prompts, identical digests, identical public API.**

**Decisions (architect, 2026-12-23 at promotion):**

- **D63-D1 — split `turn.py` and `tick_engine.py` into cohesive modules, facade intact.**
  `turn.py`: prompt assembly (context-facing turn prep), envelope normalisation
  (`normalise_decision_payload`, `normalise_action_envelope`, `action_field_names`,
  `normalise_dialogue`, the alias/rename helpers) and the validation-repair loop
  (`_repair_instruction`, `_conflict_repair_note`, `transport_cause_text`, `_is_repeat` …) land in
  cohesive modules; **`socius_engine.orchestrator.turn` stays the import surface** (re-export every
  name tests and callers import today; no test-import churn for its own sake). `tick_engine.py`: the
  tick phases (`_adapter_call`, `_ingest_external_rows`/`_external_row`, `_arrival_pass`/
  `_due_arrivals`, `_commit_system2_barrier`, `_turn`, `_ingest_speech_stimuli`, `_ambient_beat`,
  `_routine_records`, `_character_updates`, `_daily_plans`/`_daily_fixture_refs`/`_planner_task_rows`,
  `_signals`/`_graph_version`, `_process_player_dialogues`/`_run_player_action_turn`,
  `_note_conflict`, `_system2_runs_on_tick`, `reset_for_replay`, module helpers) land in cohesive
  modules; **`TickEngine` keeps its name, attributes and method surface** (tests and `api/` call
  them). No behaviour change, no new public API beyond re-exports.
- **D63-D2 — one structured diagnostics sub-model, digest-excluded by construction.** Gather the
  hand-listed diagnostics fields on `AgentTurnReport` (`rejected_attempts`, `dropped_keys`,
  `dropped_key_histogram`, `hoisted_keys`, `hoisted_key_histogram`, `repetitions_blocked`,
  `aliased_key_histogram`, `inferred_type_histogram`, `unwrapped_action_wrapper`, `tone_unknown`,
  `dropped_proposals`, `dropped_proposal_reasons`, `transport_cause`, `finish_reason`,
  `conflict_retry`, `attempted_action_type`, `raw_intent`, `resolved_action`) into one pydantic
  sub-model (e.g. `TurnDiagnostics`) attached as a single field. **Digest exclusion is by
  construction**: `deterministic_digest()` excludes the sub-model as one unit (a single top-level
  exclusion, not a hand-maintained nested name list), so a new diagnostics field is excluded
  automatically — a test proves that; the existing digest pins stay byte-identical. **Serialized
  shape stays flat** (the flat diagnostics keys `metrics.py`/trace readers read via `model_dump()`)
  via a flattening/alias compatibility layer — or, if the implementer chooses a nested shape, every
  consumer is updated in-gate and the schema change is disclosed (prefer flat).
- **D63-D3 — "why" comments in the touched files.** Every comment in the files this gate touches
  that is **only** a ticket reference (e.g. `# D48-T2/E3`, `# X2-T5`) states its reason (the ticket
  id may stay as provenance appended to a reason). A small test guards against bare-ticket-only
  comments in the touched modules; count before/after for the touched files is recorded (no
  repo-wide sweep is required unless it is cheap and clean).
- **D63-D4 — externalise Polish prompt/domain strings into one module** (e.g.
  `domain/prompts_pl.py`): system prompts, hints, repair texts, domain vocabulary (predicates,
  question tokens, day phases, routine kinds, gatekeeper/writer summary templates, …). **Rendered
  prompt text and every event summary stay byte-identical** (the thesis pins Polish excerpts;
  `system_prompt_sha256`, `structured_hint_sha256`, `s2_*`, `mock_context_sha256.*` all unchanged);
  fixture data (`worldgen.py`, `scripted*.py`) moves only if its bytes stay identical.
- **D63-D5 — two light static gates.** (a) `mypy` on the key test helpers: pick the shared helper
  modules (e.g. `tests/conftest.py` plus the most-imported helpers) and type-check them (strict
  where feasible, disclosed) via `[tool.mypy]`/a `make typecheck` target, without loosening the
  `src` strict run; (b) a **ratcheted complexity ceiling**: measure the current maximum function
  complexity (ruff `C901` mccabe or an equivalent AST check), set the ceiling at today's value and
  record the baseline, fail any function above it (per-file ignores only with a reason); wire it
  into `make lint`/`pyproject.toml` (and CI if it runs `make lint`). No existing lint/type rule may
  be weakened.
- **D63-D6 — behaviour-neutral: no prompt change, no digest change.** Manifest pair identical
  (`ab-d63-manifests`, `mock_restamp`, no provider pair — the rendered prompts are byte-identical);
  digests byte-identical (pin tests unchanged); mock summaries re-stamped at the implementation
  commit (`dirty=false`; a refactor may move `wall_s`/`commit`; any functional metric change is
  investigated and disclosed).

## Where this gate starts (read from the tree 2026-12-23, `main` @ `5a99720`)

- `orchestrator/turn.py` **1,846 lines**: top-level `normalise_decision_payload`,
  `normalise_action_envelope`, `action_field_names`, `normalise_dialogue`, `_repair_instruction`,
  `_conflict_repair_note`, `_is_repeat`, `transport_cause_text`, `_parse_failure_detail`,
  `_conflict_detail`, plus the `TurnRunner`/player-validation classes; 34 Polish-char lines.
- `orchestrator/tick_engine.py` **2,205 lines**: `TickEngine` with ~35 methods across the phases
  listed above, plus 8 module-level helpers (`_tick_occurred_at`, `_external_payload`,
  `_adapter_failure`, `_timeout_failure`, `_coerce_ambient_beat_list`, `_fixture_ambient_beats`,
  `_default_ambient_beats`, `_normalise_target_ids`).
- `domain/decision.py` `AgentTurnReport` carries ~36 fields, ~18 of them diagnostics (listed in
  D2); `deterministic_digest()`'s exclude dict carries a hand-listed nested `__all__` set (D34-T3,
  D41, D43, D51, D52, D62 entries) — the hand-maintained list D2 replaces by construction; D62
  added `stage_ms`/`conflicts`/`commit_tx_id` as top-level exclusions.
- **286 ticket-coded comment lines** in `src/socius_engine` (grep `# … (Dnn|T+n|M+n|X2|E+n)`);
  **19 files / 202 lines carry Polish characters** (top: `worldgen.py` 59, `turn.py` 34,
  `predicates.py` 21, `synthesizer.py` 19, `ontology.py` 18, `scripted_inference.py` 12,
  `context_builder.py` 9, `gatekeeper.py` 8).
- Static gates today: `[tool.ruff]` target py311, line-length 100 (no complexity rule);
  `[tool.mypy] strict = true` over `src` (98 files; tests not type-checked);
  `make lint` / `make typecheck` / `make audit` in the `Makefile`.
- Pins to keep byte-identical: digest pins (`test_d54_recorded_ingress.py`,
  `test_d57_clock_granularity.py`, `test_d62_tick_truth.py`, `tests/e2e/test_determinism.py`),
  prompt/manifest pins (`test_prompt_manifest.py`), `test_context_builder.py`, `test_d38_render.py`,
  D73 summary-string pins (`test_d73_identity_naming.py`), `test_synthesizer.py`,
  `test_d41_decision_contract.py`, `test_envelope_normalisation.py`, `test_d55_*`, `test_d56_*`,
  `tests/unit/test_queries.py` / `test_d37_graph_units.py` (static Cypher parity).

## D63-T1. The split (D1)

`turn.py` and `tick_engine.py` split into cohesive modules with the public import surface and
`TickEngine` method surface preserved (facades/re-exports); no behaviour change — the full suites
prove it; the evidence names every new module and its responsibility.

## D63-T2. Diagnostics sub-model with exclusion by construction (D2)

`TurnDiagnostics` sub-model; one digestion exclusion; a field added to the model is excluded
automatically (test); digest pins byte-identical; serialized report shape flat (or the nested choice
disclosed with consumers updated); `metrics.py` reads the diagnostics unchanged.

## D63-T3. Polish strings module + "why" comments (D3–D4)

The strings module with byte-identical rendered prompts (manifest hashes identical; tests); the
ticket-comment sweep in the touched files with before/after counts and the bare-ticket guard test.

## D63-T4. Static gates (D5)

mypy on the key test helpers; the complexity ceiling measured, recorded, enforced in `make lint`
(ratchet, no weakened rule).

## D63-T5. Evidence, manifest, re-stamp, suites (D6)

Manifest pair identical → `mock_restamp`; mock re-stamp at the implementation commit (`dirty=false`,
what moved recorded); `AUDIT_ANSWERS.md` A1–A10; ruff/mypy/suites/`make audit` 0 fail/scope OK.

## Evidence format for this gate

- **A1** the module split (module map, preserved import surface, `TickEngine` surface) + suites;
- **A2** `TurnDiagnostics` + exclusion by construction (the added-field test) + byte-identical
  digest pins + serialized shape decision;
- **A3** the Polish strings module + byte-identical prompt/manifest hashes + fixture-bytes note;
- **A4** the "why" comments sweep (counts before/after, the bare-ticket guard);
- **A5** static gates: mypy on the test helpers; complexity baseline + ceiling + enforcement;
- **A6** manifest pair identical → `mock_restamp` + re-stamp diff;
- **A7** no-regression suites/lint/mypy/audit + the pins;
- **A8** honest reading (what moved; what deliberately did not — behaviour, prompts, digests, API);
- **A9** scope boundary (`check-role-scope.sh`, no D64+ scope, no new deps);
- **A10** tech-debt observations (not fixed in-gate).

## Out of scope

Behaviour changes; prompt/schema/hint text changes; new metrics or features; thresholds; the D64
testing-depth work (property tests, cassettes, coverage ratchet); D68/D69/D67; changing fixture
bytes; a repo-wide ticket-comment sweep beyond the touched files (unless cheap and clean); new
dependencies.

## Definition of done

A1–A10 hold; `turn.py` and `tick_engine.py` are cohesive module sets behind their unchanged public
surfaces; one `TurnDiagnostics` sub-model excluded from the digest by construction with
byte-identical digest pins; the Polish strings module renders byte-identical prompts; ticket-coded
comments in the touched files state their reasons; the two static gates are wired and green; the
manifest is identical (`mock_restamp`) and the mock re-stamp recorded; suites/lint/mypy/`make audit`
green; the auditor's PASS is the only thing that closes D63.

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
| D61 tech-debt wave + cleanup-inside-the-gate policy (post-roadmap queue #1) | Round 129 | accepted; merged `5f369ca` — `CleanupAllowance:` gate header + `check-role-scope.sh` enforcement (declared ∩ gate-touched, deletions/dedupe/rename only, ≤40 lines) + 4 workflow-script cases + WORKFLOW prose; verified TD wave (7 dead-code + 8 dead-test deletions, TD-034/043/014/015 decisions, each with a revert test); TD-010b DOCX freshness by sha256 digest in `DOCX_NOTES.md` + `tests/unit/test_audit_repo.py`; TD-044 repo-wide AST inline-Cypher scan with the explicit 27-literal/4-file allow-list + negative tests; activation-evidence sentence in WORKFLOW (mirrored in the TASKS header); manifest identical → `mock_restamp` (only `commit`/`wall_s` moved); D61 activation count 0 (negative result, per the new policy); unit/contract/e2e `1378 passed`, integration+concurrency `199 passed`, workflow-script tests green | archive |
| cleanup-D61 | Round 130 | accepted; merged `79b43ee` — docs-only TD-register flip (21 rows done, TD-008 deferred, TD-040/052/054 rejected, TD-139..TD-142 candidates), benchmark-neutral | archive |
| D71 measurement truth + probe protocol v2 (run-quality roadmap #1) | Round 131 | accepted; merged `ae24bef` — add-only instruments (`id_leakage` regex verbatim+S2, `answerhood` v2 lexical/any + reply-is-question + tick distance + horizon disclosure, honest `dialogue` sample via harness-only target query + `sample_selection`, `society.fairness`, thread/honesty/address extras, roster via `scenario_roster`), `--system2-every` + S2 call/skip counters, matrix pooling; recorded probe v2 (seeds 42/43, **36/40 ticks**, serial `workers=1` — host Neo4j Community cannot CREATE DATABASE, `--batch-size 16`, `--pause 0`, `--system2-every 5`, budget 2.6 M/arm → budget stop `incomplete=true`/`budget_ok=false` honest), baseline numbers: id leakage 19.9 %/18.1 % of utterances (46/231, 35/193), 4/4 S2 summaries leak in s43, horizon-window questions 21/82 · 18/101 (w5), `silent_agents=0` (measured zero), activation count 45/48 new leaf keys populated; manifest identical → `mock_restamp`; unit/contract/e2e `1388 passed`, integration+concurrency `199 passed` | archive |
| cleanup-D71 | Round 132 | accepted; merged `31d5aa5` — TD-143 dead private helper `_social_threads` deleted + revert test, register flips, benchmark-neutral | archive |
| D72 manifest gap closure (run-quality roadmap #2) | Round 133 | accepted; merged `1b5bbf9` — `tools/prompt_manifest.py` `MANIFEST_VERSION = 2` + deterministic `behaviour_sha256` over the named activation/S2-cadence/think-clock knobs (read from their defining modules), one Event node + `KNOWS`-with-props edge + `recent_events` row in `_mock_context` so `ZDARZ`/`_event_lines` and `KRAW` render paths move `mock_context_sha256`, `evaluate_eligibility` reports a moved `behaviour_sha256` as `pair_required` (schema-only and mock-context pins stay green); new-tool manifest pair byte-identical (`mock_restamp`, no provider pair; bytes differ from D71 by the tooling change, disclosed); no `src/` change, no re-stamp; unit/contract/e2e `1406 passed`, integration+concurrency `199 passed` | archive |
| cleanup-D72 | Round 134 | accepted; merged `122cee4` — register/evidence-only, benchmark-neutral (TD-146/TD-147 candidates) | archive |
| D73 identity & naming hygiene (run-quality roadmap #3) | Round 135 | accepted; merged `2ebebc0` — names beside resolvable keys in all six context render sites, Polish name-based id-free narrative summaries, worldgen 200 unique Polish first names + localised locations (RNG order preserved, `scale-20.json` regenerated, `demo_v1.json` untouched); recorded 80-tick pair (`scale-20-42`, 80/80 ticks, batch 16, pause 0, s2 every 5, 7.56M→7.02M tokens, `DeepSeek-V4.1-Flash`, `dirty=false`): degraded **5.90 % → 4.43 %**, **`id_leakage` 12.33 % → 16.03 % (WORSE — negative naming result recorded)**, `name_match_ratio` 0.9062 → 0.8905, closures 48/56 → 45/54, activation count 1; manifest `pair_required` (8 changed hashes), `behaviour_sha256` unchanged; unit/contract/e2e `1421 passed`, integration+concurrency `199 passed` | archive |
| cleanup-D73 | Round 137 | accepted; merged `7944e64` — Round 136 PARTIAL remediated (TD-155/156 refs), additive TD-157 repair-hint test, TD-148..TD-157 candidates, benchmark-neutral | archive |
| D74 question follow-through (run-quality roadmap #4) | Round 138 | accepted; merged `6935980` — shared question predicate (`domain/questions.py`), bounded `PYTANIA` block for unanswered directed questions + pinned prompt clause, PRIVATE never surfaced, reply-predicate closure; manifest `pair_required` (7 hashes), `behaviour_sha256` unchanged; recorded 80-tick pair: questions 335→190, `answered_any@5` 52.2 %→79.0 %, `answered_lexical@5` 42.7 %→69.5 %, `tick_distance@5` replies at 1 (138), `id_leakage` 16.03 %→9.31 %, degraded 4.43 %→6.21 % (disclosed), closures 45/54→43/55, activation count 7; unit/contract/e2e `1527 passed`, integration+concurrency `199 passed` | archive |
| cleanup-D74 | Round 139 | accepted; merged `f09aafc` — additive D74 merge/target tests, TD-158..TD-164 candidates, benchmark-neutral | archive |
| D75 staggered activation: per-tick active budget (run-quality roadmap #5) | Round 140 | accepted; merged `b538825` — `Settings.cognitive_budget` / scheduler default **8** (validated), deterministic capped activation with deferred `budget_capped` + D56 routine records, `ab_external` passes/records `--cognitive-budget` + `activation_scheduler` block, `bench` ablation keeps 10,000; manifest pair moved **only `behaviour_sha256`** (`pair_required`); recorded 80-tick pair: active max 20→8 (60/80 at cap), tokens 7.70 M→3.93 M, degraded 6.21 %→2.25 %, tick p95 40.6 s→28.6 s, closures 43→35, `answered_lexical@5` 69.5 %→65.3 %, `id_leakage` 9.3 %→14.9 % (negatives disclosed), activation count 60; unit/contract/e2e `1565 passed`, integration+concurrency `199 passed` | archive |
| cleanup-D75 | Round 141 | accepted; merged `56074fd` — additive pacing fallback test, TD-165..TD-171 candidates, benchmark-neutral | archive |
| D76 S2 short-horizon social updating (run-quality roadmap #6) | Round 142 | accepted; merged `32ec76b` — S2 context payload/scope/evidence contract (visible to `json_schema` providers) + `S2_SYSTEM_PROMPT` clause, per-kind S2 diagnostics (`committed_by_kind`, calls/skipped/rejected); manifest `pair_required` (3 S2 hashes), `behaviour_sha256` unchanged; recorded 80-tick pair: S2 calls 15→14, committed 5→14, rejected 10→0 (`E_EVIDENCE_UNRESOLVED` 9→0), committed kinds all `REFLECTION`; **`RELATIONSHIP_DELTA` 0 / `relationship_deltas` 0 — negative result recorded**; degraded 2.25 %→1.55 %, closures 35/49→40/52, `answered_lexical@5` 65.3 %→63.2 %, S2 id leakage 1/5→9/14 (disclosed); unit/contract/e2e `1586 passed`, integration+concurrency `199 passed` | archive |
| cleanup-D76 | Rounds 143/144 | accepted; merged `c74b68a` — additive S2 `UNKNOWN`-kind fallback test + TD-172..TD-178, benchmark-neutral (Round 143 → re-audit Round 144 on the allowlist quirk) | archive |
| D77 verification probe at protocol v2 (run-quality roadmap #7 — closes the roadmap) | Round 146 (Round 145 PARTIAL remediated) | accepted; merged `9355b9e` — measurement only; post arms 40/40 ticks × seeds 42/43 (batch 16, pause 0, s2 every 5, budget 8, 1.67 M / 1.81 M tokens, serial) vs D71 baseline (36/40 ticks); close-out: tokens/tick 73,689 → 43,437 (−41 %), degraded 3.91 % → 3.56 %, `id_leakage` speech 19.10 % → 25.98 % (worse), S2 id leakage 4/5 → 1/11, `name_match_ratio` 0.877 → 0.937, `answered_lexical@5` 39.3 % → 52.2 %, `answered_any@5` 46.5 % → 60.0 %, active max 20 → 8 (51/80 ticks at cap), closures 49 → 42 (precision 0.84 → 0.72), S2 commits 5 → 11 (10 REFLECTION + 1 TASK_CREATION, `RELATIONSHIP_DELTA` 0 negative); feature-firing 4/4 (D76 partial); confound (uncapped baseline) disclosed; manifest identical (no re-stamp) | archive |
| cleanup-D77 | Round 147 | accepted; merged `ac2267d` — register-only (TD-179..TD-181 candidates), benchmark-neutral | archive |
| D62 tick plumbing truth + prompt/validator consistency (post-roadmap queue) | Round 148 | accepted; merged `d3d2440` — `TickReport.stage_ms` (5 disclosed stages) / `conflicts` (guard-sorted real counts) / `commit_tx_id` (deterministic tick commit-group identity) filled and digest-excluded (+ equality/replay tests; the exclude-set change moved the pinned D54 digest once, corrected and recorded); conflict `(guard,node,expected,actual[,holder])` end to end per guard kind (`G3`/`G4`,`lease`,`node_cas`,`task_settled_guard`,`condition_*`) + `G7_read_lease`; `E_CONTEXT_STALE` live via `expected_graph_version`; `T7_item_claim` sets owner_key/owner_id/visibility='OWNER' for placed **and** unplaced claims; duplicate `utterance` fallback removed; D48-E11 verified; manifest identical → `mock_restamp`; unit/contract/e2e `1612 passed`, integration+concurrency `199 passed` | archive |
| cleanup-D62 | Round 150 | accepted; merged `5a99720` — Round 149 PARTIAL remediated (TD-182 ref `:626 → :623,642-643`), TD-182..TD-189 candidates, benchmark-neutral | archive |
| D63 contract/telemetry compression + module split (post-roadmap queue) | — | active | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

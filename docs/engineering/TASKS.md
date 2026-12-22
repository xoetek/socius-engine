# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. **Every gate's evidence states whether the gate's own feature actually fired in the recorded sample, as a count; a zero is recorded as a negative result, not a caveat.** "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 merged; D47 active (owner pass 2026-12-20).** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** merged `d4838f3` (Round 90 PASS, docs-only, benchmark-neutral; TD-050/TD-051/TD-052 candidates); **D47** (narrator-authored plans + D11/D15 riders + CI cost-hygiene rider) merged `4b95ba7` (Round 91 PASS, audited `3e48d3d`, branch tip `3e48d3d`); **cleanup-D47** merged `b0fb8d5` (Round 93 PASS, docs-only, benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit, remediated by conductor sync + Round 93); **D48** (typed world effects — autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) merged `b61f5b0` (Round 94 PASS, audited `142f332`, branch tip `e072d48`); **cleanup-D48** merged `5115742` (Round 95 PASS, docs-only, benchmark-neutral; TD-055..TD-057 candidates); **D49** (movement realism — autonomy roadmap #6, promotes D5) merged `93a2338` (Round 96 PASS, audited `b4af883`, branch tip `e24f5de`); **cleanup-D49** merged `7cd1801` (Round 97 PASS, docs-only, benchmark-neutral; TD-058..TD-063 candidates); **D70** (provider-run efficiency — V1 prompt-diff classifier, V4 matrix workers, V5 budgets + degraded-rate reporting, V6 eligibility rule, V3 pre-run procedure, riders R-a/R-b) merged `450f920` (Round 99 PASS, audited `fefbb82`, branch tip `d1dca16`); **cleanup-D70** merged `3764132` (Round 100 PASS, docs-only, benchmark-neutral; TD-009 done, TD-064/TD-065 candidates); **D50** (living-simulation evaluation + dialogue quality — promotes D13/D22/D21-a; riders D17 + degradation target) merged `8c6950d` (Round 101 PASS, audited `686a110`, branch tip `c4fa97c`); **cleanup-D50** merged `84caeb5` (Round 103 PASS after Round 102 FAIL on an unapproved `src/` comment edit + stale audit quote, remediated; TD-066..TD-071 candidates); **D51** (improvised acts + declarative task conditions) merged `15078dc` (Round 104 PASS, audited `9a25311`, branch tip `3137bbe`); **cleanup-D51** merged `08ad95a` (Round 105 PASS, docs-only, benchmark-neutral; TD-055 done, TD-072..TD-075 candidates); **D52** (affordances + intent resolution) merged `735e0f0` (Round 106 PASS, audited `3b350e9`, branch tip `5891b80`); **cleanup-D52** merged `38a8930` (Round 107 PASS, docs-only, benchmark-neutral; TD-076..TD-079 candidates); **the autonomy roadmap is complete** (D44–D52 + D70, each with its cleanup); **D53** (embedding API and adapter loading — with riders P1-expanded packaging, P4-trimmed worker-only compose, P6a DB user split) merged `0869471` (Round 108 PASS, audited `b103bf3`, branch tip `ca6ba66`); **cleanup-D53** merged `f913a08` (Round 109 PASS, docs-only, benchmark-neutral; TD-080..TD-086 candidates); **D54** (recorded ingress, adapter failures, tick budget — with rider P3-slice conformance kit) merged `042891a` (Round 111 PASS after Round 110 FAIL remediated, audited `fac50f6`, branch tip `0562ada`); **cleanup-D54** merged `399b8ce` (Round 112 PASS, docs-only, benchmark-neutral; TD-087..TD-089 candidates); **D55** (interactive driver profile — host-paced ticks, latency probe, median/p95 tick metric, save/rewind) merged `aa9a805` (Round 113 PASS, audited `a4158f4`, branch tip `ce8b625`); **cleanup-D55** merged `61e5df9` (Round 117 PASS after Rounds 115/116 PARTIAL remediated, docs-only, benchmark-neutral; TD-090..TD-094 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D56** (societal scale mode: off-stage routine, society metrics, provider scale probe — integration roadmap #4, promotes D18 off-stage routine half, rider D17 scale half) merged `d02ff11` (Round 118 PASS, audited `11e034f`, branch tip `c3706ca`); **cleanup-D56** merged `7a22c83` (Round 119 PASS, docs-only, benchmark-neutral; TD-095..TD-102 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D57** (clock granularity for dual mode — integration roadmap #5) merged `617e030` (Round 120 PASS, audited `a24afc2`, branch tip `30d0976`); **cleanup-D57** merged `640688a` (Round 121 PASS, docs-only, benchmark-neutral; TD-103..TD-109 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D58** (multi-client frontends: fan-out, ingress, sessions — integration roadmap #6, promotes D9; D7 not promoted) merged `644654f` (Round 122 PASS, audited `d2e2147`, branch tip `9008f64`); **cleanup-D58** merged `f643903` (Round 123 PASS, docs-only, benchmark-neutral; TD-110..TD-123 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D59** (participant mode: human as first-class participant — integration roadmap #7, promotes D8) merged `d0a4224` (Round 125 PASS after Round 124 FAIL remediated, audited `f6876ca`, branch tip `ce5b83d`); **cleanup-D59** merged `751a751` (Round 126 PASS, docs-only, benchmark-neutral; TD-124..TD-134 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D60** (world geometry adapter, optional — the last integration-roadmap gate, promotes D6) merged `71ed5ed` (Round 127 PASS, audited `c2e1845`, branch tip `bcb0ac7`); **cleanup-D60** merged `db22a3f` (Round 128 PASS, docs-only, benchmark-neutral; TD-135..TD-138 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) — **the integration roadmap (D53 → D60) is complete**. **D61** (tech-debt wave + cleanup-inside-the-gate policy — post-roadmap queue item #1) merged `5f369ca` (Round 129 PASS, audited `d82f7a2`, branch tip `a0cddf3`); **cleanup-D61** merged `79b43ee` (Round 130 PASS, docs-only, benchmark-neutral — 21 TD rows flipped to done, TD-008 deferred to D69, TD-040/052/054 rejected, TD-139..TD-142 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **Owner direction 2026-12-22: a run-quality roadmap (D71 → D77) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Run-quality roadmap" and delegated to the architect — it runs next; the post-roadmap queue (D62 → D63 → D64 → D68 → D69 → D67, D66 a pointer) resumes after it.** **D71** (measurement truth + probe protocol v2 — run-quality roadmap #1) merged `ae24bef` (Round 131 PASS, audited `ffa7f1d`, branch tip `609936b`); **cleanup-D71** is the active cleanup gate; the run-quality roadmap continues **D72** → D77, then the post-roadmap queue (D62 → D63 → D64 → D68 → D69 → D67) resumes. Roadmaps so far: D44 ✅, D45 ✅, D46 ✅, D47 ✅, D48 ✅, D49 ✅, D70 ✅, D50 ✅, D51 ✅, D52 ✅, D53 ✅, D54 ✅ (plus cleanups). **Owner direction 2026-12-21:** an **integration roadmap** (external engines, embedding vectors, dual-mode drivers) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Integration roadmap" — ordered gates D53 → D54 → D55 → D56 → D57 → D58 → D59 → D60, **executed after the autonomy roadmap**; nothing in it is authorized until the architect promotes each gate into this file. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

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

Gate: D71
Worktree: .worktrees/chore-d71
Branch: chore/d71
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d71 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
ImplementerWrite: —
Merge commit: ae24bef
Closed: 2026-12-22 — D71 accepted and merged (Round 131 PASS); cleanup-D71 now open
Baseline: main `ae24bef` (D71 merged; cleanup-D61 `79b43ee` merged; D72 is the next gate after cleanup-D71; run-quality roadmap continues D72 → D77; post-roadmap queue D62 → D67 resumes after D77)

---

---



---

# D71 (active) — Measurement truth + probe protocol v2 (run-quality roadmap #1)

**Owner direction (2026-12-22):** improve the next recorded provider runs — the run-quality roadmap
(D71 → D77) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Run-quality roadmap" and delegated to the
architect. **This gate fixes the instruments and records the baseline probe; it changes no prompt, no
fixture, no behaviour.** The rating of the recorded runs (D50–D56) and the independent surveyor
reference are summarised in the roadmap section.

**Decisions (architect, 2026-12-22 at promotion):**

- **D71-D1 — instruments first, add-only.** New keys in `benchmarks/harness/metrics.py` /
  `ab_external.py`; **no existing key, value or shape changes**:
  - **`id_leakage`** beside `engine_vocabulary` (`metrics.py:681-696`): a regex over the **verbatim**
    utterance text (not the normalised tokens) catching `agent_0011`, `agenta 0019`, `agenta_0019`,
    `loc_0003`, `item_0002`, `t_seed_debt`, `a:`/`l:`/`i:`/`t:` handles; the same scan over committed
    S2 summaries (`s2.committed[*].summary` — the recorded D56 reflection contains `loc_0000`).
    (Today's `leakage_ratio: 0.0` only matches 21 literal words — that number is a mis-report for
    the id-leakage question.)
  - **`answerhood` v2** (additive beside `answered_5/15`): `answered_any` (the current proximity
    rule), `answered_lexical` (content-token/bigram overlap between question and reply, stopword-
    stripped, the rule disclosed), `reply_was_question` count, the tick-distance distribution, and
    `questions_in_horizon_window` (questions in the final `window` ticks — structurally
    unanswerable — disclosed rather than silently denominated).
  - **`dialogue` sample honesty**: a **harness-only** read query
    `graph/cypher/read/recent_events_targets.cypher` (do **not** touch `recent_events.cypher` — it is
    on the S1 prompt path) so `target` is populated; add a `sample_selection` descriptor
    (`kind_filter`/mixed, `window`, `limit_per_agent`, `cap`, `order`), a per-row `event_key` and
    `in_degeneracy_corpus`; keep the mixed horizon slice but label it honestly and (optionally) add a
    speech-only list.
  - **`society.fairness`** (a new sibling block — **not** inside `speech`, whose dict is pinned):
    `agents_silent` (roster minus speakers), `speech_share_max/min`, `speech_entropy_normalised`.
    The roster arrives via `scenario_effects` (a `scenario_roster` helper; no new function
    parameters); without a roster the block is honestly `None`/empty.
  - **`evaluation` extras**: `threads_with_a_commit`, `thread_span_ratio` (span / run length),
    `claims_with_matching_closure`, `claims_with_failed_transition` (message-level honesty against
    `task_transitions`), `name_match_ratio` / `unresolvable_address_ratio` (vocative vs target
    roster name; the stem-prefix rule disclosed, e.g. first 4 chars, Polish vocative tolerated), and
    `distinct_first_content_token_ratio` beside the opener ratio (skip a leading vocative).
- **D71-D2 — `--system2-every` + S2 counters.** Add the flag to `ab_external.py` (default 10), pass
  it to `MemorySynthesizer(every_n_ticks=…)`, echo it in the summary; record `s2.calls` /
  `s2.skipped` (the D56 summary cannot tell a skipped S2 call from a committed one).
- **D71-D3 — matrix aggregate plumbing.** Extend `_EVALUATION_METRIC_KEYS` / `_METRICS_METRIC_KEYS`
  / pooled counts so the new keys pool across arms; add `answerhood` / `fairness` aggregation
  (counts summed, ratios recomputed; a pooled `silent_agents` count). Keep the honest `None`
  handling for summaries that predate a key.
- **D71-D4 — recorded probe at protocol v2 (measurement gate).** One recorded 20-agent probe:
  **2 seeds (42, 43)**, **40 ticks (2 world-days)** via `--matrix` (the CLI has no `--seeds` list),
  `--batch-size 16` (repo default, not 4), `--pause 0`, `--system2-every 5`, `--workers 2` **with two
  pre-provisioned per-arm databases** (nothing in-repo creates a database — provision them on the
  host; if that is not possible, run serial with the reason recorded per V6) and a declared budget
  of **≤ 2.6 M tokens per arm (≤ 5.2 M total)** with the stop rule and honest
  `budget_ok`/`incomplete`; report `batch_size`, rounds, per-round latency and TTFT. The recorded
  summary/matrix goes under `benchmarks/results/external/d71-scale-probe/`.
- **D71-D5 — no prompt change, no thresholds.** D71 moves no prompt/fixture/schema — the manifest
  pair is identical (`mock_restamp`); the recorded probe is the exercise of a measurement gate (V6
  rule 3), not a prompt pair. No quality threshold is attached to any number; the **feature-activation
  count** for this gate is the number of new metric keys populated in the recorded probe (a count,
  not an adjective), and any key that stays zero/None is recorded as a negative result.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `79b43ee`, surveyor reference)

- `metrics.py:149-171` `ENGINE_VOCABULARY` is a 21-literal frozenset matched by exact token equality
  (`:658-659`); the only `re.compile` in the module is `_POINTER_RE` (`:235`) — `agent_0011`,
  `agenta 0019`, `agenta_0019`, `loc_*`, `item_*`, `t_*` are invisible; `leakage_ratio: 0.0` in both
  D56 summaries is correct for its own definition and measures nothing about ids.
- `answerhood_from_reports` (`metrics.py:904-981`): a **"reply"** is the first committed `SPEAK_TO`
  with `candidate.speaker == question.addressee ∧ candidate.addressee == question.speaker ∧
  question.tick < candidate.tick <= question.tick + window` (`:924-944`) — no lexical or topic test,
  no check that the reply is not itself a question; the question predicate (`:894-901`) fires on `?`
  or a token in `QUESTION_TOKENS` (`:196-215`). Verified mis-counts: a statement containing `gdzie`
  logged as an unanswered question (D56 s42 `unanswered_examples[4]`), a question counted as an
  answer (diag trace tick 11), and last-tick questions unanswerable by construction (8 of 13 in the
  12-tick diag run).
- The summary `dialogue` sample is built from **graph events** (`ab_external.py:762-779` →
  `repo.recent_events` → `recent_events.cypher`), takes the 12 highest-tick rows (`[-12:]`),
  mixes kinds (`dialogue/movement/task_update/observation/reflection`) and never fills `target`
  (`recent_events.cypher` does not select a target; Event nodes have no `target_key` property — the
  target is a `PARTICIPATED_IN {role:'listener'}` edge).
- `society_from_reports` (`metrics.py:1987-2135`) has no roster and no `agents_silent`; the roster
  is available in `ab_external.py` (`roster = [agent.key for agent in fixture.agents]` ~`:611`,
  fixture path already passed to `_summary_metrics`); `scenario_effects` already reads
  `world["agents"]`.
- `--system2-every` does not exist in `ab_external.py` (argparse ~`:2445-2545`); `every_n_ticks=10`
  is hardcoded (~`:696`); matrix spec keys are `{arm,out,s2,planner,seed,ticks,context_tokens,database}`
  (~`:848-851`); `arm_database()` derives `f"{base}__{slug}"` and `_matrix_entries` refuses two arms
  sharing a DB when `workers > 1` (~`:1032-1036`); D56's spec pinned `"database": "neo4j"` for both
  arms, legal only at `workers == 1`.
- Pins to respect: `tests/unit/test_ab_metrics.py:752-809` asserts the whole `degeneracy` dict equality
  (extend with the new keys); `tests/unit/test_d56_society_metrics.py:268,398` assert `society["speech"]`
  equality (put fairness in a sibling block); `test_ab_external.py:1614-1720` uses `<=` (new summary
  keys safe); `tests/unit/test_d56_ab_scale.py:303` lists the flags.

## D71-T1. The instrument fixes (D71-D1)

`id_leakage`, `answerhood` v2, `dialogue` sample honesty + the harness-only target query,
`society.fairness`, the `evaluation` extras, `distinct_first_content_token_ratio`; the roster via
`scenario_effects`; new unit tests on synthetic reports (leakage catches `agent_0011`/`agenta 0019`
and not `tick`; answerhood lexical vs any on a synthetic Q/A pair + horizon disclosure; fairness
with a 20-key roster; thread-commit; address validity; opener ratio).

## D71-T2. `--system2-every` + S2 counters + matrix pooling (D71-D2/D3)

The flag + summary echo + `s2.calls`/`s2.skipped`; the aggregate plumbing for the new keys.

## D71-T3. Recorded probe at protocol v2 (D71-D4)

The matrix spec + command + declared budget; the committed summary/matrix under
`benchmarks/results/external/d71-scale-probe/`; the evidence reports budget used vs declared,
`batch_size`, rounds/per-round latency, TTFT, and the new quality block with honest zeros/None.

## D71-T4. Evidence, manifest, suites

Manifest pair identical (`benchmarks/results/external/ab-d71-manifests/`, `mock_restamp`), mock
re-stamp only if the audit's stamp rule requires it; ruff/mypy/suites/`make audit` 0 fail/scope OK.

## Evidence format for this gate

`AUDIT_ANSWERS.md` answers, each with **claim + `file:line` + test name + command + output**:
- **A1** `id_leakage` (regex, verbatim text, S2 summaries) + the D56-in-data check (it flags the
  recorded `agenta 0019` / `agent_0011`);
- **A2** `answerhood` v2 keys + synthetic tests + the horizon disclosure;
- **A3** `dialogue` sample honesty + harness-only target query + `sample_selection` (and that
  `recent_events.cypher` was not touched);
- **A4** `society.fairness` + `evaluation` extras + roster via `scenario_effects` + the undocumented or
  implicit cases (`None` for bench without a roster);
- **A5** `--system2-every` + S2 counters + matrix pooling;
- **A6** the recorded probe: command, budget used vs declared, `budget_ok`/`incomplete`, results,
  rounds/latency/TTFT, the new quality block, the **activation count** (new keys populated) and the
  negative results;
- **A7** honest reading (what the new metrics do and do not measure; no thresholds; the baseline
  numbers are a baseline, not a verdict);
- **A8** scope boundary (`check-role-scope.sh`, no D72+ scope, no new deps);
- **A9** digest/back-compat (no digest change; `recent_events.cypher` untouched; existing keys
  unchanged — the two pinned shapes extended, not weakened);
- **A10** tech-debt observations (not fixed in-gate).

## Out of scope

Any prompt/fixture/schema change (D73–D76 own those); the manifest-gap gate (D72); the behaviour
changes (D73 identity/naming, D74 questions, D75 staggered activation, D76 S2 contract); changing
the existing metric definitions or keys; changing `recent_events.cypher`; new dependencies; a
provider pair for prompts (manifest-neutral); thresholds on any quality number.

## Definition of done

A1–A10 hold; every instrument hole above is fixed add-only and tested; `--system2-every` and the S2
counters exist; the matrix aggregate pools the new keys; a recorded 40-tick 2-seed 20-agent probe at
protocol v2 (`--batch-size 16`, `--pause 0`, `--system2-every 5`, `--workers 2` with two per-arm DBs
or serial with the recorded reason, budget ≤ 2.6 M/arm honest) is committed with the new quality
block and honest zeros; manifest unchanged (`mock_restamp`); `make audit` 0 fail; the auditor's PASS
is the only thing that closes D71.


### D71 BLOCKED triage (architect, 2026-12-22) — environment-only, choice: sync-main

- **Handoff.** Implementer `Status: BLOCKED` at 21:38Z: `git merge main` in the role sandbox failed
  on `docs/engineering/BACKLOG.md` and `docs/engineering/TASKS.md` (`Operation not permitted`;
  `.pi/local-sandbox.json` `filesystem.denyWrite` lists the architect-owned contract files). Cause:
  the architect committed `18a088c` (docs-only — `D63` restored in the queue order) to `main` while
  the D71 implementer was running. No conflict, no source change, no implementer edit to those files.
- **Decision: sync-main** (the implementer offered sync-main / defer / revert). The architect merges
  `main` (`18a088c` + this triage commit) into `feature/d71-measurement-truth` outside the role
  sandbox and flips the evidence `Status` `BLOCKED → READY_FOR_AUDIT` with a triage note; **no waiver,
  no scope change, no defer, no revert**. Commit range: branch `70d7f7d` + the sync merge commit on
  `feature/d71-measurement-truth`; `main` `18a088c` + this commit.
- **Missing evidence.** None — instruments, tests, manifest pair, the recorded probe (36/40 ticks per
  arm; the budget stop is honest `incomplete=true`/`budget_ok=false`), the mock re-stamp and A1–A10
  are committed by the implementer; the auditor re-runs the post-merge suites/audit.
- **Void condition.** If the sync merge introduces any non-docs difference or a conflict, or the
  auditor finds a post-merge tree difference beyond `docs/engineering/{TASKS,BACKLOG}.md` and the
  evidence file — none expected (`git diff 18a088c..HEAD` docs-only).
- **Lesson (architect, for the housekeeping note).** Do not advance `main` while a role is in flight:
  an advance touching the architect-owned contract files cannot be merged by the implementer
  sandbox. Docs-only follow-ups wait for the merge/housekeeping commit.

---

## D71 acceptance and merge record (architect, Round 131) — run-quality roadmap #1

**Auditor verdict.** `AUDIT_REPORT.md` Round 131 (`Gate: D71`), audited commit
`ffa7f1dbd1222934ecc5bb6870051b9da0a81be6`, branch tip
`609936baa267c9d11025df0e425bb60843f9af8d` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`; 21 files,
no prompt/fixture/schema/digest change (manifest identical → `mock_restamp`).

**Blocked handoff and triage (records closed).** The implementer reported `Status: BLOCKED` at 21:38Z
because its sandboxed `git merge main` could not write the architect-owned
`docs/engineering/{TASKS,BACKLOG}.md` after the architect's docs-only `18a088c`; triaged as
**sync-main** (no waiver/scope change/defer/revert) — `main` merged into the branch outside the role
sandbox (`b5bfac4`), evidence status flipped `BLOCKED → READY_FOR_AUDIT` with a labelled triage note
(`ffa7f1d`), loop resumed, Round 131 PASS. Lesson recorded in `TASKS.md`: do not advance `main` while
a role is in flight.

**What shipped (instruments only, add-only):**
- **T1 / D1** — `id_leakage` regex over verbatim text (+ committed S2 summaries); `answerhood` v2
  (`answered_any` = the old proximity rule, `answered_lexical`, `reply_was_question`,
  `tick_distance`, `questions_in_horizon_window`/`answerable_questions`); honest `dialogue` sample
  via the **harness-only** `recent_events_targets.cypher` (`recent_events.cypher` untouched),
  `target` populated, `sample_selection`, `in_degeneracy_corpus`; `society.fairness` (sibling of the
  pinned `speech` dict: `agents_silent`, share min/max, entropy); `evaluation` extras
  (`threads_with_a_commit`, `thread_span_ratio`, `claims_with_matching_closure`,
  `claims_with_failed_transition`, `name_match_ratio`/`unresolvable_address_ratio`,
  `distinct_first_content_token_ratio`); roster via `scenario_roster` (no new function parameters,
  honest `None` without a roster).
- **T2 / D2–D3** — `--system2-every` (default 10) + `s2.calls`/`s2.skipped`/`barrier_skipped`;
  matrix pooling for the new keys (`_EVALUATION_METRIC_KEYS`, `_METRICS_METRIC_KEYS`,
  `_POOLED_COUNT_KEYS`, `_aggregate_answerhood`, `_aggregate_fairness`).
- **T3 / D4 recorded probe v2** — seeds 42/43, **36/40 ticks per arm**, serial (`--workers 1`; host
  Neo4j 5.26 Community cannot `CREATE DATABASE` — reason recorded per D71-D4/V6), `--batch-size 16`,
  `--pause 0`, `--system2-every 5`, declared 2.6 M/arm → **budget stop at tick 36**
  (`budget_ok=false`, `incomplete=true`, 2,609,584 / 2,696,017 tokens) — reported honestly, no 40/40
  claim. `benchmarks/results/external/d71-scale-probe/` committed (traces gitignored).
- **Baseline numbers (descriptive, no thresholds):** id leakage **19.9 % / 18.1 %** of utterances
  (46/231, 35/193) and 4/4 S2 summaries leaking in seed 43 (`loc_0000`/`item_0000`) — the old
  `leakage_ratio 0.0` never saw ids; questions in the unanswerable horizon window 21/82 · 18/101
  (w5) and 38/82 · 48/101 (w15); `silent_agents = 0` in both arms (measured zero → negative
  result); **activation count 45 of 48** new leaf keys populated in at least one arm (3 zero/empty
  recorded as negative results).
- **T4 / D5** — manifest pair identical (`ab-d71-manifests`, `mock_restamp`), mock re-stamp at
  `b58261c`; **note for D77**: a full 40-tick probe at scale 20 with S2 every 5 needs ≈ 2.9 M
  tokens per arm, not 2.6 M — declare that (or keep the 36-tick baseline) rather than repeat the
  stop.

**Checks (auditor round).** ruff check/format clean (275 files); `mypy --strict` clean; unit/contract/
e2e **1388 passed**; integration+concurrency **199 passed**; `make audit` 0 fail; scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz8bdpx-6884`, `--by human`, note:
standing owner delegation 2026-12-21 (+ owner direction 2026-12-22 run-quality roadmap); D71 Round
131 PASS. `merge-gate.sh --require-human-approval feature/d71-measurement-truth` → `OK`.

**Merge record (no post-merge audit).** Merge commit `ae24befda9fad4cd252a31c908d22afbe50d3513`
(`--no-ff` of `feature/d71-measurement-truth` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d71-measurement-truth^{tree}
# trees identical (checked at merge)
$ git diff --name-only ffa7f1d..ae24bef
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `a3dd20b..ae24bef`.

**Post-merge.** `.worktrees/d71-measurement-truth` removed; branch `feature/d71-measurement-truth`
deleted; `.worktrees/chore-d71` (branch `chore/d71`) created; **cleanup-D71 opened**.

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
| D71 measurement truth + probe protocol v2 (run-quality roadmap #1) | Round 131 | accepted; merged `ae24bef` — add-only instruments (`id_leakage` regex verbatim+S2, `answerhood` v2 lexical/any + reply-is-question + tick distance + horizon disclosure, honest `dialogue` sample via harness-only target query + `sample_selection`, `society.fairness`, thread/honesty/address extras, roster via `scenario_roster`), `--system2-every` + S2 call/skip counters, matrix pooling; recorded probe v2 (seeds 42/43, **36/40 ticks**, serial `workers=1` — host Neo4j Community cannot CREATE DATABASE, `--batch-size 16`, `--pause 0`, `--system2-every 5`, budget 2.6 M/arm → budget stop `incomplete=true`/`budget_ok=false` honest), baseline numbers: id leakage 19.9 %/18.1 % of utterances (46/231, 35/193), 4/4 S2 summaries leak in s43, horizon-window questions 21/82 · 18/101 (w5), `silent_agents=0` (measured zero), activation count 45/48 new leaf keys populated; manifest identical → `mock_restamp`; unit/contract/e2e `1388 passed`, integration+concurrency `199 passed` | this file |
| cleanup-D71 | — | active | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

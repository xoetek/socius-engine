# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. **Every gate's evidence states whether the gate's own feature actually fired in the recorded sample, as a count; a zero is recorded as a negative result, not a caveat.** "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 merged.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** merged `d4838f3` (Round 90 PASS, docs-only, benchmark-neutral; TD-050/TD-051/TD-052 candidates); **D47** (narrator-authored plans + D11/D15 riders + CI cost-hygiene rider) merged `4b95ba7` (Round 91 PASS, audited `3e48d3d`, branch tip `3e48d3d`); **cleanup-D47** merged `b0fb8d5` (Round 93 PASS, docs-only, benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit, remediated by conductor sync + Round 93); **D48** (typed world effects — autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) merged `b61f5b0` (Round 94 PASS, audited `142f332`, branch tip `e072d48`); **cleanup-D48** merged `5115742` (Round 95 PASS, docs-only, benchmark-neutral; TD-055..TD-057 candidates); **D49** (movement realism — autonomy roadmap #6, promotes D5) merged `93a2338` (Round 96 PASS, audited `b4af883`, branch tip `e24f5de`); **cleanup-D49** merged `7cd1801` (Round 97 PASS, docs-only, benchmark-neutral; TD-058..TD-063 candidates); **D70** (provider-run efficiency — V1 prompt-diff classifier, V4 matrix workers, V5 budgets + degraded-rate reporting, V6 eligibility rule, V3 pre-run procedure, riders R-a/R-b) merged `450f920` (Round 99 PASS, audited `fefbb82`, branch tip `d1dca16`); **cleanup-D70** merged `3764132` (Round 100 PASS, docs-only, benchmark-neutral; TD-009 done, TD-064/TD-065 candidates); **D50** (living-simulation evaluation + dialogue quality — promotes D13/D22/D21-a; riders D17 + degradation target) merged `8c6950d` (Round 101 PASS, audited `686a110`, branch tip `c4fa97c`); **cleanup-D50** merged `84caeb5` (Round 103 PASS after Round 102 FAIL on an unapproved `src/` comment edit + stale audit quote, remediated; TD-066..TD-071 candidates); **D51** (improvised acts + declarative task conditions) merged `15078dc` (Round 104 PASS, audited `9a25311`, branch tip `3137bbe`); **cleanup-D51** merged `08ad95a` (Round 105 PASS, docs-only, benchmark-neutral; TD-055 done, TD-072..TD-075 candidates); **D52** (affordances + intent resolution) merged `735e0f0` (Round 106 PASS, audited `3b350e9`, branch tip `5891b80`); **cleanup-D52** merged `38a8930` (Round 107 PASS, docs-only, benchmark-neutral; TD-076..TD-079 candidates); **the autonomy roadmap is complete** (D44–D52 + D70, each with its cleanup); **D53** (embedding API and adapter loading — with riders P1-expanded packaging, P4-trimmed worker-only compose, P6a DB user split) merged `0869471` (Round 108 PASS, audited `b103bf3`, branch tip `ca6ba66`); **cleanup-D53** merged `f913a08` (Round 109 PASS, docs-only, benchmark-neutral; TD-080..TD-086 candidates); **D54** (recorded ingress, adapter failures, tick budget — with rider P3-slice conformance kit) merged `042891a` (Round 111 PASS after Round 110 FAIL remediated, audited `fac50f6`, branch tip `0562ada`); **cleanup-D54** merged `399b8ce` (Round 112 PASS, docs-only, benchmark-neutral; TD-087..TD-089 candidates); **D55** (interactive driver profile — host-paced ticks, latency probe, median/p95 tick metric, save/rewind) merged `aa9a805` (Round 113 PASS, audited `a4158f4`, branch tip `ce8b625`); **cleanup-D55** merged `61e5df9` (Round 117 PASS after Rounds 115/116 PARTIAL remediated, docs-only, benchmark-neutral; TD-090..TD-094 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D56** (societal scale mode: off-stage routine, society metrics, provider scale probe — integration roadmap #4, promotes D18 off-stage routine half, rider D17 scale half) merged `d02ff11` (Round 118 PASS, audited `11e034f`, branch tip `c3706ca`); **cleanup-D56** merged `7a22c83` (Round 119 PASS, docs-only, benchmark-neutral; TD-095..TD-102 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D57** (clock granularity for dual mode — integration roadmap #5) merged `617e030` (Round 120 PASS, audited `a24afc2`, branch tip `30d0976`); **cleanup-D57** merged `640688a` (Round 121 PASS, docs-only, benchmark-neutral; TD-103..TD-109 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D58** (multi-client frontends: fan-out, ingress, sessions — integration roadmap #6, promotes D9; D7 not promoted) merged `644654f` (Round 122 PASS, audited `d2e2147`, branch tip `9008f64`); **cleanup-D58** merged `f643903` (Round 123 PASS, docs-only, benchmark-neutral; TD-110..TD-123 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D59** (participant mode: human as first-class participant — integration roadmap #7, promotes D8) merged `d0a4224` (Round 125 PASS after Round 124 FAIL remediated, audited `f6876ca`, branch tip `ce5b83d`); **cleanup-D59** merged `751a751` (Round 126 PASS, docs-only, benchmark-neutral; TD-124..TD-134 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D60** (world geometry adapter, optional — the last integration-roadmap gate, promotes D6) merged `71ed5ed` (Round 127 PASS, audited `c2e1845`, branch tip `bcb0ac7`); **cleanup-D60** merged `db22a3f` (Round 128 PASS, docs-only, benchmark-neutral; TD-135..TD-138 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) — **the integration roadmap (D53 → D60) is complete**. **D61** (tech-debt wave + cleanup-inside-the-gate policy — post-roadmap queue item #1) merged `5f369ca` (Round 129 PASS, audited `d82f7a2`, branch tip `a0cddf3`); **cleanup-D61** merged `79b43ee` (Round 130 PASS, docs-only, benchmark-neutral — 21 TD rows flipped to done, TD-008 deferred to D69, TD-040/052/054 rejected, TD-139..TD-142 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **Owner direction 2026-12-22: a run-quality roadmap (D71 → D77) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Run-quality roadmap" and delegated to the architect — it runs next; the post-roadmap queue (D62 → D63 → D64 → D68 → D69 → D67, D66 a pointer) resumes after it.** **D71** (measurement truth + probe protocol v2 — run-quality roadmap #1) merged `ae24bef` (Round 131 PASS, audited `ffa7f1d`, branch tip `609936b`); **cleanup-D71** merged `31d5aa5` (Round 132 PASS — TD-143 dead-wrapper deletion + register flips, benchmark-neutral; TD-144/TD-145 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D72** (manifest gap closure — run-quality roadmap #2) merged `1b5bbf9` (Round 133 PASS, audited `f262671`, branch tip `c31ade4`); **cleanup-D72** merged `122cee4` (Round 134 PASS — register-only, benchmark-neutral; TD-146/TD-147 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D73** (identity & naming hygiene — run-quality roadmap #3) merged `2ebebc0` (Round 135 PASS, audited `3da590e`, branch tip `8ce22af`; recorded 80-tick pair — **negative naming result**: `id_leakage` 12.3 % → 16.0 %, degraded 5.9 % → 4.4 %); **cleanup-D73** merged `7944e64` (Round 137 PASS after Round 136 PARTIAL remediated — TD-155/TD-156 refs; TD-148..TD-157 candidates, benchmark-neutral). **D74** (question follow-through — run-quality roadmap #4) merged `6935980` (Round 138 PASS, audited `e39e4f3`, branch tip `ed56d0c`; pair: **`answered_lexical@5` 42.7 % → 69.5 %**, `answered_any@5` 52.2 % → 79.0 %, `id_leakage` 16.0 % → 9.3 %, activation count 7; degraded 4.4 % → 6.2 % disclosed); **cleanup-D74** merged `f09aafc` (Round 139 PASS — additive D74 tests + TD-158..TD-164, benchmark-neutral). **D75** (staggered activation: per-tick active budget — run-quality roadmap #5) merged `b538825` (Round 140 PASS, audited `42a84f0`, branch tip `b085fea`; pair: max active 20 → 8, 60/80 ticks at cap 8, tokens 7.70 M → 3.93 M, degraded 6.2 % → 2.3 %, tick p95 40.6 s → 28.6 s; negatives disclosed); **cleanup-D75** merged `56074fd` (Round 141 PASS — additive pacing fallback test + TD-165..TD-171, benchmark-neutral). **D76** (S2 short-horizon social updating — run-quality roadmap #6) merged `32ec76b` (Round 142 PASS, audited `cdb07cb`, branch tip `82b2287`; pair: S2 commits 5/15 → 14/14, `E_EVIDENCE_UNRESOLVED` 9 → 0, but committed `RELATIONSHIP_DELTA` = **0** — negative result recorded); **cleanup-D76** merged `c74b68a` (Rounds 143/144 PASS — S2 fallback test + TD-172..TD-178, benchmark-neutral). **D77** (verification probe at protocol v2 — run-quality roadmap #7) merged `9355b9e` (Round 146 PASS after Round 145 PARTIAL remediated, audited `7a829c6`, branch tip `6a067df`; D71 → D77 close-out: tokens/tick −41 %, lexical answerhood 39 % → 52 %, name validity 0.877 → 0.937, max active 20 → 8, S2 commits 5 → 11; negatives: speech id leakage 19 % → 26 %, `RELATIONSHIP_DELTA` 0, closures 49 → 42); **cleanup-D77** merged `ac2267d` (Round 147 PASS — register-only, TD-179..TD-181 candidates): **the run-quality roadmap (D71 → D77) is complete** (with the autonomy D44–D52+D70 and integration D53–D60 roadmaps). **D62** (tick plumbing truth + prompt/validator consistency — post-roadmap queue) merged `d3d2440` (Round 148 PASS, audited `4b9e61a`, branch tip `3e2c6ee`; `stage_ms`/`conflicts`/`commit_tx_id` real + digest-excluded, conflict tuple end to end, `E_CONTEXT_STALE` live, T7 ownership placed+unplaced, `utterance` alias collapsed; one digest note: the exclude-set change moved the pinned digest once — corrected and recorded); **cleanup-D62** merged `5a99720` (Round 150 PASS after Round 149 PARTIAL remediated — TD-182 line ref; TD-182..TD-189 candidates, benchmark-neutral; the first cleaner pass wrote the stale D77 evidence and the loop re-ran it). **D63** (contract/telemetry compression + module split — post-roadmap queue #3) merged `370d191` (Round 151 PASS, audited `563c422`, branch tip `dac0c3a`; 52 files, +4,784/−3,086: `turn.py`/`tick_engine.py` split behind unchanged surfaces, `TurnDiagnostics` sub-model digest-excluded by construction, `domain/prompts_pl.py` (405 lines) with byte-identical prompts, bare-ticket comment guard, mypy on test helpers + ratcheted complexity ceiling; manifest identical → `mock_restamp`); **cleanup-D63** merged `d75fc3d` (Round 153 PASS after Round 152 PARTIAL remediated — TD-127/133/173 refs; TD-190..TD-197 candidates, docs/register-only, benchmark-neutral). **D64** (testing depth — post-roadmap queue #4) merged `4d82709` (Round 154 PASS, audited `72886b0`, branch tip `86c3ae1`; test-only: 6 Hypothesis property suites, 14 client cassettes over `httpx.MockTransport`, coverage ratchet baselined, golden trace + round-trip, gatekeeper model test; **2 findings recorded as xfail: D64-OBS-1 activation duplicate keys, D64-OBS-2 serial-vs-batched digest divergence via `batch_ids`**); **cleanup-D64** merged `363e7bf` (Round 155 PASS — register-only: TD-198/199/200 registered, benchmark-neutral). **D68** (human-first local loop — post-roadmap queue) merged `52497df` (Round 156 PASS, audited `72366f1`, branch tip `c483f29`; `make bootstrap`/`doctor`/`test-fast`/`test-full`, `.PHONY` fix + check, WORKFLOW banner; README block architect-owned after the scope-violation triage); **D84** merged `dcbef50` (Round 174 PASS — process diet: cleanup-skip rule, `check_dead_references` skips the evidence registers, header-slug + `ImplementerWrite` lessons as policy; cleanup SKIPPED per D84-D1, register folded by the architect: TD-224/TD-225). **D84** merged `dcbef50` (Round 174 PASS) and is archived; the state-rating roadmap (D79 -> D84) is complete. **D85 ACTIVE (owner decision 2026-12-23): workflow trust hardening + loop robustness — external workflow-harness review triage; option D85-D1 = honest label, not a signature.** Board: 119 closed gates. **D69 is CLOSED — deferred** (PyPI/advisory-DB network outside the sandbox allowlist); **D17 second provider** likewise needs an API key/network.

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

**Policy — process diet (D84, 2026-12-23; folded by the architect at housekeeping):**

- **Cleanup-skip for docs/tooling-only gates.** A gate whose merged diff touches **no** `src/`,
  `benchmarks/`, `world/`, `migrations/`, `scenarios/` path (docs, tools, tests, automation are
  allowed) is docs/tooling-only: after the auditor's PASS and merge the **architect folds the
  register updates** (TD flips, shifted refs, new candidates) into the housekeeping commit and
  **opens no cleanup worktree/loop**. A gate touching `src/`, `benchmarks/`, `world/`,
  `migrations/` or `scenarios/` keeps the full cleaner -> auditor cleanup.
- **Cleanup gate header slug.** `Gate: <slug>` + `Lifecycle: cleanup`, never `Gate:
  cleanup-<slug>` — the conductor matches `cleanup-$gate*` (cleanup-D67 lesson).
- **`ImplementerWrite` for `src`-adding gates.** A gate whose diff adds executable `src/` lines
  must declare `benchmarks/results` in `ImplementerWrite:` (bench-stamp rule; D81 lesson).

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

Gate: D85
Worktree: .worktrees/d85-workflow-trust
Branch: feature/d85-workflow-trust
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/d85-workflow-trust (AUDIT_ANSWERS.md, AUDIT_REPORT.md)
Lifecycle: implementing
ImplementerWrite: —
WorkflowWrite: automation, .pi
Baseline: main `b8f87ad` (opened 2026-12-23; D84 merged `dcbef50`, archived, cleanup skipped per D84-D1; no `src/` change)

---

# D85 (active) — Workflow trust hardening + loop robustness (external workflow-harness review 2026-12-23)

**Purpose.** An external review of the autonomy harness (pasted by the owner 2026-12-23, verified
by the architect against `main` @ `b8f87ad` and independently rated read-only by `src-surveyor`,
scope extended to `automation/workflow/**`, `.pi/` and the sandbox policy) found one High item and
several Med/Low items. D85 closes the two write surfaces that make the harness self-defeating,
makes the `--max-rounds` cap survive a resume, unifies the state-dir derivation, removes the
fail-open `--by` default, and writes the honest trust model into `WORKFLOW.md`. **Harness /
tooling / docs / tests-only: no `src/`, `benchmarks/`, `world/`, `migrations/` or `scenarios/`
change; zero provider arms.** Cleanup-skip eligible per D84-D1 (automation is allowed): after PASS
+ merge the architect folds the register updates and opens no cleanup cycle.

**Decisions (architect, 2026-12-23 at promotion; owner: "Alright, we'll go with D85" + "#2 will be label"):**

- **D85-D1 — #2 is a label, not a signature (owner decision 2026-12-23).** Do **not** implement a
  cryptographic human approval and do **not** move `merge-approve` out of the architect's reach:
  the standing delegation would die. Instead `WORKFLOW.md` gets a short **trust model** paragraph
  that states what the record really is: the merge approval is **written by the trusted architect
  agent** under an explicit owner instruction or a recorded standing delegation; `--by human` is a
  self-declaration, not authentication; nothing technical blocks a bare `git merge`
  (`merge-gate.sh --require-human-approval` is the only enforcement, run by the conductor); the
  harness assumes cooperative LLM roles; the sandbox is defence in depth, not a jail. The signed
  approval idea is parked in `BACKLOG.md` § D85-a.
- **D85-D2 — `~/.pi/agent` write surface closed (#6a).** Remove `~/.pi/agent` from the role policy
  `allowWrite` (`automation/workflow/prepare-worktree-sandbox.py:253-258`) and narrow the default
  template (`automation/workflow/sandbox-config.mjs:191`); protect `~/.pi/agent/bin` (and the
  agent-level files a role must never write) in `guardPaths`
  (`.pi/extensions/local-sandbox/index.ts:180-184`) so even a permissive user-level policy cannot
  re-open it. Update `docs/guides/local-sandbox.example.json:37-41` to match. Requirement: from
  inside a sandboxed role shell a write to `~/.pi/agent/bin/pi`, `~/.pi/agent/settings.json`,
  `~/.pi/agent/models-store.json`, `~/.pi/agent/trust.json` or `~/.pi/agent/extensions/*.ts`
  (write/edit tool) is denied; a normal role run still works (the host writes sessions; the
  generated profile still loads). Evidence is the policy diff + a negative test; if a path must
  stay writable, say which and why.
- **D85-D3 — enforcement-script write surface + `WorkflowWrite:` header (#6b).** Deny
  `automation/**` and `.pi/**` to the **implementer** (sandbox `ROLE_DENY_WRITE` in
  `automation/workflow/prepare-worktree-sandbox.py:35-66` and the implementer case in
  `automation/workflow/check-role-scope.sh`) and to the **cleaner** (same two places); the auditor
  is already denied `automation` — verify `.pi` too. Add a gate-header exception
  **`WorkflowWrite: path1, path2`** in `TASKS.md`, same comma-separated repo-relative semantics
  as `ImplementerWrite:`: read from main's `TASKS.md` by `filter_deny_write` (sandbox) and by
  `check-role-scope.sh`, and enforced by `merge-gate.sh` — a branch diff touching `automation/**`
  or `.pi/**` fails unless the active gate header's `WorkflowWrite:` covers each such path.
  D85's own run happens under pre-D85 rules (main's policy predates the deny); this gate's header
  declares `WorkflowWrite: automation, .pi` so its diff matches the rule it introduces. Document
  the header in the `TASKS.md` header guidance and `WORKFLOW.md`.
- **D85-D4 — persist the remediation cap (#4).** `gate-state.mjs` persists `remediation_rounds`
  and `steps` in `status.json`; `gate-loop.sh` initialises them from state on resume, increments
  before each `run-remediate` / `run-cleanup-remediate` and each role step, resets on `--reset`
  or a new gate id. The cap (`--max-rounds`) bounds **across** resumes: a FAIL after resume with
  the persisted count at the cap stops at `max-rounds` instead of restarting at zero. Test case in
  `automation/tests/test-workflow.sh`.
- **D85-D5 — one state-dir derivation + real phase (#5).** One shared gate-key sanitiser used by
  `gate-loop.sh` and `gate-supervisor.mjs` (same dir for ids containing spaces/parens); the
  supervisor derives the phase from the actual worktree branch when the worktree is known, not
  from `TASKS.md` `Branch:`. Tests: a gate id with a space/paren maps to the same dir on both
  sides; a stale `Branch:` header does not change the phase.
- **D85-D6 — `approvals.mjs answer` requires an explicit `--by` (#3).** Remove the `"architect"`
  default: `--by` from the flag or `PI_ROLE`, missing → nonzero exit; non-architect still
  refused. Update every call site in the same commit (`.pi/prompts/approvals.md:15`,
  `.pi/prompts/run-gate.md:44`, `.pi/roles/architect.md:46-47`, `docs/engineering/WORKFLOW.md:194`)
  to pass `--by architect`. Tests: no `--by` + no `PI_ROLE` fails; `PI_ROLE=architect` succeeds;
  `--by cleaner` fails.
- **D85-D7 — scope is the workflow harness only.** No `src/`, `benchmarks/`, `world/`,
  `migrations/`, `scenarios/`, Python-`tests/`, prompt-template content, schema, dependency or
  `Makefile` change (the workflow script tests are `automation/tests/`); manifest unchanged;
  **zero provider arms**; `make audit` 0 fail; `automation/tests/test-workflow.sh`,
  `make test-sandbox`, `make test-prompts`, `make lint`, `make typecheck`,
  `make typecheck-extensions`, `bash automation/workflow/preflight.sh` green.
- **D85-D8 — register discipline.** The implementer does **not** edit
  `docs/engineering/TECH_DEBT.md`; new candidates go into `AUDIT_ANSWERS.md` for the architect's
  housekeeping fold (cleanup skipped per D84-D1 while the merged diff stays out of `src/`,
  `benchmarks/`, `world/`, `migrations/`, `scenarios/`).
- **D85-D9 — the undelivered review items stay parked.** The "6 low-severity robustness/consistency
  issues + design suggestions" were not delivered verbatim; config manifest and engine decoupling
  are refactors → `BACKLOG.md` § D85-b. Nothing there is authorized.

## Where this gate starts (read from the tree 2026-12-23, `main` @ `b8f87ad`)

- `automation/workflow/prepare-worktree-sandbox.py:253-258` role `allowWrite` = workdir, gitdir,
  `/tmp`, `~/.pi/agent`; `:35-66` `ROLE_DENY_WRITE` (implementer has **no** `automation`, **no**
  `.pi`; cleaner same); `:118-140` `implementer_write_allow` + `filter_deny_write` (the
  `ImplementerWrite` pattern to copy); `:109-115` `tasks_field` reads the first `KEY:` line of
  main's `TASKS.md`.
- `automation/workflow/sandbox-config.mjs:191` default template
  `allowWrite: [".", "/tmp", "~/.pi/agent"]`; `docs/guides/local-sandbox.example.json:37-41` same.
- `.pi/extensions/local-sandbox/index.ts:180-184` `guardPaths` = [profileDir, extension config,
  project config]; its README `:69-88` documents the self-protection list (sandbox/, policy files,
  extensions dir for shell commands only; `write`/`edit` can still edit extension `.ts` — the
  next-session vector). `automation/tests/test-sandbox.ts` is the sandbox test harness.
- `automation/workflow/role.sh:287-292` (needs `jarvis/PERSONALITY.md`, now tracked), `:311-318`
  (prepends `~/.pi/agent/bin` and `~/.local/bin` to PATH), `:328` (`export PI_ROLE`).
- `automation/workflow/check-role-scope.sh:203-260` role cases (implementer can currently edit
  `automation/**` and `.pi/**`); `:60-90` `path_list_allowed` / `implementer_path_allowed`; `:47`
  reads `ImplementerWrite` from main's `TASKS.md`.
- `automation/workflow/merge-gate.sh:131-141` `workflow_re` (main-side delta only; a **branch**
  may still edit `automation/**`); `:104-116` human-approval enforcement is flag-gated
  (`--require-human-approval`).
- `automation/workflow/gate-loop.sh:363-364` `remediation_rounds=0; steps=0` (per process);
  `:122,133-141` gate key via `tr -c 'A-Za-z0-9_.-' '_'` (+ space→`-` at `:117`) and phase from
  the worktree HEAD; `:499` invokes main's `check-role-scope.sh`.
- `automation/workflow/gate-state.mjs:61-80` `set` fields (no rounds/steps);
  `automation/workflow/gate-supervisor.mjs:74-76` `sanitizeGate` `[^\w.-]+`→`_`, `:84-86`
  `phaseForBranch`, `:100-113` `stateDir(+fallback)`, `:276-318` `resume` spawns a fresh loop.
- `automation/workflow/approvals.mjs:217-218` `answer` default `"architect"` + guard;
  `:237-241` `merge-approve --by human` string-only; `:74-78` queue at
  `<main_root>/.runtime/approvals/<gate>.jsonl` (not in any role's `allowWrite`).
- `automation/tests/test-workflow.sh` (947 lines; `# ---` sections, fake role runner, tmp repo) —
  where the new script tests go.
- Pins: `make audit` 0 fail; `make test-workflow`; `make test-sandbox`; `make test-prompts`;
  `make lint`; `make typecheck`; `make typecheck-extensions`;
  `bash automation/workflow/preflight.sh`.

## D85-T1. Sandbox `~/.pi/agent` write surface (D2)

Policy + template + `guardPaths` + example JSON narrowed; the negative test proves a sandboxed
command cannot write `~/.pi/agent/bin/*`, the agent settings/models/trust files or the extension
sources, and that a role run still works.

## D85-T2. Enforcement-script deny + `WorkflowWrite:` header (D3)

Implementer/cleaner denied `automation/**` and `.pi/**` in the sandbox policy and the scope check;
`WorkflowWrite:` read like `ImplementerWrite:`; `merge-gate.sh` refuses an undeclared branch delta
under `automation/**` or `.pi/**`; header guidance + `WORKFLOW.md` documented; tests for the
denied, the declared-allowed and the merge-gate refusal cases.

## D85-T3. Persisted remediation cap (D4)

`status.json` carries `remediation_rounds`/`steps`; resume does not reset them; `--max-rounds`
trips across a restart; `--reset` clears them; test in `automation/tests/test-workflow.sh`.

## D85-T4. Shared state-dir derivation + real phase (D5)

One sanitiser on both sides; supervisor phase from the real worktree branch; tests for the
space/paren gate id and the stale `Branch:` header.

## D85-T5. `approvals.mjs answer` requires `--by` + call sites (D6)

Default removed; prompts/role/WORKFLOW call sites pass `--by architect`; three test cases.

## D85-T6. Trust-model paragraph in `WORKFLOW.md` (D1) + evidence (D7, D8)

## Evidence format for this gate

- **A1** D2 diff (`prepare-worktree-sandbox.py`, `sandbox-config.mjs`, `local-sandbox/index.ts`,
  `local-sandbox.example.json`) + the negative test names and command output;
- **A2** D3 diff (deny lists, the `WorkflowWrite:` reader in the sandbox + scope check, the
  `merge-gate.sh` branch-delta refusal, header guidance, `WORKFLOW.md` line) + test names/output;
- **A3** D4 diff (`gate-state.mjs`, `gate-loop.sh`) + the resume/max-rounds test output and the
  persisted `status.json` fields;
- **A4** D5 diff (shared sanitiser, supervisor phase source) + both test outputs;
- **A5** D6 diff (`approvals.mjs` + the four call sites) + the three test outputs;
- **A6** D1 trust-model text in `WORKFLOW.md` (file:line);
- **A7** scope proof: `git diff --name-only main...HEAD` touches no `src/`, `benchmarks/`,
  `world/`, `migrations/`, `scenarios/`, `tests/`; manifest unchanged; zero provider arms;
- **A8** the green command outputs (`make audit` 0 fail, `make test-workflow`, `make test-sandbox`,
  `make test-prompts`, `make lint`, `make typecheck`, `make typecheck-extensions`,
  `preflight.sh`) + the candidates section for the architect's housekeeping fold.

## Out of scope

Any `src/`/`benchmarks/`/`world/`/`migrations/`/`scenarios/`/`tests/` change; a provider pair;
second provider (D17); D69; cryptographic human approval (parked D85-a); the undelivered six low
items, config manifest and engine decoupling (parked D85-b); changing the gate state machine
beyond the persisted counters and the state-dir helper; DOCX/thesis; `jarvis/` content.

## Definition of done

A1–A8 hold; a sandboxed role cannot write `~/.pi/agent/bin`, settings/models/trust or the extension
sources; implementer and cleaner are denied `automation/**` and `.pi/**` with a working
`WorkflowWrite:` exception enforced in the sandbox, the scope check and merge-gate; the
`--max-rounds` cap survives a resume and is visible in `status.json`; supervisor and loop agree on
the state dir and the phase; `approvals.mjs answer` has no fail-open default and every call site
passes `--by architect`; `WORKFLOW.md` states the trust model honestly; the diff is harness/docs/
tests-only with zero provider arms; the auditor's PASS is the only thing that closes D85.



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
| D63 contract/telemetry compression + module split (post-roadmap queue) | Round 151 | accepted; merged `370d191` — 52 files (+4,784/−3,086): `turn.py` → `prompt_assembly`/`turn_envelope`/`turn_repair`/`turn_player`/`turn_models`/`turn_constants` and `tick_engine.py` → `tick_turns`/`tick_ingress`/`tick_arrivals`/`tick_player`/`tick_world`/`tick_prompts`/`tick_lifecycle`/`tick_base`/`tick_helpers`/`tick_constants` behind unchanged import surfaces; `TurnDiagnostics` (18 fields) single field, flat `model_dump`, excluded by construction (added-field test), digest pins byte-identical; `domain/prompts_pl.py` (405 lines) with byte-identical rendered prompts/summaries; bare-ticket comment guard (`tests/helpers.py`) over 37 touched modules; `make typecheck` mypy on `tests/conftest.py`+`tests/helpers.py`, ratcheted complexity ceiling in `make lint`; manifest identical → `mock_restamp`; unit/contract/e2e `1641 passed`, integration+concurrency `199 passed` | archive |
| cleanup-D63 | Round 153 | accepted; merged `d75fc3d` — Round 152 PARTIAL remediated (TD-127/133/173 refs), TD-190..TD-197 candidates, docs/register-only, benchmark-neutral | archive |
| D64 testing depth (post-roadmap queue) | Round 154 | accepted; merged `4d82709` — test-only (27 files, +6,687/−123): deterministic Hypothesis property suites for 6 pure-domain targets; 14 committed JSON cassettes driving `InferenceClient` over `httpx.MockTransport` (SSE/usage, retries+shared deadline, truncation, empty-response, negotiation, canaries, `resolve_model_id`); coverage ratchet baseline recorded (budget 100.0, serializer 72.69, writer 53.24, gatekeeper 84.76, validators 85.43) + `make coverage-ratchet` with a demonstrated drop failure; golden trace fixture + `TickReport`/`AgentTurnReport`/`TurnDiagnostics`/`AgentDecision` round-trip; model-based gatekeeper conflict tests (lease/CAS/replay, conflict tuple); **findings xfailed and recorded: D64-OBS-1 (activation duplicate keys), D64-OBS-2 (serial vs batched digest divergence via `batch_ids`)**, note on `node_cas` actual; unit/contract/e2e `1702 passed, 1 xfailed`, integration+concurrency `214 passed, 1 xfailed`; benchmark-neutral (no `src/` change) | archive |
| cleanup-D64 | Round 155 | accepted; merged `363e7bf` — register-only (D64 review, TD-198/199/200 findings recorded), benchmark-neutral | archive |
| D68 human-first local loop (post-roadmap queue) | Round 156 | accepted; merged `52497df` — tooling/docs-only (7 files, +1,000/−157): `make bootstrap` + `tools/doctor.py` (OK/MISSING lines with fix, exit nonzero only on required misses, no secrets), Docker-free `make test-fast` (unit+contract+e2e; verified with no Docker/Neo4j, `1711 passed, 1 xfailed`) + `make test-full` + `.PHONY` completeness check; `WORKFLOW.md` optional-for-contributors banner (tables intact); README dev-loop block architect-owned on `main` after the scope-violation triage (`22fb631`); benchmark-neutral, no `src/`/prompt change | archive |
| cleanup-D68 | Round 157 | accepted; merged `13fd733` — additive `doctor` branch tests, register refresh, benchmark-neutral | archive |
| D67 docs and process diet (post-roadmap queue — final queued gate) | Round 158 | accepted; merged `d6d2651` — docs/tooling-only (16 files, +1,873/−215): `ONBOARDING.md`, `CONTRIBUTING.md`, `SECURITY.md`, three cookbooks, refreshed `REPO_MAP.md`, `DECISIONS.md` (log + ADR-lite), TD-027 dead-ref check in `audit_repo.py::check_links`, `tools/gate_status.py` README block generator/checker; benchmark-neutral | archive |
| cleanup-D67 | Round 160 | accepted; merged `8e7bc95` — docs/register-only: `TECH_DEBT.md` live/archive split (52 closed rows verbatim -> `archive/TECH_DEBT-HISTORY.md`, 145 live candidates, TD-204..TD-214 incl. `check_links` code-span false positive); benchmark-neutral; Round 159 PARTIAL remediated at `7ac54fb` | archive |
| D69 anti-regrowth static gates (`vulture`/`deptry`/`pip-audit` baselines + CI job) | — | **CLOSED — deferred (not scheduled)**: needs PyPI + advisory-DB network outside the owner-set `api.deepseek.com`-only sandbox allowlist; reopen if the allowlist widens or the tools are installed into the shared cache | `BACKLOG.md` § Post-roadmap queue |
| D78 post-queue hygiene broom (TD-204..TD-214 + workflow nit) | Round 161 | accepted; merged `6175754` — tools/docs/tests/automation-only (11 files, +416/−262): `check_links` code-span/fenced-block fix (TD-214), `gate_status` derive_rows_from_root + docstring (TD-210), doc anchors (TD-211), `SECURITY.md` advisory mechanism (TD-212), `RUN_GUIDE.md:5` (TD-205), `DEAD_REF_ALLOWLIST` prune (TD-213), `report_is_current` allows `CLEANUP_ANSWERS.md` + `test-workflow.sh` case; benchmark-neutral | archive |
| cleanup-D78 | Round 163 | accepted; merged `b27687c` — docs/register-only: TD-204/205/210/211/212/213/214 `done` + archived (59 closed rows), TD-215, refs refreshed; benchmark-neutral; Round 162 PARTIAL (stale dead-ref figure) remediated at `55a80d4` | archive |
| D79 S2 social-update contract (state-rating roadmap #1) | Round 164 | accepted; merged `2759021` — S2 kind semantics/relationship template/evidence rule + `S2_SYSTEM_PROMPT` clause + per-kind rejection diagnostics; manifest `pair_required` (S2 hashes moved, `behaviour_sha256` unchanged); fresh base (`ab-armB-d79-base`) + treatment (`d79-scale-probe/B_d79_s42`) 80-tick pair seed 42: `RELATIONSHIP_DELTA` committed 1 -> 4, `relationship_deltas` 1 -> 4, rejected 1 (`E_EVIDENCE_UNRESOLVED`), S2 13/1 both arms; single seed/provider, no thresholds | archive |
| cleanup-D79 | Round 165 | accepted; merged `1651e2b` — register-only: TD-216/TD-217, 19 D79-shifted refs refreshed, D78 review block archived, live table 152 candidates/59 archived; benchmark-neutral | archive |
| D80 speech id leakage (state-rating roadmap #2) | Round 166 | accepted; merged `b940f79` — root cause: planner `talk` task titles + `FAKT` subject/object rendering carried raw `agent_00XX` keys; name-based fix in `day_clock.py`/`context_builder.py`/`tick_world.py`, manifest six `mock_context_sha256` hashes -> `pair_required`; fresh base (`1651e2b`) + treatment (`d80-scale-probe/B_d80_s42`) 80-tick pair seed 42: speech `id_leakage` 20/337 (5.93 %) -> 0/351 (0.00 %), S2 summary 1/14 -> 0/14, `name_match_ratio` 0.825 -> 0.863; negatives: `answered_lexical@5` 70.65 -> 63.04, degraded 2.01 -> 3.98, closures 45 -> 42, `RELATIONSHIP_DELTA` 5 -> 1 | archive |
| cleanup-D80 | Round 167 | accepted; merged `a30d967` — register-only: TD-218..TD-221, 16 D80-shifted refs refreshed, TD-149 narrowing, D79 review block archived; benchmark-neutral | archive |
| D81 determinism truth (state-rating roadmap #3) | Round 168 | accepted; merged `563ebb2` — TD-198 activation sorted-then-unique dedupe; TD-199 `batch_ids` excluded from `deterministic_digest()` (serial == batched on all 11 golden ticks incl. tick 10); TD-200 leftovers (`SESSION = "d64"`, xfail reasons) removed; both D64 strict xfails un-xfailed; pinned digests moved once and disclosed (D54 `21fdb41d...` -> `103dc460...`, D64 fixture); mock re-stamp `13b0c4a` (V6 `mock_restamp`, zero provider arms); suites `1766 passed, 0 xfailed`, integration 209, concurrency 6 | archive |
| cleanup-D81 | Round 169 | accepted; merged `77e92bf` — register-only: TD-198/199/200 closed + archived, TD-222 (stale `tick_engine.py:521` replay comment) and TD-223 (`_AGENTS` unique-only strategy) registered, four D81-shifted refs refreshed; benchmark-neutral | archive |
| D82 source-hygiene sweep (state-rating roadmap #4) | Round 170 | accepted; merged `c395239` — 100 deferred-to-code-gate rows triaged 21 fix-now (TD-222, TD-030/032/036/045/046/048/049/056-069/071/184/197: comments, docstrings, dead private removals, local dedupe; 30 files) / 40 keep / 39 needs-behaviour-gate; no behaviour change (digest pins + golden trace unchanged), no API/schema/prompt change; V6 `mock_restamp` at `f2abae1`, zero provider arms; suites `1766 passed`, integration/concurrency 215 | archive |
| cleanup-D82 | Round 171 | accepted; merged `eab6a9b` — register-only: 21 fix-now TDs closed + archived, 40 keep decisions and 39 needs-behaviour-gate reasons recorded, D82-shifted refs refreshed; live register 155 -> 134 candidates; benchmark-neutral | archive |
| D83 test-depth ratchet (state-rating roadmap #5) | Round 172 | accepted; merged `282ea6b` — tests-only (5 files + evidence): `test_d83_writer_depth.py` (+1437) and `test_d83_serializer_depth.py` (+531) behavioural tests; `graph/writer.py` 53.24 -> 100.0, `graph/serializer.py` 72.69 -> 99.54 branch coverage (one structurally unreachable branch noted); baselines updated, none lowered; zero provider arms | archive |
| cleanup-D83 | Round 173 | accepted; merged `d36036f` — register-only: D83 review, D83 notes on TD-122/TD-223, cleanup-D82 review block archived; benchmark-neutral | archive |
| D84 process diet (state-rating roadmap #6 — last) | Round 174 | accepted; merged `dcbef50` — docs/tools/tests-only: WORKFLOW cleanup-skip rule + slug/`ImplementerWrite` lessons, `check_dead_references` skips `AUDIT_REPORT.md` + `AUDIT_ANSWERS.md` (+79 tests), zero qualifying paths, zero provider arms; **cleanup skipped per D84-D1** (architect folded TD-224/TD-225 + header guidance in housekeeping) | archive |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

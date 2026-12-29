# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. **Every gate's evidence states whether the gate's own feature actually fired in the recorded sample, as a count; a zero is recorded as a negative result, not a caveat.** "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 merged.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** merged `d4838f3` (Round 90 PASS, docs-only, benchmark-neutral; TD-050/TD-051/TD-052 candidates); **D47** (narrator-authored plans + D11/D15 riders + CI cost-hygiene rider) merged `4b95ba7` (Round 91 PASS, audited `3e48d3d`, branch tip `3e48d3d`); **cleanup-D47** merged `b0fb8d5` (Round 93 PASS, docs-only, benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit, remediated by conductor sync + Round 93); **D48** (typed world effects — autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) merged `b61f5b0` (Round 94 PASS, audited `142f332`, branch tip `e072d48`); **cleanup-D48** merged `5115742` (Round 95 PASS, docs-only, benchmark-neutral; TD-055..TD-057 candidates); **D49** (movement realism — autonomy roadmap #6, promotes D5) merged `93a2338` (Round 96 PASS, audited `b4af883`, branch tip `e24f5de`); **cleanup-D49** merged `7cd1801` (Round 97 PASS, docs-only, benchmark-neutral; TD-058..TD-063 candidates); **D70** (provider-run efficiency — V1 prompt-diff classifier, V4 matrix workers, V5 budgets + degraded-rate reporting, V6 eligibility rule, V3 pre-run procedure, riders R-a/R-b) merged `450f920` (Round 99 PASS, audited `fefbb82`, branch tip `d1dca16`); **cleanup-D70** merged `3764132` (Round 100 PASS, docs-only, benchmark-neutral; TD-009 done, TD-064/TD-065 candidates); **D50** (living-simulation evaluation + dialogue quality — promotes D13/D22/D21-a; riders D17 + degradation target) merged `8c6950d` (Round 101 PASS, audited `686a110`, branch tip `c4fa97c`); **cleanup-D50** merged `84caeb5` (Round 103 PASS after Round 102 FAIL on an unapproved `src/` comment edit + stale audit quote, remediated; TD-066..TD-071 candidates); **D51** (improvised acts + declarative task conditions) merged `15078dc` (Round 104 PASS, audited `9a25311`, branch tip `3137bbe`); **cleanup-D51** merged `08ad95a` (Round 105 PASS, docs-only, benchmark-neutral; TD-055 done, TD-072..TD-075 candidates); **D52** (affordances + intent resolution) merged `735e0f0` (Round 106 PASS, audited `3b350e9`, branch tip `5891b80`); **cleanup-D52** merged `38a8930` (Round 107 PASS, docs-only, benchmark-neutral; TD-076..TD-079 candidates); **the autonomy roadmap is complete** (D44–D52 + D70, each with its cleanup); **D53** (embedding API and adapter loading — with riders P1-expanded packaging, P4-trimmed worker-only compose, P6a DB user split) merged `0869471` (Round 108 PASS, audited `b103bf3`, branch tip `ca6ba66`); **cleanup-D53** merged `f913a08` (Round 109 PASS, docs-only, benchmark-neutral; TD-080..TD-086 candidates); **D54** (recorded ingress, adapter failures, tick budget — with rider P3-slice conformance kit) merged `042891a` (Round 111 PASS after Round 110 FAIL remediated, audited `fac50f6`, branch tip `0562ada`); **cleanup-D54** merged `399b8ce` (Round 112 PASS, docs-only, benchmark-neutral; TD-087..TD-089 candidates); **D55** (interactive driver profile — host-paced ticks, latency probe, median/p95 tick metric, save/rewind) merged `aa9a805` (Round 113 PASS, audited `a4158f4`, branch tip `ce8b625`); **cleanup-D55** merged `61e5df9` (Round 117 PASS after Rounds 115/116 PARTIAL remediated, docs-only, benchmark-neutral; TD-090..TD-094 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D56** (societal scale mode: off-stage routine, society metrics, provider scale probe — integration roadmap #4, promotes D18 off-stage routine half, rider D17 scale half) merged `d02ff11` (Round 118 PASS, audited `11e034f`, branch tip `c3706ca`); **cleanup-D56** merged `7a22c83` (Round 119 PASS, docs-only, benchmark-neutral; TD-095..TD-102 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D57** (clock granularity for dual mode — integration roadmap #5) merged `617e030` (Round 120 PASS, audited `a24afc2`, branch tip `30d0976`); **cleanup-D57** merged `640688a` (Round 121 PASS, docs-only, benchmark-neutral; TD-103..TD-109 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D58** (multi-client frontends: fan-out, ingress, sessions — integration roadmap #6, promotes D9; D7 not promoted) merged `644654f` (Round 122 PASS, audited `d2e2147`, branch tip `9008f64`); **cleanup-D58** merged `f643903` (Round 123 PASS, docs-only, benchmark-neutral; TD-110..TD-123 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D59** (participant mode: human as first-class participant — integration roadmap #7, promotes D8) merged `d0a4224` (Round 125 PASS after Round 124 FAIL remediated, audited `f6876ca`, branch tip `ce5b83d`); **cleanup-D59** merged `751a751` (Round 126 PASS, docs-only, benchmark-neutral; TD-124..TD-134 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D60** (world geometry adapter, optional — the last integration-roadmap gate, promotes D6) merged `71ed5ed` (Round 127 PASS, audited `c2e1845`, branch tip `bcb0ac7`); **cleanup-D60** merged `db22a3f` (Round 128 PASS, docs-only, benchmark-neutral; TD-135..TD-138 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) — **the integration roadmap (D53 → D60) is complete**. **D61** (tech-debt wave + cleanup-inside-the-gate policy — post-roadmap queue item #1) merged `5f369ca` (Round 129 PASS, audited `d82f7a2`, branch tip `a0cddf3`); **cleanup-D61** merged `79b43ee` (Round 130 PASS, docs-only, benchmark-neutral — 21 TD rows flipped to done, TD-008 deferred to D69, TD-040/052/054 rejected, TD-139..TD-142 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **Owner direction 2026-12-22: a run-quality roadmap (D71 → D77) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Run-quality roadmap" and delegated to the architect — it runs next; the post-roadmap queue (D62 → D63 → D64 → D68 → D69 → D67, D66 a pointer) resumes after it.** **D71** (measurement truth + probe protocol v2 — run-quality roadmap #1) merged `ae24bef` (Round 131 PASS, audited `ffa7f1d`, branch tip `609936b`); **cleanup-D71** merged `31d5aa5` (Round 132 PASS — TD-143 dead-wrapper deletion + register flips, benchmark-neutral; TD-144/TD-145 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D72** (manifest gap closure — run-quality roadmap #2) merged `1b5bbf9` (Round 133 PASS, audited `f262671`, branch tip `c31ade4`); **cleanup-D72** merged `122cee4` (Round 134 PASS — register-only, benchmark-neutral; TD-146/TD-147 candidates); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D73** (identity & naming hygiene — run-quality roadmap #3) merged `2ebebc0` (Round 135 PASS, audited `3da590e`, branch tip `8ce22af`; recorded 80-tick pair — **negative naming result**: `id_leakage` 12.3 % → 16.0 %, degraded 5.9 % → 4.4 %); **cleanup-D73** merged `7944e64` (Round 137 PASS after Round 136 PARTIAL remediated — TD-155/TD-156 refs; TD-148..TD-157 candidates, benchmark-neutral). **D74** (question follow-through — run-quality roadmap #4) merged `6935980` (Round 138 PASS, audited `e39e4f3`, branch tip `ed56d0c`; pair: **`answered_lexical@5` 42.7 % → 69.5 %**, `answered_any@5` 52.2 % → 79.0 %, `id_leakage` 16.0 % → 9.3 %, activation count 7; degraded 4.4 % → 6.2 % disclosed); **cleanup-D74** merged `f09aafc` (Round 139 PASS — additive D74 tests + TD-158..TD-164, benchmark-neutral). **D75** (staggered activation: per-tick active budget — run-quality roadmap #5) merged `b538825` (Round 140 PASS, audited `42a84f0`, branch tip `b085fea`; pair: max active 20 → 8, 60/80 ticks at cap 8, tokens 7.70 M → 3.93 M, degraded 6.2 % → 2.3 %, tick p95 40.6 s → 28.6 s; negatives disclosed); **cleanup-D75** merged `56074fd` (Round 141 PASS — additive pacing fallback test + TD-165..TD-171, benchmark-neutral). **D76** (S2 short-horizon social updating — run-quality roadmap #6) merged `32ec76b` (Round 142 PASS, audited `cdb07cb`, branch tip `82b2287`; pair: S2 commits 5/15 → 14/14, `E_EVIDENCE_UNRESOLVED` 9 → 0, but committed `RELATIONSHIP_DELTA` = **0** — negative result recorded); **cleanup-D76** merged `c74b68a` (Rounds 143/144 PASS — S2 fallback test + TD-172..TD-178, benchmark-neutral). **D77** (verification probe at protocol v2 — run-quality roadmap #7) merged `9355b9e` (Round 146 PASS after Round 145 PARTIAL remediated, audited `7a829c6`, branch tip `6a067df`; D71 → D77 close-out: tokens/tick −41 %, lexical answerhood 39 % → 52 %, name validity 0.877 → 0.937, max active 20 → 8, S2 commits 5 → 11; negatives: speech id leakage 19 % → 26 %, `RELATIONSHIP_DELTA` 0, closures 49 → 42); **cleanup-D77** merged `ac2267d` (Round 147 PASS — register-only, TD-179..TD-181 candidates): **the run-quality roadmap (D71 → D77) is complete** (with the autonomy D44–D52+D70 and integration D53–D60 roadmaps). **D62** (tick plumbing truth + prompt/validator consistency — post-roadmap queue) merged `d3d2440` (Round 148 PASS, audited `4b9e61a`, branch tip `3e2c6ee`; `stage_ms`/`conflicts`/`commit_tx_id` real + digest-excluded, conflict tuple end to end, `E_CONTEXT_STALE` live, T7 ownership placed+unplaced, `utterance` alias collapsed; one digest note: the exclude-set change moved the pinned digest once — corrected and recorded); **cleanup-D62** merged `5a99720` (Round 150 PASS after Round 149 PARTIAL remediated — TD-182 line ref; TD-182..TD-189 candidates, benchmark-neutral; the first cleaner pass wrote the stale D77 evidence and the loop re-ran it). **D63** (contract/telemetry compression + module split — post-roadmap queue #3) merged `370d191` (Round 151 PASS, audited `563c422`, branch tip `dac0c3a`; 52 files, +4,784/−3,086: `turn.py`/`tick_engine.py` split behind unchanged surfaces, `TurnDiagnostics` sub-model digest-excluded by construction, `domain/prompts_pl.py` (405 lines) with byte-identical prompts, bare-ticket comment guard, mypy on test helpers + ratcheted complexity ceiling; manifest identical → `mock_restamp`); **cleanup-D63** merged `d75fc3d` (Round 153 PASS after Round 152 PARTIAL remediated — TD-127/133/173 refs; TD-190..TD-197 candidates, docs/register-only, benchmark-neutral). **D64** (testing depth — post-roadmap queue #4) merged `4d82709` (Round 154 PASS, audited `72886b0`, branch tip `86c3ae1`; test-only: 6 Hypothesis property suites, 14 client cassettes over `httpx.MockTransport`, coverage ratchet baselined, golden trace + round-trip, gatekeeper model test; **2 findings recorded as xfail: D64-OBS-1 activation duplicate keys, D64-OBS-2 serial-vs-batched digest divergence via `batch_ids`**); **cleanup-D64** merged `363e7bf` (Round 155 PASS — register-only: TD-198/199/200 registered, benchmark-neutral). **D68** (human-first local loop — post-roadmap queue) merged `52497df` (Round 156 PASS, audited `72366f1`, branch tip `c483f29`; `make bootstrap`/`doctor`/`test-fast`/`test-full`, `.PHONY` fix + check, WORKFLOW banner; README block architect-owned after the scope-violation triage); **D84** merged `dcbef50` (Round 174 PASS — process diet: cleanup-skip rule, `check_dead_references` skips the evidence registers, header-slug + `ImplementerWrite` lessons as policy; cleanup SKIPPED per D84-D1, register folded by the architect: TD-224/TD-225). **D84** merged `dcbef50` (Round 174 PASS) and is archived; the state-rating roadmap (D79 -> D84) is complete. **D85** (workflow trust hardening + loop robustness — external workflow-harness review triage; owner: "go with D85" + "#2 will be label") merged `459a78b` (Round 175 PASS, audited `7cee955`, branch tip `58f8fbf`); cleanup SKIPPED per D84-D1 (0 qualifying paths), register folded by the architect. **D87** (two read-only demos — town 2D + society view, `examples/`-only) merged `faa7b3c` (Round 176 PASS, audited `7e5dc3b`, branch tip `59ed1e6`); cleanup SKIPPED per D84-D1 (0 qualifying paths). **D88** (playback controls + legibility pass for the demos, `examples/`-only) merged `d422c4a` (Round 178 PASS after Round 177 FAIL remediated, audited `8a1655d`, branch tip `a1a9854`); cleanup SKIPPED per D84-D1 (0 qualifying paths). **D89** (indefinite runs, demo-only — `examples/`-only) merged `25e8184` (Round 179 PASS, audited `e26c166`, branch tip `9225df2`); cleanup SKIPPED per D84-D1 (0 qualifying paths). **D88-a** (live rewind-and-continue + T5 replay playback fixes, `examples/`-only) merged `cd14667` (Round D88-a-R1 PASS, audited `7a1faf7`, branch tip `d684997`); cleanup SKIPPED per D84-D1 (0 qualifying paths). **D86-a** (docs & claims truth pass, docs/tests-only) merged `210cdb5` (Round D86-a-R2 PASS after a BLOCKED-handoff triage; audited `3689014`, branch tip `40702f2`; README truth fixes `23a21b8` by the architect per D86-a-D8); cleanup SKIPPED per D84-D1 (0 qualifying paths). **D86-b** (CI enforcement, workflow/docs/tests-only) merged `aabad19` (Round D86-b-R2 PASS after a BLOCKED-handoff triage; audited `6310f1d`, branch tip `fd03db6`; README M6 truth fix `3f9550b` by the architect per D86-b-D8); cleanup SKIPPED per D84-D1 (0 qualifying paths); post-merge CI: not dispatched (no GitHub token/gh CLI/network in the sandbox). **D91 (engine truth: S2 coverage, reflection bounds, temporal location history, trust semantics — owner delegation 2026-12-25) merged `ec79cbd` (Round D91-R1 PASS, audited `bafa4d3`, branch tip `cc6cd49`; recorded 80-tick pair: distinct S2 reflecting agents 1 → 13, summary cuts 0/0, KNOWS edges 22 → 157 with out-of-chain 3 → 138, `PAY_GOLD`/`E_DISTRUST` 0 → 0 recorded negative, degraded 1.83 % → 0.72 %); **cleanup-D91 merged `37fb7e4` (Round D91-R3 PASS after Round D91-R2 FAIL on a main-behind worktree — process artefact, no content finding; docs/register/archive-only, benchmark-neutral: TD-249 done, TD-261..TD-264 registered); **D92 merged `a6109e6` (Round D92-R2 PASS after Round D92-R1 FAIL on the timeline dedupe; `examples/`-only, cleanup SKIPPED per D84-D1; live transit snapshot, no phantom `player:*` square, `MOVE_TO` player agency, society S2 timeline dedupe carrying `proposal_id`, deterministic topology-reflecting trust layout).** With D91 + cleanup-D91 + D92 merged, the owner delegation of 2026-12-25 ("I want it to actually do something, go with D91 and D92, under my delegation") is **complete.** **D92-a merged `5c44b88` (Round D92-a-R1 PASS; `examples/`-only, cleanup SKIPPED per D84-D1: uppercase action tags with targets in the town2d feed/list/panel/tooltip and the society Actions panel, as-of-tick aware).** **D93 merged `de03b2b` (Round D93-R2 PASS after R1 PARTIAL remediated; `src/` gate → full cleanup-D93 ACTIVE: addressee on the S1 prompt path + D74 `PYTANIA` back, `E_TARGET_LEFT`, identity via `SPEAK_TO.introduces_as` + per-observer `CALLS` claims with lies allowed, `(nieznajomy)` placeholders, name-free engine text, C15/INV-16; pair: 4 `E_TARGET_LEFT`, 113 introductions / 28 claimed strings, 5,319 placeholders, 0 leak findings; negatives disclosed: degraded 0.71 % → 5.32 % `E_SCHEMA_TYPE`, `name_match_ratio` 0.943 → 0.749, S2 id_leakage 2/14).** **cleanup-D93 merged `e0e5c12` (Round D93-R2 PASS after R1 PARTIAL: TD-160 closed, TD-278..TD-286 registered, refs refreshed, D91 review archived, benchmark-neutral).** **D94 merged `23f82b9` (Round D94-R1 PASS; `src/` gate → cleanup-D94 ACTIVE: named participant `player:<id> (<claim|nieznajomy>)` + `introduces_as`/`CALLS` to `:Player`, `SPEAK_TO` → `player:alice`, replies/questions close both ways, trust-neutral human speech, same-tick attribution, player commands out of adapter dispatch + per-command fault isolation, `you (alice)` labels; pair: degraded turns 1.92 % → 3.61 %, `answered_any@5` 0.740 → 0.758, closures 57/58; S2 id_leakage 1/14 disclosed).** **cleanup-D94 merged `f954d78` (Round D94-R2 PASS after R1 PARTIAL: TD-265/270/273 closed + archived, TD-288..TD-295 registered, TD-287 moved live, benchmark-neutral).** **D95 merged `45a9a67` (Round D95-R2 PASS after R1 PARTIAL; `src/` gate → cleanup-D95 ACTIVE: `AgentDecision.dialogue` on any action as an appended `speak` write (before the action for `MOVE_TO`), listener = target or `(do wszystkich)` broadcast, neutral/trust-free/public, stimulus wakes witnesses; residual schema repair fallback; TD-287 bridge `--capture-rejections`; display-name→key target repair; pair: degraded turns 3.28 % → 0.19 %, `E_SCHEMA_TYPE` dialogue class 96/15 → 0/0, 136 dialogue-on-action commits; negatives: answerhood 67.65 % → 63.55 %, `name_match_ratio` 0.7105 → 0.5447, S2 id_leakage 2/14 → 0/14).** **cleanup-D95 merged `fb89e49` (Round cleanup-D95-R2 PASS after R1 PARTIAL: TD-266/TD-287 closed + archived, TD-296..TD-300 registered, 47 refs refreshed, benchmark-neutral).** **D96 merged `bd41147` (Round D96-R2 PASS after R1 PARTIAL; `src/` gate -> full cleanup-D96 ACTIVE: Living world roadmap #1 — calendar, clock and day/night cycle: `days_per_year` + night-window config, derived year/season/hour/night/holiday/age/life-stage helpers, read-only `clock_for`/`ClockConfig`/`ClockView` view in `api`, `TickReport` + `WorldStateSnapshot` clock fields (digest-excluded), manifest neutral, mock re-stamp `5161c20`, no provider pair; R1 PARTIAL was the `API.md` default-20 `is_night` mapping, fixed at `11264e8` and test-backed); **cleanup-D96 merged `4c5a16c`** (Round cleanup-D96-R1 PASS, docs/register/archive-only, benchmark-neutral: TD-301..TD-305 registered, 48 shifted refs refreshed).** Board: 138 closed gates. **D96-a ACTIVE — Living world roadmap #1a (demo clock theme, `examples/`-only: the bridge forwards the D96 clock view per tick — feed/health/world/society, live and replay, legacy traces derived via `clock_for` — and both demo views drop client-side day math and theme themselves from the viewed tick: night overlay/lamps, four seasons, holiday decorations; deterministic, legible, no `src/` change, manifest neutral, no provider pair; fresh pre-D96-a survey in `SRC_SURVEY.md`).** **D97 ACTIVE — Living world roadmap #2 (age, gender, life stages: `gender` closed `female`/`male` + `birth_tick` on `AgentSeed`/`Agent`/seed template; age/stage derived at render time from the D96 helpers, no stored derived state, no digest move; `AGENT` line `plec`/`wiek`/`etap` + day header `godzina`/`noc` (declared prompt change -> `pair_required` + recorded pair); pure circadian energy rule — night rest recovers more, night activity costs more, no social outcome; consistency check `birth_tick <= tick` + gender domain; `scenarios/scale-20.json` regenerated on a third RNG stream; touches `src/` -> full cleanup).** **D69 is CLOSED — deferred** (PyPI/advisory-DB network outside the sandbox allowlist); **D17 second provider** likewise needs an API key/network.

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

**Owner standing delegation — demo + docs + CI sequence (2026-12-23):** the owner granted the
architect standing permission to run **D89 → D88-a → D86-a → D86-b** autonomously to completion, in
that order, to their docs/tooling-only scope: promote each gate into this file (D89 is demo-only
indefinite runs; D88-a is live rewind-and-continue — live pause/step/stop was already delivered by
D88-D2; D86-a is the docs & claims truth pass; D86-b is CI enforcement), run implementer → auditor
→ remediation via the conductor, record the human merge approval citing this delegation, run
`merge-gate.sh --require-human-approval`, merge/push `main`, fold the cleanup-skip register
updates per D84-D1, and open the next gate. **Stop and wait for the owner** on anything
unexpected: an auditor FAIL/PARTIAL needing a scope change, a `BLOCKED` handoff needing a
waiver/defer/revert, a merge conflict, a new owner decision not covered above, or missing evidence.
**D90 (host transport) stays parked**; nothing outside this sequence is authorized.

**Owner standing delegation — owner-observed run defects (2026-12-25):** the owner reported three defects from a live demo run (S2 only for Kael and trimmed; trust graph ring-looking and unenforced; in-transit agents in `location: —` limbo + player bound to one room with no way to move) and decided: **trust must actually do something**, and the architect is delegated to run **D91 → D92** (plus cleanup-D91) to completion: promote each gate into this file with the architect's decisions, run implementer → auditor → remediation via the conductor, record the human merge approval citing this delegation, run `merge-gate.sh --require-human-approval`, merge/push `main`, do the contract housekeeping, open cleanup-D91 (D91 touches `src/`, so the cleanup is NOT skipped per D84-D1), and promote D92 (`examples/`-only, cleanup-skip eligible) after D91 + cleanup-D91 are merged. **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL needing a scope change, a `BLOCKED` handoff needing a waiver/defer/revert (including a provider-unreachable pair), a merge conflict, a new owner decision not covered above, or missing evidence. Nothing outside D91 → D92 is authorized.

**Owner standing delegation — remaining queue + Living world roadmap (2026-12-27):** the owner granted the architect standing permission to push through the remaining queue and the **Living world roadmap** autonomously to completion, in order — **D93** (speech truth, in flight at the time of the grant), **cleanup-D93**, **D94** (player as a distinct, contactable speaker — owner option B), **cleanup-D94**, **D95** (dispatch and run health), **cleanup-D95**, then the Living world roadmap **D96 → D96-a → D97 → D98 → D99 → D100 → D101 → D102 → D103** (calendar/clock/day-night; demo clock theme — `examples/`-only, cleanup-skip; age/gender/life stages; old-age death and memory; courtship and partnership; intimacy and conception; pregnancy, birth and childhood; worksite location founding; observability, demo and verification run), **plus each gate's cleanup** (every gate touches `src/`, so the full cleaner → auditor cleanup applies). For every gate: promote it into this file with the architect's decisions recorded (the roadmap's decisions on the owner's 2026-12-27 delegation — "go with your gut" — are recorded in [`BACKLOG.md`](BACKLOG.md) § "Living world roadmap"; run a fresh read-only `/survey-src` before promoting the first living-world gate), run implementer → auditor → remediation via the conductor, record the human merge approval citing this delegation, run `merge-gate.sh --require-human-approval`, merge/push `main`, do the contract housekeeping, fold the register updates per the cleanup policy, and open the next gate. **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL needing a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a new owner decision not covered by the recorded decisions in `BACKLOG.md`, or missing evidence. **Plus, after D103 + cleanup-D103:** the **scenario generator** (owner decision 2026-12-28 — a separate component outside the engine, examples-style, no `src/` change; queued in [`BACKLOG.md`](BACKLOG.md) § "Scenario generator"), promoted with its own contract and a fresh survey at that point. Nothing outside this sequence is authorized.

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
- **`WorkflowWrite` for harness-touching gates.** A gate whose diff edits `automation/**` or
  `.pi/**` must declare those paths in `WorkflowWrite:` (comma-separated, repo-relative, e.g.
  `WorkflowWrite: automation, .pi`); the role sandbox, `check-role-scope.sh` and `merge-gate.sh`
  deny undeclared enforcement-script deltas (D85 lesson; the rule is in `docs/engineering/WORKFLOW.md`).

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

Gate: D97
Worktree: .worktrees/d97-age-gender-stages
Branch: feature/d97-age-gender-stages
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/d97-age-gender-stages (AUDIT_ANSWERS.md, AUDIT_REPORT.md)
Lifecycle: implementing
ImplementerWrite: benchmarks/results, world/demo_v1.json
Baseline: main `19e4a8b` (opened 2026-12-29 under the owner's standing delegation 2026-12-27; D96-a merged `a285dd3`; fresh pre-D97 read-only survey in SRC_SURVEY.md § "Latest survey — 2026-12-29"; Living world roadmap #2; prompt change -> pair_required + recorded pair; touches src/world/scenarios -> full cleanup gate after merge)


# D96-a (active) — demo clock theme: day/night + seasons + holidays (`examples/`-only)

**Purpose (owner request 2026-12-27; Living world roadmap #1a).** D96 merged the calendar and the
read-only clock view (`clock_for`, eight `TickReport` fields, `WorldStateSnapshot` fields) but
nothing in the demos shows it: `examples/bridge/server.py` forwards only `ticks_per_day` in
`_feed_row` (`:1313`), hand-computes `world_day` in `health()` (`:1250,1261`), and carries no
clock in `world()`/`society()`; both views re-derive the day client-side from `row.ticks_per_day`
(`examples/town2d/index.html:2744-2746`, `examples/society/index.html:1980-1982`) and have no
theme beyond the dark `:root` block. D96-a makes the demo *feel* the clock — day/night, seasons,
holidays — following the viewed tick in live and replay scrub. The clock values are already on
the `TickReport` the bridge holds (`orchestrator/tick_engine.py:702-716`), so this is an
`examples/`-only change; fresh pre-D96-a survey in [`SRC_SURVEY.md`](SRC_SURVEY.md) § "Latest
survey — 2026-12-28". **`examples/`-only -> cleanup-skip eligible per D84-D1; no `src/` change,
manifest neutral, no provider pair.**

**Decisions (architect, 2026-12-28 at promotion under the owner's standing delegation):**

- **D96a-D1 — boundary.** Writes: `examples/**` (bridge + both views), `tests/unit/**` (new D96-a
  test module; existing demo tests only where a pinned payload/HTML assertion legitimately
  changes — `tests/unit/test_d87_demo_bridge.py:361-400,407-440` pin the exact health/feed key
  sets and must be updated for the added clock keys, disclosed), `docs/guides/RUN_GUIDE.md` §12,
  `docs/engineering/AUDIT_ANSWERS.md`. No `src/**` (if a field is genuinely missing from the
  bridge's data, stop and record a BLOCKED handoff — do not invent one), no `benchmarks/**`,
  `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `.pi/**`, `tools/**`, `Makefile`,
  `README.md`/`TASKS.md`/`BACKLOG.md`/`TECH_DEBT.md`, thesis/DOCX, no new dependency.
  `ImplementerWrite: —`. No new HTTP endpoint, no new CLI flag.
- **D96a-D2 — one clock authority in the bridge.** Resolve one `ClockConfig` per session (live:
  `engine.clock_config`; replay: from `settings` — `days_per_year`/night window are env-driven
  today, keep that, no new flags) and pass it to `TraceView` (`examples/bridge/server.py:1108`)
  so `world_state()` stops defaulting. Forward the eight clock values (`day`, `year`,
  `day_of_year`, `season`, `holiday`, `phase`, `hour_of_day`, `is_night`) on `_feed_row`
  (`:1292-1325`) — the viewed-tick carrier — and on the `health()`, `world(tick)` and
  `society(tick)` payloads. Per-tick source: **the row's own engine-derived fields when the trace
  row carries them** (D96+ traces — the values the engine derived with its own `ClockConfig`);
  otherwise **derive with `clock_for(tick, clock_config)`** (pre-D96 rows parse with model
  defaults — `api/view.py:116-124`). Both paths agree for the same tick+config and are
  deterministic. `health()`'s hand-computed `world_day` is replaced by the derived clock (keep
  `world_day` as a compatibility alias of `day`, or drop it and update `RUN_GUIDE.md:283` + the
  health test — pick one and disclose).
- **D96a-D3 — the theme is a pure function of the clock.** Each view defines one pure function
  (e.g. `themeForClock(clock)`) mapping the clock to a palette + flags: **night overlay** and
  **lamp/glyph intensity** driven by `is_night`/`hour_of_day`; **season visuals** from `season`
  (`wiosna`/`lato`/`jesien`/`zima` — spring bloom/green, summer bright/warm, autumn leaves,
  winter snow/bare trees/frosty ground); **holiday decorations** when `holiday` is set (e.g.
  `boze_narodzenie`: tree/lights on the map + a festive panel tint). No `Math.random`, no
  `Date.now()` in the theme — the same tick+clock always paints the same result. Apply it in
  three places per view: CSS custom properties on `:root` (sky/panel tint), a night-overlay pass
  at the end of the town2d `draw()` loop (`examples/town2d/index.html:2380-2469`) plus lamp
  glyphs in `drawRooms`/`drawAgents`, and a seasonal decoration layer keyed by
  `season`/`holiday`.
- **D96a-D4 — the theme follows the viewed tick, live and replay.** Driven by the clock of the
  **viewed** tick: live feed rows, replay scrub (`/api/feed?tick=N` — already fetched per scrub,
  `town2d:1270-1305`, `society:911-935`) and as-of-tick payloads. Scrubbing across a
  season/year/holiday boundary must visibly change the theme; a future tick's clock must never
  leak into an earlier view. Both views stop re-deriving the day client-side
  (`town2d:2744-2746`, `society:1980-1982`) and read the forwarded clock instead — one source of
  truth.
- **D96a-D5 — legibility and determinism rules preserved.** D88-D5 map bubble cap
  (`town2d:521-524`), D88-D6 trust-graph label/collision cap (`society:1406`), the no-external-URL
  / no-CDN assertion over both HTML files (`tests/unit/test_d88_playback.py:1174-1177`), and the
  canvas-text assertions used by `tests/unit/test_d92_demo_truth.py` must stay green;
  decorations and overlays must not add canvas text spam or hide agent/room labels.
- **D96a-D6 — tests.** Unit tests only (no DB/network/LLM): a new
  `test_d96a_demo_clock_theme.py` module under `tests/unit/` plus bounded extensions — bridge forwards the clock
  on `feed`/`health`/`world`/`society` and equals `clock_for(tick, config)` across a season and a
  holiday boundary; legacy (pre-D96) rows without clock keys fall back to `clock_for`; the pinned
  payload key sets updated; pure-JS `themeForClock` determinism and mapping via the existing node
  + fake-DOM/canvas harness (`tests/unit/test_d92_demo_truth.py:395-440,502`) — day vs night
  palette/overlay, each season, holiday decoration; replay-scrub consistency (scrub across a
  season boundary changes the theme; no future leak) in the shape of
  `test_d88_playback.py:475-877`; a tick with no clock data renders the default theme without
  crashing. Every new test must fail on the pre-gate baseline (state the pre-gate result).
  `make test-fast`, `make lint`, `make typecheck`, `make test-prompts`, `make audit` 0 fail.
  Docs: `RUN_GUIDE.md` §12 bridge-contract keys + theme note under playback/legibility (`:308`).
- **D96a-D7 — out of scope.** `src/**` and any prompt/manifest/pair change; benchmarks; new
  endpoints/CLI flags; D97 (age/gender/life stages — the next living-world gate); thesis/DOCX; CI;
  auth; new dependencies; a UI redesign beyond the clock theme.

**Tasks.**

- **D96a-T1** — bridge clock authority: `ClockConfig` resolution, `TraceView(clock_config=...)`,
  clock forwarded on `_feed_row`/`health`/`world`/`society`, legacy-row fallback (D2) + tests.
- **D96a-T2** — client reads the forwarded clock instead of re-deriving the day, both views (D4)
  + tests.
- **D96a-T3** — pure `themeForClock` + night overlay/lamps + season + holiday visuals in both
  views (D3, D5) + tests.
- **D96a-T4** — live/replay parity: theme follows the viewed tick, no future leak (D4) + tests.
- **D96a-T5** — docs (`RUN_GUIDE.md` §12) + evidence in `AUDIT_ANSWERS.md` (A1–A6).

**Acceptance (binding).**

- **A1** — bridge clock evidence: `file:line` for the config resolution, the `TraceView` wiring,
  and the forwarded clock on each payload; tests proving feed/world/society clock equals
  `clock_for(tick, config)` at a season and a holiday boundary, and that legacy rows (no clock
  keys) derive the same values.
- **A2** — one source of truth: both views read the forwarded clock; the client-side day
  re-derivation is gone (show the diff), with a test proving the display uses the forwarded field
  rather than `ticks_per_day` math.
- **A3** — theme evidence: the pure theme function, its mapping table (day/night, four seasons,
  holiday), the exact draw hooks, and tests for determinism (same tick+clock -> identical output;
  no `Math.random`/`Date.now` in the theme) and each branch.
- **A4** — replay/live parity evidence: a test scrubbing across a season boundary (and a year or
  holiday boundary) shows the theme following the viewed tick, with no future-tick leak.
- **A5** — legibility preserved: D88-D5/D6 assertions, the no-external-URL test, the D92-a /
  demo-truth tests green; disclose any changed pinned assertion and why.
- **A6** — green gates + scope proof: `make test-fast`, `make lint`, `make typecheck`,
  `make test-prompts`, `make audit` 0 fail; diff touches only `examples/**`, `tests/unit/**`,
  `docs/guides/RUN_GUIDE.md`, `docs/engineering/AUDIT_ANSWERS.md`; no `src/**`; manifest neutral
  (no prompt change, no pair, no mock re-stamp).

**Evidence format.** claim + `file:line` + test name + exact command + its output; baseline-fails
evidence for each new test (state the pre-gate result); `make audit` output (`0 fail`); scope
proof.

**Out of scope.** see D96a-D7.

**Definition of done.** A1–A6 hold; the bridge forwards one authoritative clock per tick (live
and replay, custom calendars included, legacy traces derived); both views drop the client-side
day math and theme themselves from the viewed tick's clock (night overlay/lamps, four seasons,
holiday decorations), deterministically and legibly, with the D88/D92 assertions green;
`RUN_GUIDE.md` §12 documents the clock keys and the theme; all gates green; the auditor's PASS
closes D96-a.

**Files to read.** `examples/bridge/server.py:54-61,1108,1199-1205,1247-1400,1455-1526,1562-1596`,
`examples/town2d/index.html:8-20,521-524,812-864,950-1022,1112-1160,1270-1405,2068-2469,2740-2790`,
`examples/society/index.html:8-17,583-650,911-935,1977-2066`,
`src/socius_engine/domain/day_clock.py:85-94,189-349`,
`src/socius_engine/api/view.py:82-95,116-124,165-174,301-337`,
`src/socius_engine/domain/decision.py:555-572`,
`src/socius_engine/orchestrator/tick_engine.py:702-716`, `src/socius_engine/api/__init__.py:90-101`,
`tests/unit/test_d87_demo_bridge.py:89,361-440`, `tests/unit/test_d88_playback.py:81,475-877,1170-1245`,
`tests/unit/test_d92_demo_truth.py:395-440,502`, `docs/guides/RUN_GUIDE.md:209,283,308,440-467`,
`docs/engineering/SRC_SURVEY.md` § "Latest survey — 2026-12-28",
`docs/engineering/BACKLOG.md` § "Living world roadmap" (row 1a, item 11).


# D97 (active) — age, gender, life stages (Living world roadmap #2)

**Purpose.** The Living world roadmap (owner decision 2026-12-27, "go with your gut" delegation;
decisions recorded in `BACKLOG.md` § "Living world roadmap") now has a calendar (D96) but no
people with ages: `AgentSeed` (`domain/ontology.py:118-133`) and `Agent`
(`domain/models.py:75-86`) carry no `birth_tick` and no `gender`, the only `:Entity:Agent`
creation path (`graph/seed.py:183-193` via `_agent_row` `:54-71`) writes neither, and the D96
age helpers (`domain/day_clock.py:263 age_days`, `:273 life_stage_for`) have **no consumer** in
`src/`. D97 gives agents a birth tick and a gender, derives age and life stage at tick `t`
(never stored), renders them in the agent's own `AGENT` line and adds the derived hour +
night cue to the day header (a declared **prompt change** → `pair_required` + a recorded pair),
and makes night *felt* through a pure circadian energy rule (night is felt but not social).
Fresh pre-D97 read-only survey in [`SRC_SURVEY.md`](SRC_SURVEY.md) § "Latest survey —
2026-12-29". **Touches `src/`, `world/` and `scenarios/` → full cleaner → auditor cleanup after
merge.**

**Decisions (architect, 2026-12-29 at promotion under the owner's standing delegation):**

- **D97-D1 — boundary.** Writes: `src/socius_engine/domain/ontology.py` (`AgentSeed`),
  `domain/models.py` (`Agent`), `domain/enums.py` (gender), `domain/day_clock.py` (only if a
  helper needs a derived-years companion), `domain/character.py` (circadian rule),
  `domain/prompts_pl.py` (`DAY_HEADER_TEMPLATE` + any new label constant),
  `orchestrator/context_builder.py` (day header + `_agent_line`), `orchestrator/tick_world.py`
  (pass the derived night flag into the character tick), `graph/seed.py` (`_agent_row` + the
  `Agent` MERGE template), `graph/cypher/checks/*` (the consistency check of D97-D8),
  `orchestrator/consistency.py` + `domain/invariants.py` (check registration),
  `simulation/worldgen.py`, `world/demo_v1.json`, `scenarios/scale-20.json` (regenerated),
  `docs/engineering/API.md` **only if** an exported symbol changes (not expected),
  `tests/**`, `benchmarks/results/**` (mock re-stamp + the recorded pair artefacts),
  `docs/engineering/AUDIT_ANSWERS.md`. `ImplementerWrite: benchmarks/results` (bench-stamp rule
  — the diff adds executable `src/` lines). No `examples/**`, no `migrations/**`, no
  `automation/**`/`.pi/**`/`tools/**`/`Makefile`, no `README.md`/`TASKS.md`/`BACKLOG.md`/
  `TECH_DEBT.md`, no thesis/DOCX, no new dependency, no new setting.
- **D97-D1 correction (2026-12-29, Round D97-R1 after a BLOCKED handoff).** D97-D1 named
  `world/demo_v1.json` as a write, but the gate header carried only
  `ImplementerWrite: benchmarks/results`, so the role sandbox denied the fixture edit and the
  implementer filed the BLOCKED handoff (with the exact three-line patch and the resolved tick-0
  stage table: Kael male 42 y adult, Barris male 31 y adult, Marta female 58 y elder — 2 adults,
  1 elder, 0 children). The header now reads `ImplementerWrite: benchmarks/results,
  world/demo_v1.json` (same precedent as D23); no scope was added — the contract already
  authorized the file (D97-D2/D7 needs the props on every seeded agent).
- **D97-D2 — fields, closed gender set, seed path.** Add `gender: Gender` and `birth_tick: int`
  to **both** `AgentSeed` (`domain/ontology.py:118-133`) and `Agent` (`domain/models.py:75-86`)
  (`extra="forbid"` on both — the schema change and the template change must land together).
  `Gender` is a closed two-value enum (`female`, `male`) in `domain/enums.py` (reject any other
  value at fixture validation). Persist `gender` and `birth_tick` as node props via
  `_agent_row` (`graph/seed.py:54-71`) and the `_NODE_TEMPLATES["Agent"]` MERGE
  (`graph/seed.py:183-193`) — no migration (migrations are index/constraint/backfill only).
- **D97-D3 — `birth_tick` semantics (reconciliation of BACKLOG row 2).** `birth_tick` is an
  integer tick on the world clock and **may be negative** (born before world tick 0). The
  BACKLOG row's "`birth_tick >= 0`" is superseded: at the defaults (20 ticks/day, 20 days/year) a
  year is 400 ticks and the adult threshold is 16 years = 6,400 ticks, so with `birth_tick >= 0`
  every seeded agent would be a child for ~6,400 ticks and no demo or short pair could ever show
  an adult — the roadmap's own stage rules would be dead on arrival. The binding consistency
  rule is **`birth_tick <= tick`** (checked by D97-D8); `birth_tick` is validated as an int
  (`bool` rejected) with no lower bound. The seed population is **adults and elders only** (a
  settled village; no children at seed — children arrive through D101's birth): fixtures give
  every agent a deterministic pre-world birth tick spread across adult (16–54 y) and elder
  (≥ 55 y), with at least one elder and several adults in `world/demo_v1.json` (disclose the
  exact ages/stages at tick 0).
- **D97-D4 — derived, never stored; no digest change.** Age and stage are computed at render/check
  time with the D96 helpers from the engine's clock config: `age_days = (tick - birth_tick) //
  ticks_per_day` (`domain/day_clock.py:263`), `life_stage = life_stage_for(age_days,
  days_per_year=...)` (`:273`), `years = age_days // days_per_year`. Nothing derived is written to
  the graph and **no `TickReport`/`WorldStateSnapshot` field is added** — `deterministic_digest()`
  must not move (`tests/e2e/test_determinism.py`, `orchestrator/consistency.py:118-123`). A
  renderer facing `birth_tick > tick` (a malformed fixture) clamps the age to 0 for that render
  instead of crashing the tick — the D97-D8 check is what reports it.
- **D97-D5 — the prompt change (declared → `pair_required`).** One vocabulary end to end: the
  prompt uses the same ASCII tokens as the graph/model (`female`/`male`, `child`/`adult`/`elder`)
  and ASCII Polish labels like the other prompt constants (`DZIEN`, `faza`). (a) The day header
  `DAY_HEADER_TEMPLATE` (`domain/prompts_pl.py:199`, rendered `context_builder.py:224-235`) gains
  the derived hour and the night cue from the configured window: `DZIEN %(day)s |
  faza=%(phase)s | godzina=%(hour)s | noc=%(night)s` where `godzina = hour_of_day(tick,
  ticks_per_day=...)` (`0..23`) and `noc` is `tak`/`nie` from `is_night(tick,
  ticks_per_day=..., night_start_hour=..., night_end_hour=...)`. (b) `_agent_line`
  (`context_builder.py:795-811`) gains, **appended after the existing fragments and only when
  the props are present**, `plec=<female|male>`, `wiek=<N>l` (`years`, integer), `etap=<child|
  adult|elder>` — an agent without the props keeps its `AGENT` line byte-identical (the D39/D45
  pattern; the mock/scripted parsers at `api/mock.py:60-69`/`simulation/scripted_inference.py:74-84`
  read the key only). Depth lines (`context_builder.py:972,1048`) and the snapshot renderer
  (`graph/serializer.py:144-152`) are **not** changed. Season/holiday prompt rendering stays out
  of scope.
- **D97-D6 — night is felt, not social (pure circadian rule).** `domain/character.py:38
  character_tick` and `:71 character_needs_tick` gain an `is_night: bool = False` keyword: an
  active agent decays **−0.03** energy at night (vs −0.02 by day) and a resting agent recovers
  **+0.06** at night (vs +0.04 by day); mood drift/bonuses and the social/purpose rules are
  unchanged. `is_night=False` (the default) keeps every existing unit-level number identical;
  the call site `orchestrator/tick_world.py:199` derives the flag from the tick and the engine
  clock config (`is_night(tick_id, ticks_per_day=..., night_start_hour=..., night_end_hour=...)`)
  and passes it — so engine-level pins that traverse night ticks move and must be re-pinned and
  disclosed (`tests/unit/test_d39_character.py`, `tests/integration/test_d39_character.py:189,
  334-343`, `tests/integration/test_d45_needs_tick.py:140-148`). No social outcome, no mood
  change, no new setting.
- **D97-D7 — worldgen determinism (D73 rule) + fixtures.** The new draws go on a **third,
  distinct RNG stream** (a new salt constant in `simulation/worldgen.py`, not `rng` and not
  `extra_rng = seed^0xD56`) so neither existing stream's draw order nor value changes. Proof
  required in evidence: for the pinned seed (42, 20 agents) every pre-D97 field
  (`mood`/`energy`/`gold`/routes/items/confidence) is **identical** to the pre-gate generator;
  only `gender`/`birth_tick` are new. `scenarios/scale-20.json` is regenerated (the byte-identity
  test `tests/unit/test_d56_worldgen.py:101-112` and the pinned RNG numbers `:182-205` updated,
  disclosed); `world/demo_v1.json` gains `gender`/`birth_tick` for every agent (deterministic
  adult/elder mix, D97-D3).
- **D97-D8 — consistency / invariants.** Add a Cypher check enforcing **`birth_tick <= tick`**
  and **`gender IN ['female','male']`** for every `:Entity:Agent` — either extending
  `C04_tick_regression.cypher` (which already walks entity timestamps vs the world tick) or a new
  `C16_*.cypher`; register it in `domain/invariants.py` (`CHECKS`) and
  `orchestrator/consistency.py` (`RULES`) and prove it with an integration test that a violating
  graph is reported (and a clean graph stays green). `AgentSeed.gender` rejects an unknown value
  and `birth_tick` rejects a bool at model validation (unit-tested).
- **D97-D10 — architect V3 base pre-run (done 2026-12-29, before the loop started; two runs
  disclosed).** Base arm `B_D97_base` run from a detached checkout of the branch base `19e4a8b`
  (`PYTHONPATH=<checkout>/src`) against a freshly reset `neo4j` database, no implementer running:
  `--arm B_D97_base --ticks 80 --seed 42 --s2 --system2-every 5 --batch-size 16 --pause 0
  --budget-tokens 12000000 --cognitive-budget 8 --capture-rejections --workers 1 --database
  neo4j`. **Run 1:** `commit=19e4a8b…`, `dirty=false`, `reset_verified=true`, `incomplete=false`,
  degraded **3/105 turns = 2.86 %** (`E_REF_UNKNOWN_AGENT` 3), `conflict_retry` 5, 130 calls,
  842,419 tokens, `wall_s` 340.83 — **its artefacts were lost** when the architect removed the
  checkout (they were gitignored inside it): recorded as a process slip. **Run 2 (the pair's base
  arm):** same commit/params, 80 ticks completed, `dirty=false`, `reset_verified=true`,
  `incomplete=false`, degraded **0/88 turns = 0.0 %**, `degraded_reasons {}` (recorded as a
  zero), `conflict_retry` 2, 107 calls, prompt 603,281 / completion 96,923 / **total 700,204
  tokens**, `wall_s` 308.86. The two runs differ (105 vs 88 turns, 3 vs 0 degraded): a single-seed,
  single-provider pair is observability, not a distribution — the deterministic mechanism tests
  remain the proof. **Surviving artefacts:** `/tmp/d97-base-arm/ab-armB-d97-base/{base-manifest.json,
  summary.json,trace.jsonl}` (read-only for the implementer). The **implementer copies them into
  the gate worktree's `benchmarks/results/external/ab-armB-d97-base/`** (force-add `trace.jsonl`,
  per WORKFLOW) and runs **only the post arm** (`B_D97` at the implementation commit, same params,
  on the isolated `:7688` container, `dirty=false`, resolved model id) so the pair is base
  `19e4a8b` (run 2) vs post. Nobody else touches the arm DBs while an arm runs (D95-D4 collision
  lesson).
- **D97-D9 — out of scope.** Old-age death and memory (D98); courtship/partnership (D99);
  intimacy/conception (D100); pregnancy/birth/childhood rules incl. minor-action restrictions
  (D101); worksite founding (D102); observability fields, demo rendering, verification run
  (D103); season/holiday prompt rendering; `examples/**`; migrations; new settings; any prompt
  change beyond D97-D5.

**Tasks.**

- **D97-T1** — model + storage: `Gender`, `AgentSeed`/`Agent` fields, `_agent_row` + `Agent`
  MERGE template, fixture validation (D97-D2) + tests.
- **D97-T2** — worldgen third stream + regenerated `scenarios/scale-20.json` + `world/demo_v1.json`
  props (D97-D3, D97-D7) + determinism proof + tests.
- **D97-T3** — prompt rendering: day header `godzina`/`noc`, `AGENT` `plec`/`wiek`/`etap`
  (D97-D4, D97-D5) + exact-line and stage-boundary tests.
- **D97-T4** — circadian character rule + call site wiring + re-pinned numeric tests (D97-D6).
- **D97-T5** — consistency check + invariants/consistency registration + integration test
  (D97-D8).
- **D97-T6** — manifest eligibility, recorded provider pair (`deepseek-flash`, 80 ticks, seed 42,
  resolved model id, `dirty=false`), mock re-stamp (D97-D5), evidence in `AUDIT_ANSWERS.md`
  (A1–A8).

**Acceptance (binding).**

- **A1** — model/storage evidence: `file:line` for `Gender`, both models, `_agent_row`, the MERGE
  template; tests that a seeded fixture writes `gender`/`birth_tick` onto the node and that an
  unknown gender / bool `birth_tick` is refused.
- **A2** — worldgen/fixture evidence: the third-stream proof (pre-D97 field values identical for
  the pinned seed, only the two new fields added), `scenarios/scale-20.json` regenerated with
  the byte-identity test updated, `world/demo_v1.json` ages/stages table at tick 0 (≥ 1 elder,
  several adults, no children — counts disclosed).
- **A3** — prompt evidence: the rendered day header with `godzina`/`noc` at day and night ticks
  (exact lines) and the `AGENT` line with `plec`/`wiek`/`etap`; a test that advancing the tick
  moves age/stage and that child/adult/elder boundaries (15y 364d / 16y / 54y / 55y) render the
  right `etap`; an agent without the props renders the pre-D97 line byte-identically.
- **A4** — circadian evidence: night-vs-day active decay (−0.03 vs −0.02) and resting recovery
  (+0.06 vs +0.04) unit-tested, mood/social/purpose unchanged, `is_night=False` reproduces the
  pre-D97 numbers, the call site passes the derived flag (file:line + an engine-level test at a
  night tick), and a statement that no social outcome was added.
- **A5** — consistency evidence: the check text/registration (`file:line`), an integration test
  that a violating graph (`birth_tick > tick` or an out-of-set gender) is reported, and a clean
  graph staying green.
- **A6** — manifest + pair evidence: `pair_required` eligibility record (which hashes moved),
  the recorded pair base vs post (80 ticks, seed 42, `deepseek-flash`, resolved model id,
  `dirty=false`) with counts for degraded rate, answered@5, `id_leakage`, tokens and stage
  distribution (zeros recorded as negatives), and the mock re-stamp if due.
- **A7** — green gates: `make test-fast`, `make lint`, `make typecheck`, `make test-prompts`,
  `make audit` 0 fail, integration/concurrency; baseline-fails evidence for every new test.
- **A8** — scope proof: allowed paths only (`ImplementerWrite: benchmarks/results` respected;
  `check-role-scope.sh` OK); no `examples/**`, no migration, no digest move, no new setting.

**Evidence format.** claim + `file:line` + test name + exact command + its output; baseline-fails
evidence for each new test (state the pre-gate result); `make audit` output (`0 fail`); scope
proof; every count stated, a zero recorded as a negative result.

**Out of scope.** see D97-D9.

**Definition of done.** A1–A8 hold; every seeded agent carries `gender` (closed `female`/`male`
set) and a `birth_tick` (`<= tick`), age and stage are derived at render time from the D96
helpers with no stored derived state and no digest move; the day header renders the derived hour
and night cue and the `AGENT` line renders `plec`/`wiek`/`etap` (absent props → byte-identical
pre-D97 line); night makes active work cost more and rest recover more through a pure,
unit-tested rule with no social outcome; a Cypher check enforces `birth_tick <= tick` and the
gender domain; `scenarios/scale-20.json` is regenerated with existing draws unchanged; the
manifest records `pair_required` and the recorded pair is in evidence; all gates green; the
auditor's PASS closes D97.

**Files to read.** `src/socius_engine/domain/ontology.py:118-133,377-410`,
`domain/models.py:75-86`, `domain/enums.py:64-76`, `domain/day_clock.py:85-94,189-349`,
`domain/character.py:30-100`, `domain/prompts_pl.py:190-215,331`,
`orchestrator/context_builder.py:220-240,790-815,968-1048`, `orchestrator/tick_world.py:150-266`,
`graph/seed.py:54-71,183-193`, `graph/cypher/checks/C04_tick_regression.cypher`,
`domain/invariants.py:23-138`, `orchestrator/consistency.py:20-123`,
`simulation/worldgen.py:19-345`, `world/demo_v1.json`, `scenarios/scale-20.json`,
`tools/prompt_manifest.py:214-263,576-760`, `tests/unit/test_d56_worldgen.py:101-205`,
`tests/unit/test_d39_character.py`, `tests/unit/test_d45_character.py`,
`tests/unit/test_context_builder.py:113-194`, `tests/unit/test_prompt_manifest.py:150-160,441-497`,
`tests/e2e/test_determinism.py:27-38`, `docs/engineering/SRC_SURVEY.md` § "Latest survey —
2026-12-29", `docs/engineering/BACKLOG.md` § "Living world roadmap" (row 2).

---

## Gate history index

Full text (D96-a, D96/cleanup-D96, D95/cleanup-D95, D94/cleanup-D94, D93/cleanup-D93, D92-a, D92, D91/cleanup-D91, D86-b, D86-a, D88-a, D89, D88, D87, D85, D49/cleanup-D49, D48/cleanup-D48, D47/cleanup-D47, D46/cleanup-D46, D45/cleanup-D45, D44/cleanup-D44, D43/cleanup-D43, D37/cleanup-D37, D39/cleanup-D39, D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D85 workflow trust hardening + loop robustness (external workflow-harness review triage) | Round 175 | accepted; merged `459a78b` — harness/docs/tests-only (21 files, +899/−224): sandbox `~/.pi/agent` allowWrite removed + `guardPaths` protects `bin/`/settings/models/trust/extensions (5/5 agent targets blocked), implementer/cleaner denied `automation/**`+`.pi/**` with the `WorkflowWrite:` header honoured by sandbox/scope/merge-gate, `remediation_rounds`/`steps` persisted across resume, one gate-key sanitiser + real-branch phase, `approvals.mjs answer` requires explicit `--by` (+4 call sites), honest trust-model label in `WORKFLOW.md`; named skips `make test-sandbox`/`make typecheck-extensions` (npm E403, CI-verified); zero provider arms; **cleanup skipped per D84-D1** (architect folded TD-226/TD-227 + `WorkflowWrite` header guidance) | archive |
| D87 read-only demos: town 2D + society view (owner ask 2026-12-23; examples-only) | Round 176 | accepted; merged `faa7b3c` — examples/tests/docs-only (6 files, +4,425/−245): stdlib host bridge `examples/bridge/server.py` (live with `deadline_ms=120000` + replay; `/api/health`, `/api/feed` over TraceView, `/api/world`, `/api/society`, D59 `/api/say`+`/api/act`, 127.0.0.1 only, 409 in replay), canvas views `examples/town2d/index.html` + `examples/society/index.html` (no CDN, no build step), `test_d87_demo_bridge.py` (21 passed / 1 named skip: TCP loopback bind blocked by the role sandbox), `RUN_GUIDE.md` §12; no `src/` change, manifest unchanged, zero provider arms; **cleanup skipped per D84-D1** (architect folded TD-241..TD-243 + README pointer) | archive |
| D88 demo playback controls + legibility pass (owner ask 2026-12-23; examples-only) | Round 178 (Round 177 FAIL remediated) | accepted; merged `d422c4a` — examples/tests/docs-only (8 files, +4,471/−888): live `POST /api/control` pause/step/resume/stop with `health` state fields, `feed?tick=N` + `world?tick=N` + `society?tick=N` (graph-at-tick temporal LOCATED_IN/KNOWS + feed-derived task counts; `fixture-derived` fallback labelled), transport bar + scrub in both views, town-2D legibility (≤3 collision-placed bubbles in a top lane, conversation panel, thoughts separate, labelled room zones, gridded 16 px agents, collision-avoiding short labels, zoom/pan, in-transit on route), society hover/labels; 33 tests passed / 1 named skip; no `src/` change, manifest unchanged, zero provider arms; **cleanup skipped per D84-D1** (architect folded TD-244..TD-249 + README/API links) | archive |
| D89 indefinite runs, demo-only (owner delegation 2026-12-23; examples-only) | Round 179 | accepted; merged `25e8184` — examples/tests/docs-only (6 files, +918/−320): `--max-wall-minutes` + `--max-tokens` (S1 counted; `tokens_counted_scope: "s1"`) guards stop through the D88 stop path with typed `stopped_reason` (`user_stop|max_wall_minutes|max_tokens|ticks`), `health` adds `{uptime_s, world_day, trace_bytes, rss_mb, tokens, stopped_reason, max_wall_minutes, max_tokens, tokens_counted_scope}`, 420-tick mock soak (102.1 s, RSS 78.73→114.73 MiB, trace 7.55 MB, days 1→21, 45 open tasks; 410/420 degraded from mock `E_REF_UNKNOWN_NODE`), 7 new tests (40 passed / 1 named skip; fast suite 1990 passed / 1 skipped), RUN_GUIDE §12 'Run until you stop'; no `src/` change, manifest unchanged, zero provider arms; **cleanup skipped per D84-D1** (architect folded TD-250..TD-253) | archive |
| D88-a live rewind-and-continue (owner ask 2026-12-23; examples-only) | Round D88-a-R1 | accepted; merged `cd14667` — examples/tests/docs-only: `POST /api/control {"action":"rewind","tick":N}` (live only) → pause loop + `save_session` into the demo dir + `engine.rewind(N, session_dir=…)` → bridge paused at N (`ticks_completed=N+1`, `rewind_count++`), `resume`/`step` continue at N+1, typed 400/409s (`bad_tick`, `tick_out_of_range`, `replay_mode`, `rewind_failed`); feed serves the rewritten trace (no rows past N); `⏪` rewind control + cache reset in both views; **T5 owner-reported replay defects**: `society` `collectTrustGraph` null-deref fixed + `town2d` degraded-turn normalisation/guards, `scheduleScrubTick` state fix (rapid/next seek during play), explicit full-trace horizon (`horizonMinTick/horizonMaxTick`), node stub-DOM/fetch regression harness (`test_d88a_rewind.py`, 9 cases, fails before fix); **T5 symptom 1 (degraded-replay crash) not reproduced on any of the 7 archived traces** (recorded); no `src/` change, manifest unchanged, zero provider arms; **cleanup skipped per D84-D1** (architect folded TD-254..TD-256, TD-246 note) | archive |
| D86-a docs & claims truth pass (owner delegation 2026-12-23; docs/tests-only) | Round D86-a-R2 (BLOCKED handoff triaged) | accepted; merged `210cdb5` — docs/tests-only (branch 4 files, +331/−253; README fixes by the architect on main `23a21b8`): ARCHITECTURE `:6` status + `:38`/`:386` `view` text renderer (`--tui` accepted and discarded); `API.md` now documents **52/52** pinned `api.__all__` names (9 added: `IngressStatus`, `DriverLock`, `ENTRY_POINT_GROUP`, `unregister_adapter`, `validate_adapter`, `AdapterProtocolError`, `AbstractEnvironmentAdapter`, `AgentTurnReport`, `AdapterFailure`); README truth fixes (role split implemented, M6 `252.73 s @ 9.82 % ACTIVE` vs `benchmarks/scale.json`, M4 count dropped, quick-start comment, no fake `viewer` compose profile, replay mechanisms named, `consistency-check` in CLI list); `test_d86a_docs_truth.py` ratchet (9/9 pass, 9/9 fail on baseline); no `src/` change, manifest unchanged, zero provider arms; **cleanup skipped per D84-D1** (TD-236 closed, TD-257/TD-258 added) | archive |
| D86-b CI enforcement (owner delegation 2026-12-23; workflow/docs/tests-only) | Round D86-b-R2 (BLOCKED handoff triaged) | accepted; merged `aabad19` — workflow/docs/tests-only (branch 4 files, +424/−180): `.github/workflows/ci.yml` keeps `workflow_dispatch` only (D47 N4 / D86-b-D2) and adds the `coverage-ratchet` job running `make coverage-ratchet` (tests/unit + tests/contract + tests/e2e + the D64-D3 five-module branch-coverage ratchet), all 8 existing jobs intact; `test_d86b_ci_parity.py` (12/12 pass, 10/12 fail on the pre-gate baseline, 5/5 delete-the-code mutations detected); `WORKFLOW.md` § CI lists the dispatched-run suites (TD-238 closed); README M6 truth fix (dispatch-only trigger + coverage-ratchet job) by the architect on main `3f9550b` per D86-b-D8; no `src/` change, manifest unchanged, zero provider arms; `make coverage-ratchet` 5/5 modules PASS (clean env; exported provider keys trip the pre-existing `test_settings_defaults_to_no_key` — recorded); **cleanup skipped per D84-D1** (TD-238 done, TD-259/TD-260 added); post-merge CI: not dispatched (no GitHub token/gh CLI/network in the sandbox) | archive |
| D91 engine truth (S2 rotation, 400-char reflection bound, temporal LOCATED_IN history, trust semantics — owner delegation 2026-12-25) | Round D91-R1 | accepted; merged `ec79cbd` — src/tests/tools/harness/benchmarks (45 files, +45,811/−589): deterministic S2 rotation over located agents, single `S2_SUMMARY_MAX_CHARS = 400` bound with explicit `…`, `T19_arrive` fresh-stay `CREATE` (temporal history), trust semantics (`SYSTEM_PROMPT` clause, `T24_relation_note` acquaintance write, repairable `E_DISTRUST` deal gate, `trusted_company` activation modulation + manifest knob); recorded 80-tick pair (seed 42, `deepseek-flash`, `dirty=false`): distinct S2 reflecting agents 1 → 13, summary cuts 0 → 0 (max 377), KNOWS edges 22 → 157 (out-of-chain 3 → 138), `SPEAK_TO` 308 → 356, `PAY_GOLD` 0 → 0, `E_DISTRUST` 0 → 0 (recorded negative; deterministic tests prove the gate), degraded 9 (1.83 %) → 4 (0.72 %), tokens 3,605,494 → 3,871,248 under the reconciled D91-D6 `--budget-tokens 12000000` line (`38e0c17`); manifest `pair_required`, mock re-stamp `f2abae18…` → `9fdd67a9…`; **cleanup-D91 opened** (touches `src/`) | archive |
| cleanup-D91 | cleanup Round D91-R3 (Round D91-R2 FAIL: main-behind worktree) | accepted; merged `37fb7e4` — docs/register/archive-only, benchmark-neutral (3 files, +312/−177): TD-249 `done` + archived, D91-A8 handoff rows **TD-261** (agent_id observability gap) / **TD-262** (`T9_idle` reflection-kind ambiguity) / **TD-263** (D91-D6 budget-line reconciliation, closed-by-note) / **TD-264** (trust-graph edge-list harness field) registered, 50 shifted line refs refreshed, D83/D84 review blocks archived; 174 live TD rows; `make audit` 0 fail 0 warn | archive |
| D92 demo truth + player agency (owner delegation 2026-12-25; examples-only) | Round D92-R2 (Round D92-R1 FAIL remediated) | accepted; merged `a6109e6` — examples/tests/docs-only (9 files, +2,272/−585): live `_graph_snapshot()` transit shape + route rendering (`in transit: <from> → <to> (N%)`), no phantom `player:*` square (binding label/`you` marker), `MOVE_TO` destination control via `POST /api/act` with typed receipt rejections, society S2 timeline one row per committed proposal (`proposal_id` end to end, legacy kind+summary fallback), deterministic topology-reflecting trust layout with direction/trust sign/edge labels; `RUN_GUIDE.md` §12 updated; no `src/` change; **cleanup skipped per D84-D1** | archive |
| D92-a show the action type in the demos (owner request 2026-12-27; examples-only) | Round D92-a-R1 | accepted; merged `5c44b88` — examples/tests/docs-only (6 files, +1,376/−333): uppercase engine action tags with resolved targets in the town2d conversation feed (every command tagged), agent list + selected-agent `Last action` row, map hover tooltip, and the society `Actions` panel (latest action per agent, as-of-tick/replay aware); no stale action on an empty tick; `RUN_GUIDE.md` §12; `test_d92a_action_label.py` (+843, 4 baseline-failing tests); no `src/`/payload change; **cleanup skipped per D84-D1** | archive |
| D93 speech truth (addressee, E_TARGET_LEFT, identity via introduction — owner direction 2026-12-27) | Round D93-R2 (R1 PARTIAL remediated) | accepted; merged `de03b2b` — src/tests/benchmarks (81 files): addressee on the S1 prompt path (`actor -> target` / `(do wszystkich)`) + D74 `PYTANIA` back from graph rows; repairable `E_TARGET_LEFT` commit-time refusal (4 refusals in the pair); `SpeakTo.introduces_as` + `T25_introduce.cypher` witness-scoped per-observer `CALLS` claims (113 introductions, 28 distinct claimed strings, 8 speakers with two variants; 215 final edges, C15/INV-16); observer-scoped names + `(nieznajomy)` placeholders (5,319 refs, 0 leak findings), name-free engine summaries; manifest `pair_required`, recorded 80-tick pair (3.86 M → 4.26 M tokens), mock re-stamp `e763484`; negatives: degraded 0.71 % → 5.32 % (`E_SCHEMA_TYPE`), `name_match_ratio` 0.943 → 0.749, S2 id_leakage 2/14, closures 41 → 56 | archive |
| D94 player as a distinct, contactable speaker (owner option B; 2026-12-27) | Round D94-R1 | accepted; merged `23f82b9` — src/tests/benchmarks/examples labels: observer-scoped Player refs `player:<id> (<claim\|nieznajomy>)` (never an AGENT line), `introduces_as` + `T27` `CALLS` to `:Player`, `SPEAK_TO` may target a Player (T2 MATCH, no phantom Agent, location via the bound agent, `E_TARGET_LEFT` on bound-agent departure), replies/questions close both ways + harness metrics, trust-neutral human speech, same-tick attribution (two Events, no suppression), player commands excluded from adapter dispatch + per-command fault isolation (TD-265 closed), `you (alice)` labels (TD-273); manifest `pair_required`, recorded 80-tick pair (3.87 M → 4.34 M tokens), mock re-stamp `3067aaf1…`; negatives: degraded turns 1.92 % → 3.61 % (`E_SCHEMA_TYPE` 19), S2 id_leakage 1/14, opener/six-gram worse; closures 57/58 | archive |
| D96-a demo clock theme: day/night + seasons + holidays (Living world roadmap #1a; 2026-12-27 owner request) | Round D96-a-R1 | accepted; merged `a285dd3` — examples/tests/docs (9 files): bridge clock authority (`CLOCK_FIELDS`/`clock_config` per session, `TraceView(clock_config=)`, row-first/`clock_for` fallback) forwarding the eight D96 clock fields on `health`/`feed`/`world`/`society`; both views drop client-side `ticks_per_day` day math, read the forwarded clock, and paint a pure `themeForClock` (night overlay + lamps, four seasons, `boze_narodzenie` decorations) from the viewed tick in live and replay scrub with no future leak; `RUN_GUIDE.md` §12 clock keys + theme; 13 new baseline-failing tests; manifest neutral, no `src/`, no pair; cleanup skipped per D84-D1 (12 drifted examples refs refreshed, TD-306 registered) | archive |
| D96 calendar, clock and day/night cycle (Living world roadmap #1; 2026-12-28) | Round D96-R2 (R1 PARTIAL remediated) | accepted; merged `bd41147` — src/tests/benchmarks (25 paths): `domain/day_clock.py` pure derived calendar (`days_per_year` 4..400 divisible by 4, night window `[start, end)` wrapping midnight, `SEASONS` four equal quarters, `hour_of_day` floor mapping, `holiday_for` `boze_narodzenie` last 2 days, `age_days`/`life_stage_for` child/adult/elder at 16/55y), `ClockConfig`/`ClockView`/`clock_for`, fail-closed validators shared by settings/env/`create_engine`/CLI `--days-per-year`/session `profile`/`rewind` mismatch, consolidated `_INT_ENV_FIELDS` int-env decoder, eight additive **digest-excluded** `TickReport` clock fields + `WorldStateSnapshot` fields + 13 `api` exports + `API.md`; derive-only -> **manifest neutral** (hash `0ade27eb…` identical), `mock_restamp` `5161c20` (30/30 + 40/40 rows: `commit`/`wall_s` only, 0 value cells), **no provider pair**; R1 PARTIAL was `API.md:332-334` misstating the default-20 `is_night` mapping (ticks 18-19 are night), fixed `11264e8` + `test_is_night_default_20_tick_day_mapping`; gates: audit 0 fail 0 warn, lint/typecheck/test-prompts clean, 2306 unit/contract/e2e + 229 integration + 6 concurrency passed | archive |
| cleanup-D96 | cleanup Round cleanup-D96-R1 | accepted; merged `4c5a16c` — docs/register/archive-only, benchmark-neutral: TD-301..TD-305 registered as candidates, 48 D96-shifted refs refreshed (TD-105/107/048/149/220/280/240 evidence updates), live table 204 -> 209 rows, cleanup-D95 review archived verbatim; `make audit` 0 fail 0 warn (dead-ref 1761) | archive |
| D95 lower degradation + dialogue on any action (owner direction 2026-12-28) | Round D95-R2 (R1 PARTIAL remediated) | accepted; merged `45a9a67` — src/tests/benchmarks/examples bridge rider (42 files): `AgentDecision.dialogue` legal on any action, committed as one appended `speak` write in the same turn (before the action for `MOVE_TO`), listener = the action's target or `(do wszystkich)` broadcast, neutral tone/no `relation_note`/public, next-tick stimulus wakes listener+witnesses; residual schema repair fallback (R3/R4/R5); TD-287 bridge `--capture-rejections` + `--rejection-excerpt-chars`; display-name→key target repair; prompt clause + `API.md`; manifest `pair_required`, recorded pair base `f954d78` vs post `156c039`: **degraded turns 3.28 % → 0.19 %** (goal ≤ 1 % met), `E_SCHEMA_TYPE` dialogue class **96/15 → 0/0**, 136 dialogue-on-action commits (`BEGIN_TASK` 47, `COMPLETE_TASK` 42, `MOVE_TO` 42, `WAIT` 3, `IMPROVISE` 2), `SPEAK_TO` unchanged; negatives: answered@5 67.65 % → 63.55 %, `name_match_ratio` 0.7105 → 0.5447, S2 id_leakage 2/14 → 0/14, repairs/name-repairs fired 0 | archive |
| cleanup-D95 | cleanup Round cleanup-D95-R2 (R1 PARTIAL remediated) | accepted; merged `fb89e49` — docs/register/archive-only, benchmark-neutral: TD-266 (`dialogue requires SPEAK_TO` class) and TD-287 (bridge rejection excerpts) `done` + archived, TD-296..TD-300 registered, 47 refs refreshed, TD-271 citation corrected, cleanup-D94 review archived; `make audit` 0 fail 0 warn (dead-ref 1724) | archive |
| cleanup-D94 | cleanup Round D94-R2 (R1 PARTIAL remediated) | accepted; merged `f954d78` — docs/register/archive-only, benchmark-neutral: TD-265/270/273 `done` + archived (merged-D94 code+tests), TD-287 moved live, TD-288..TD-295 registered, refs refreshed, cleanup-D93 review archived; audit counts corrected (1709); `make audit` 0 fail 0 warn | archive |
| cleanup-D93 | cleanup Round D93-R2 (R1 PARTIAL remediated) | accepted; merged `e0e5c12` — docs/register/archive-only, benchmark-neutral: TD-160 `done` (one prompt-path query), D93 candidates TD-278..TD-286 registered, shifted refs refreshed, D91 review archived, escaped table pipes; `make audit` 0 fail 0 warn (dead-ref 1659) | archive |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

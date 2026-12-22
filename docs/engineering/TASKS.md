# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 merged; D47 active (owner pass 2026-12-20).** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** merged `d4838f3` (Round 90 PASS, docs-only, benchmark-neutral; TD-050/TD-051/TD-052 candidates); **D47** (narrator-authored plans + D11/D15 riders + CI cost-hygiene rider) merged `4b95ba7` (Round 91 PASS, audited `3e48d3d`, branch tip `3e48d3d`); **cleanup-D47** merged `b0fb8d5` (Round 93 PASS, docs-only, benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit, remediated by conductor sync + Round 93); **D48** (typed world effects — autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) merged `b61f5b0` (Round 94 PASS, audited `142f332`, branch tip `e072d48`); **cleanup-D48** merged `5115742` (Round 95 PASS, docs-only, benchmark-neutral; TD-055..TD-057 candidates); **D49** (movement realism — autonomy roadmap #6, promotes D5) merged `93a2338` (Round 96 PASS, audited `b4af883`, branch tip `e24f5de`); **cleanup-D49** merged `7cd1801` (Round 97 PASS, docs-only, benchmark-neutral; TD-058..TD-063 candidates); **D70** (provider-run efficiency — V1 prompt-diff classifier, V4 matrix workers, V5 budgets + degraded-rate reporting, V6 eligibility rule, V3 pre-run procedure, riders R-a/R-b) merged `450f920` (Round 99 PASS, audited `fefbb82`, branch tip `d1dca16`); **cleanup-D70** merged `3764132` (Round 100 PASS, docs-only, benchmark-neutral; TD-009 done, TD-064/TD-065 candidates); **D50** (living-simulation evaluation + dialogue quality — promotes D13/D22/D21-a; riders D17 + degradation target) merged `8c6950d` (Round 101 PASS, audited `686a110`, branch tip `c4fa97c`); **cleanup-D50** merged `84caeb5` (Round 103 PASS after Round 102 FAIL on an unapproved `src/` comment edit + stale audit quote, remediated; TD-066..TD-071 candidates); **D51** (improvised acts + declarative task conditions) merged `15078dc` (Round 104 PASS, audited `9a25311`, branch tip `3137bbe`); **cleanup-D51** merged `08ad95a` (Round 105 PASS, docs-only, benchmark-neutral; TD-055 done, TD-072..TD-075 candidates); **D52** (affordances + intent resolution) merged `735e0f0` (Round 106 PASS, audited `3b350e9`, branch tip `5891b80`); **cleanup-D52** is the active cleanup gate — **the autonomy roadmap is complete** (D44–D52 + D70, each with its cleanup); the **integration roadmap** (D53 → D60) is next. Roadmaps so far: D44 ✅, D45 ✅, D46 ✅, D47 ✅, D48 ✅, D49 ✅, D70 ✅, D50 ✅, D51 ✅, D52 ✅ (plus cleanups). **Owner direction 2026-12-21:** an **integration roadmap** (external engines, embedding vectors, dual-mode drivers) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Integration roadmap" — ordered gates D53 → D54 → D55 → D56 → D57 → D58 → D59 → D60, **executed after the autonomy roadmap**; nothing in it is authorized until the architect promotes each gate into this file. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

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

Gate: D52
Worktree: .worktrees/chore-d52
Branch: chore/d52
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d52 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
ImplementerWrite: —
Merge commit: 735e0f0
Closed: 2026-12-22 — D52 accepted and merged (Round 106 PASS); cleanup-D52 now open
Baseline: main `735e0f0` (D52 merged; cleanup-D51 `08ad95a` merged; autonomy roadmap complete after cleanup-D52; integration roadmap D53–D60 next; post-roadmap queue D61–D64/D68/D69/D67 recorded in `BACKLOG.md` — not authorized)

---

---

---

# D52 (active) — Affordances + intent resolution (autonomy roadmap #9)

**Owner direction (2026-12-20):** affordances + intent resolution — the last autonomy-roadmap gate;
builds on D48 effects, D49 exits, D51 conditions/improv. **Owner decision 2026-12-21 (degradation):**
affordances gate closure — offer `COMPLETE_TASK` only when its condition is satisfied. **Decisions
(architect):**

- **A1 — deterministic affordance rendering from world data (`DOSTĘPNE` block).**
  `context_builder` renders one new section from the same authorised snapshot (never the fixture
  list), deterministic order, one line per offerable slice, nothing when empty:
  - items: `PRZEDMIOT i:<key>|<name>|TAKE` only when the item is placed at the actor's location and
    unowned; `DROP`/`USE` when owned; `GIVE` when owned **and** a co-located agent exists — only
    verbs whose snapshot preconditions hold;
  - agents (co-located, excluding self): `AGENT a:<key>|<name>|SPEAK_TO,PAY_GOLD` (`PAY_GOLD` only
    when the actor's `gold` ≥ 1);
  - tasks assigned to the actor: `ZADANIE <key>|BEGIN_TASK` for open/startable tasks;
    **`COMPLETE_TASK` only when the task's condition is satisfied** on the snapshot (D51
    `evaluate_condition`; tasks without a condition are offered as today) — the enforcement stays
    D51's repairable precheck + commit-time backstop, the affordance just stops inviting a refusal;
  - exits stay in `MIEJSCE` (D49) — no duplicated `MOVE_TO` line; the legend says `MOVE_TO` uses
    the listed exits. `IMPROVISE` is not a per-slice affordance; the D51 hint stays its door.
- **A2 — `INTENT` action (structured, not free text).** New member of the S1 action union:
  `{"type": "INTENT", "intent": {"verb": <1..40 chars, non-blank>, "object": <optional ref>,
  "target": <optional ref>, "quantity": <optional int 1..1000>}, "rationale": <…>}`;
  `intent` model `extra="forbid"`; references must be keys visible in the actor's context (`i_*`,
  `a:*`, `l:*`, task keys) — unknown refs are never guessed.
- **A3 — deterministic per-world synonym table in the fixture.** `WorldFixture.intent_synonyms:
  list[IntentRule]` (`extra="forbid"`, validated at load: unique verb, known target action type,
  known parameter slots, no dangling refs); `world/demo_v1.json` gains a small table for the demo
  verbs (e.g. `zapłać`/`pay` → `PAY_GOLD` from `$target`/`$quantity`; `daj`/`give` →
  `INTERACT_WITH GIVE` from `$object`/`$target`; `weź`/`take`, `upuść`/`drop`, `użyj`/`use` →
  `INTERACT_WITH` with the matching verb; `idź`/`go` → `MOVE_TO`; `zakończ`/`complete` →
  `COMPLETE_TASK SUCCESS`; `zacznij`/`begin` → `BEGIN_TASK STARTED`). Matching is exact on the
  lowercased/trimmed `verb` (no stemming, no fuzzy match, no synonym search beyond the table);
  resolution picks the single matching rule deterministically.
- **A4 — resolution runs through the normal path.** A pure deterministic resolver in `domain/`
  maps `INTENT` onto the typed action; the resolved action then goes through the **existing**
  `SemanticValidator`/gatekeeper/writer path (so `E_NOT_CO_LOCATED`, `E_GOLD_INSUFFICIENT`,
  `E_TASK_REQUIREMENT_UNMET`, `E_LOCATION_UNREACHABLE`, `E_IN_TRANSIT` … apply unchanged and
  repairably). Unmapped verb, missing required slot, unknown reference, or a table action that
  cannot bind the provided fields → new repairable **`E_INTENT_UNSUPPORTED`** (pointer
  `/action/intent`, **no write**). One action per turn — the resolved action commits, no chaining.
- **A5 — replay records raw intent + resolved action, never re-infers.** The turn records the raw
  intent and the resolved action (type + rule id / bound params) as **digest-excluded** diagnostics
  (same class as `attempted_action_type`), and the committed write is the resolved typed action;
  replay of the tick commits the recorded decision without calling the resolver (unit-pinned by
  making the resolver raise on replay). No digest-contract change.
- **A6 — prompt/hint truthfulness.** The context legend and structured hint explain the
  `DOSTĘPNE` lines and `INTENT` (use `INTENT` when the table verb is natural; the typed actions
  stay primary; one action per turn). Prompt-affecting → the V1 manifest moves.
- **A7 — metrics.** `intent_commits`, `intent_unsupported` split repairable vs degraded,
  `intent_resolved_by_action` histogram, `intent_resolved_by_rule` histogram; D50 evaluation block
  and D51 improv/condition counters stay unchanged in meaning.
- **A8 — evidence (prompt-affecting + behaviour → pair mandatory).** V1 manifest pair, **V3 base
  pre-run** by the architect from `08ad95a` (seed 42, `--s2`), recorded pair base vs treatment
  (80 ticks, seed 42, `deepseek-flash`, `--s2 --capture-rejections`, `dirty=false`,
  `reset_verified=true`), mock re-stamp at the implementation commit, D50 evaluation + D51
  improv/condition + A7 intent metrics on the pair, single-seed caveat; mechanism proof is the
  deterministic unit/integration suite.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `08ad95a`)

- `orchestrator/context_builder.py`: `SECTION_ORDER = ("AGENT", "RELACJE", "PRAWDA",
  "PRZEKONANIA", "ZADANIA", "ZDARZENIA")` (`:27`), `_task_lines` (`:502-548`) already renders
  `warunek: <cond> — SPEŁNIONY/NIESPEŁNIONY` (D51), `_location_line`/`wyjscia` (D49),
  `_admission_map`/`_authorised` (visibility); `_assemble` order (`:276-299`).
- `domain/actions.py` (`AgentAction` union, D51 `Improvise`), `domain/conditions.py` (closed
  `TaskCondition`, `evaluate_condition`, `format_condition`), `domain/ontology.py`
  (`WorldFixture`, `TaskSeed`), `domain/enums.py` (`EventKind`), `domain/errors.py` (`ErrorCode`).
- `orchestrator/turn.py` (`SYSTEM_PROMPT`, `_structured_hint`, normalisation), `validators.py`
  (`KNOWN_ACTION_TYPES`, `_cypher_leak_pointer`, `_cypher_leak` scan, D51 precheck),
  `gatekeeper.py` (`_base_actions`/`to_validated_actions`), `tick_engine.py`, `executor.py`.
- `world/demo_v1.json`: agents `kael`/`barris`/`marta`; locations `karczma`/`rynek`; items
  `i_noz` (weapon, barris), `i_list` (tool, marta), `i_mieszec` (treasure, barris), `i_ziola`
  (food, marta); tasks `t_seed_debt`/`t_seed_herbs` (`deliver_item: i_ziola`)/`t_seed_roof`.

## D52-T1. Affordance rendering (A1)

`context_builder` `DOSTĘPNE` section from the authorised snapshot (items/agents/tasks slices, rules
above), deterministic ordering, `COMPLETE_TASK` offered only when the condition is satisfied;
unit tests for each slice (present/absent cases, unmet condition hides the affordance, occupied
and co-location cases) + context snapshot test.

## D52-T2. `INTENT` action + synonym table + resolver (A2–A4)

Action model + known type + hint/normalisation; `IntentRule`/`WorldFixture.intent_synonyms` +
fixture validation + `world/demo_v1.json` table; pure resolver (exact verb match, slot binding,
`E_INTENT_UNSUPPORTED` on unmapped/missing/unknown) → resolved typed action goes through the
existing validator/gatekeeper; `E_IN_TRANSIT` and leak scan cover the new fields; unit tests
(valid resolves per rule, unmapped → `E_INTENT_UNSUPPORTED` no write, unknown ref, missing slot,
resolved action still validated) + integration test (intent commits the typed effect, witness
Event, replay).

## D52-T3. Replay + digest + metrics (A5, A7)

Raw intent + resolved action recorded digest-excluded; replay never re-calls the resolver;
`intent_*` counters in `benchmarks/harness/metrics.py`; unit tests (resolver not called on replay,
digest neutrality, metric counting).

## D52-T4. Evidence and regression (A6, A8)

Manifest pair + eligibility; V3 base pre-run; recorded pair; D50/D51 metrics + intent metrics;
mock re-stamp at the implementation commit; lint/format/mypy; unit/contract/e2e;
integration/concurrency; `make audit` 0 fail.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** affordance block (slices, rules,
deterministic order, `COMPLETE_TASK` only when satisfied — unit + snapshot evidence); **A2**
`INTENT` schema + hint; **A3** fixture synonym table + validation + `world/demo_v1.json` delta;
**A4** resolver + `E_INTENT_UNSUPPORTED` + resolved action through the normal path (unit +
integration); **A5** replay records raw intent + resolved action, resolver not re-run, digest
neutral; **A6** prompt/hint truthfulness + manifest moved; **A7** `intent_*` metrics;
**A8** manifest pair + eligibility + V3 base pre-run + recorded pair with D50/D51/A7 numbers and
single-seed caveat; **A9** no regression (lint/format/mypy, unit/contract/e2e,
integration/concurrency, `make audit` 0 fail, mock re-stamp at the implementation commit);
**A10** scope boundary (only the `ImplementerWrite` areas + necessary companion edits disclosed;
no `TASKS.md`, `BACKLOG.md`, `README.md`, `docs/thesis/**`, DOCX edit; no digest-contract change;
no D53+ work; no new typed effect).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, trace
excerpt and commit; do not edit generated artefacts or weaken a check.

## Out of scope

New typed effects or changed D48/D49/D51 semantics; LLM-based natural-language parsing; fuzzy or
stemmed verb matching beyond the table; multi-step intents / action chaining; new `EventKind`s;
D53+ (integration roadmap); D62 conflict diagnostics; a general NLU.

## Definition of done

A1–A10 hold; the `DOSTĘPNE` affordance block renders from world data with `COMPLETE_TASK` gated by
the condition; `INTENT` resolves deterministically through the per-world table onto the existing
typed actions, unmapped/unavailable → `E_INTENT_UNSUPPORTED` with no write, replay records raw
intent + resolved action without re-inference; manifest pair + V3 base pre-run + recorded pair +
mock re-stamp committed; `make audit` 0 fail; the auditor's PASS is the only thing that closes D52
(and with it the autonomy roadmap).

---

## D52 acceptance and merge record (architect, Round 106)

**Auditor verdict.** `AUDIT_REPORT.md` Round 106 (`Gate: D52`), audited commit
`3b350e9b98de6f18922c4b6dc7de85947d7f0812`, branch tip
`5891b8048b0d34ccb1166e1bf6f73c3ae9c982b1` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`. First-pass
PASS.

**What shipped.** Affordances + intent resolution (autonomy roadmap #9 — last autonomy gate):
- **A1 `DOSTĘPNE` affordance block** (`context_builder.py:34-46,191-195,530-615`): built from the
  authorised snapshot, deterministic order — items (`TAKE` only unowned at actor location;
  `DROP,USE` and `GIVE` when owned, `GIVE` only with a co-located agent), agents (co-located,
  excluding self; `PAY_GOLD` only when `gold >= 1`), assigned tasks (`BEGIN_TASK` for open;
  **`COMPLETE_TASK` only when the condition evaluates true** or no condition — the owner's
  affordances-gate-closure rider; enforcement stays D51's precheck + backstop); empty block renders
  nothing; exits stay in `MIEJSCE`; legend names `MOVE_TO`, exits, `INTENT`.
- **A2/A3 `INTENT` + per-world table**: `Intent` frozen model `extra="forbid"` (`verb` 1..40
  non-blank, optional refs, `quantity` 1..1000 int); `IntentAction` in the union; fixture
  `intent_synonyms` (16 demo Polish/English verbs in `world/demo_v1.json:54-71`, validated at load:
  duplicate normalized verb, unknown target action, slot/bind checks); `IntentRule` rejects
  malformed rules (8 mutations).
- **A4 resolver + `E_INTENT_UNSUPPORTED`** (`domain/intent.py:184-257`): pure exact lower/trimmed
  verb match, no fuzzy/stemming, visible-key reference resolution; unmapped/missing/unknown/extra
  slot → repairable `E_INTENT_UNSUPPORTED` (pointer `/action/intent`, no write); the resolved typed
  action passes the **existing** validator/gatekeeper path; gatekeeper refuses any unresolved
  `IntentAction` as defence in depth.
- **A5 replay**: `raw_intent`/`resolved_action` diagnostics on the report, **digest-excluded**
  (`decision.py:143-146,383-384`); recorded-decision replay commits the resolved typed action
  without calling the resolver (unit-pinned with the resolver monkeypatched to raise); tick-engine
  `recorded_decisions` replay no inference/resolver.
- **A6/A7**: legend/prompt/hint updated (manifest moves: `pair_required: true`, reasons
  `manifest_hash_changed` + `measurement_gate` + `no_prior_activation`; committed `new.json` sha
  `4cac7b21…` replayed identical; base manifest = D51's recorded new manifest `2b9aa8aa…`);
  `intent_commits`, `intent_unsupported` split, `intent_resolved_by_action`/`_by_rule`
  histograms emitted.
- **A8 evidence**: **V3 base pre-run** `08ad95a` (architect, seed 42, `--s2`, `dirty=false`,
  `reset_verified=true`, 80/80): 113 turns, **30 degraded (0.2655)**, `conflict_retry` 1
  (reasons: schema 29, repeated dialogue 1); treatment `67175fa`: 105 turns, **32 degraded
  (0.3048)**, closures 1 both arms; mock re-stamp at `67175fa` (all 30 + 40 rows, degraded totals
  unchanged 0 / 10, only `commit`/`wall_s`/`context_tokens*` CSV columns moved). **Honest negative
  activation stated**: the treatment sample emitted **zero `INTENT`** (`intent_commits=0`,
  `intent_unsupported` all zeros) and D51 `improv=0`, `condition_refusal` zeros — mechanism proven
  by the deterministic suite, not by the single-seed pair.

**Checks (auditor round, clean tree).** `make audit` 0 fail / 1 documented DOCX-mtime WARN; ruff
check/format clean (230 files); `mypy --strict` clean (53 files); unit/contract/e2e **1157 passed**
(43 D52); real-Neo4j integration **164 passed**, concurrency **6 passed**; manifest + eligibility
replayed identical; `check-role-scope.sh implementer main` OK.

**Non-blocking notes (disclosed).** Demo `daj`/`give` rule resolves onto `INTERACT_WITH GIVE`, which
retains D23's deterministic recipient resolution (no action shape changed); `run_recorded` reports
leave the diagnostics empty while the original turn records them (replay still commits the recorded
typed decision without the resolver); zero `INTENT` activation in the single-seed sample (use the
new keys in a future measurement gate).

**Human approval.** `approvals.mjs merge-approve` record `M-mxydrvrt-b44b`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D52 Round 106 PASS.
`merge-gate.sh --require-human-approval feature/d52-affordances-intent` → `OK`.

**Merge record (no post-merge audit).** Merge commit `735e0f0764601445a0e61dbe4dc36441139b5066`
(`--no-ff` of `feature/d52-affordances-intent` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d52-affordances-intent^{tree}
6f4878a70dde171506087b95795418c2e83fade6  (merge tree == branch tree)
6f4878a70dde171506087b95795418c2e83fade6
$ git diff --name-only 3b350e9..735e0f0
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `1d01373..735e0f0`.

**Post-merge.** `.worktrees/d52-affordances-intent` removed; branch
`feature/d52-affordances-intent` deleted; `.worktrees/chore-d52` (branch `chore/d52`) created;
**cleanup-D52 opened** — the last cleanup of the autonomy roadmap.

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
| D52 affordances + intent resolution (autonomy roadmap #9 — last autonomy gate; owner degradation rider: affordances gate closure) | Round 106 | accepted; merged `735e0f0` — `DOSTĘPNE` affordance block (`TAKE`/`DROP`/`USE`/`GIVE`, `SPEAK_TO`/`PAY_GOLD`, `BEGIN_TASK`, `COMPLETE_TASK` only when the condition is satisfied), structured `INTENT` (verb/object/target/quantity) + fixture `intent_synonyms` table (16 demo verbs) + pure deterministic resolver → existing typed path, `E_INTENT_UNSUPPORTED` repairable no-write, replay records raw intent + resolved action without re-inference (digest-excluded), `intent_*` metrics; pair base 08ad95a → 67175fa: degraded 30/113 (0.2655) → 32/105 (0.3048); `intent_commits=0` (negative activation, stated) | this file |
| cleanup-D52 | — | active | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

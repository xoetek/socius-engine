# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 open.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** is the open cleanup gate; **owner hold: the roadmap pauses after cleanup-D46 — D47–D50 are not authorized until the owner's explicit pass**; the roadmap continues D47 → D48 → D49 → D50. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

**Owner standing delegation (2026-12-19):** the owner granted the architect standing permission to close the remaining slide-truth roadmap gates (D35 → D38 → D39 → D37, plus each gate's cleanup) autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option. **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL that needs a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded roadmap, a new owner decision not covered by the recorded recommended options, or a missing-evidence situation.

**Owner hold (2026-12-20):** after **D46 + cleanup-D46** the autonomy roadmap **pauses**. D47–D50 (and the planned D47 CI cost-hygiene rider: `workflow_dispatch`-only CI, `concurrency`, macOS/Windows legs on dispatch only, one architect-dispatched run per gate merge) are **not authorized** until the owner gives an explicit pass. The standing delegation below does not override this hold; no worktree, contract or push for D47+ happens before the pass.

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

Gate: D46
Worktree: .worktrees/chore-d46
Branch: chore/d46
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d46 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
Merge commit: f992262
Closed: 2026-12-20 — D46 accepted and merged (Round 89 PASS); cleanup-D46 now open
ImplementerWrite: —
Baseline: main `f992262` (D46 merged; cleanup-D45 `4c81fdf` merged; autonomy roadmap `8053018`)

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

# D46 (active) — Stimulus loop and ambient world (autonomy roadmap #3)

**Owner decision (2026-12-20):** autonomy roadmap #3, under the standing delegation; promotes **D36-a**
(committed `SPEAK_TO` stimulates the target and witnesses) and the deterministic half of **D14**
(ambient world beats). **Decisions (architect, recorded explicitly):**
- **S1 committed speech stimulates (D36-a).** When a `speak` turn commits at tick *N*, the engine
  enqueues **one stimulus** `ObservationEvent` for tick *N+1* with `actor_id = speaker`,
  `target_ids = (named listener(s), witnesses)` read from the committed Event's `PARTICIPATED_IN`
  edges (new static read `graph/cypher/read/event_participants.cypher`), `payload = {"summary":
  dialogue[:200]}`, and a deterministic `event_id` from `derive_seed(session_seed, tick,
  "stimulus:" + event_key)`. A failed participant read falls back to the named target and records the
  error — it never aborts the tick. No stimulus from non-`speak` actions; re-running the tick does not
  enqueue a duplicate.
- **S2 ambient beats (D14, deterministic half).** `WorldFixture` gains an optional `ambient_beats:
  list[AmbientBeat]` (text ≤ 120 chars + a `location` key present in the fixture; default `[]`);
  `world/demo_v1.json` gains 4–6 short non-agent Polish beats. `EventKind` gains `AMBIENT =
  "ambient"` (and the `EventSeed` literal). Cadence: one beat every `ticks_per_day // 4` = **5** ticks
  (`tick % 5 == 2`), chosen deterministically by `derive_seed(session_seed, tick, "ambient")`.
  Committed through the gatekeeper (`world`/`world-worker`) by a new static template
  `graph/cypher/write/T16_ambient_beat.cypher` (key `ambient:<tick>`, `kind='ambient'`,
  `visibility='PUBLIC'`, `summary`, `source='world'`, `OCCURRED_AT` → the beat's location, **no**
  `PARTICIPATED_IN`, **no** actor from the agent roster, **no** Event-queue stimulus, **no** wake).
  Replay-idempotent (key); an empty `ambient_beats` list emits nothing.
- **S3 ambient visibility and rendering.** The Event gate in `ego_vis_d{1,2,3}.cypher` admits a
  `kind='ambient'` Event reached via `OCCURRED_AT` from a location the agent is currently at (the
  participant/perceiver rule for dialogue Events is unchanged). `context_builder._event_lines` renders
  an ambient Event without an actor as `ZDARZ t=<tick> swiat: "<summary>"` (deterministic order
  unchanged). Ambient Events do not stimulate and do not change activation.
- **S4 tests and evidence.** S1: target + witnesses activated the next tick with an `"event"` reason,
  the summary reaches the target's prompt `ZDARZENIA`, a non-participant is not stimulated, replay
  enqueues once, non-`speak` actions enqueue nothing. S2: cadence, deterministic pick, location-scoped
  visibility, no wake, no `PARTICIPATED_IN`, replay no-op, empty list → nothing. Mock re-stamp and a
  fresh recorded provider pair (base = branch base commit, treatment = implementation commit) —
  prompt-affecting — with the single-seed caveat.
- **S5 not taken:** narrator-authored ambient beats (sampled; D47/D12 territory), the optional D18
  option 2 social pull (needs already cover social drive), `D35-a`.

## Where this gate starts (read from the tree 2026-12-20, `main` @ `4c81fdf`)

- Committed speech today writes `T2_speak.cypher` (Event + `PARTICIPATED_IN` `actor`/`listener`/
  `witness` from D35-T2, `OCCURRED_AT` → location) and the dispatch `SPEAK` command, but nothing
  re-enters the event queue: `tick_engine.py` ingests only adapter rows (`drain_external_events`);
  `_signals` event_agents comes from frozen queue events only (`activation.py` `event_agents`).
- D36-T6 plumbing: `tick_engine` builds `ObservationEvent(kind="SYSTEM", source="adapter", …)` rows
  (summary → `payload`, `target_ids`, `location_id`) and `TurnRunner.prepare` merges this tick's
  observations for `actor or target` into the prompt `ZDARZENIA`; `context_builder._event_lines`
  renders `ZDARZ t=… actor->target: "summary"`.
- D35-T2 witness edges: `T2_speak.cypher:24-37` records co-located `witness` `PARTICIPATED_IN` edges;
  no reader returns an Event's participants today.
- Event vocabulary is closed: `domain/enums.py:105-112` `EventKind` (7 values), `EventSeed.kind`
  literal in `domain/ontology.py:191-193`; `WorldFixture` is `extra="forbid"` (`ontology.py`), so the
  fixture field must be declared in the schema.
- Event gate in `ego_vis_d{1,2,3}.cypher` is participants/perceivers only (D35-T2 tightening);
  `Location` hop-2 list includes `OCCURRED_AT` (`domain/predicates.py:58`).
- `context_builder._event_lines` expects `actor_key`/`target_key`; an ambient Event has neither.
- Existing tests to respect: `tests/unit/test_queries.py` (registry: 14 checks, `T13`/`T14`/`T15`
  present), `tests/unit/test_context_builder.py`, `tests/unit/test_event_queue.py`,
  `tests/unit/test_d36_tick.py`, `tests/integration/test_d35_witness.py`, `tests/e2e/test_determinism.py`.

## D46-T1. Committed `SPEAK_TO` re-enters the queue (S1)

- After the turn loop (before `writer.seal_tick`), for each committed `speak` command of the tick,
  read the Event's participants (new `read/event_participants.cypher`: listener(s) + witnesses,
  excluding the speaker) and ingest one stimulus row for the **next** tick with the deterministic
  `event_id`, `actor_id = speaker`, `target_ids`, `payload={"summary": dialogue[:200]}`; fall back to
  the named target on read failure and record `signal_errors`-style diagnostics (never abort).
- Tests: unit (stimulus built with the right targets/id/summary; non-speak → none; read failure →
  named-target fallback + recorded error; replay of the same tick → one stimulus) and integration
  (real Neo4j: witness edges are read, the target wakes next tick with reason `"event"`, prompt shows
  the summary, an unrelated agent is not stimulated).

## D46-T2. Ambient beats: fixture, event kind, template, cadence (S2)

- `domain/ontology.py` `AmbientBeat` + `WorldFixture.ambient_beats` (default `[]`) + `EventSeed` literal;
  `domain/enums.py` `EventKind.AMBIENT`; `world/demo_v1.json` 4–6 beats (text + existing location).
- `graph/cypher/write/T16_ambient_beat.cypher` + `TEMPLATE_BY_KIND["ambient_beat"]` + `_params`
  validation (typed `TurnRejected`; key `ambient:<tick>`, no `PARTICIPATED_IN`, no actor);
  `WriteActionKind` literal; engine commit on `tick % 5 == 2` through the gatekeeper
  (`world`/`world-worker`), deterministic pick by `derive_seed`, replay-idempotent.
- Tests: cadence ticks only; deterministic pick; empty list → nothing; replay writes no duplicate;
  no wake (activation plan unchanged); integration: Event stored with `kind='ambient'`, `OCCURRED_AT`
  at the beat's location, zero `PARTICIPATED_IN`.

## D46-T3. Ambient visibility and rendering (S3)

- `ego_vis_d{1,2,3}.cypher` Event gate admits `kind='ambient'` reached via `OCCURRED_AT` from the
  agent's current location; dialogue Events keep the participants/perceivers rule.
- `_event_lines` renders ambient Events as `ZDARZ t=<tick> swiat: "<summary>"`; ordering deterministic.
- Tests: an agent at the beat's location sees it in its prompt (`ZDARZ … swiat:`), an agent elsewhere
  does not; ambient never appears as `PRAWDA`/`PRZEKONANIA`/`KRAW`; determinism/byte-identical render.

## D46-T4. Regression, re-stamp and recorded provider pair (S4)

- ruff/format/`mypy --strict` clean; unit/contract/e2e green (`876 passed` before this gate);
  integration/concurrency green against real Neo4j 5.26 (127+); `make audit` 0 fail; mock summaries
  re-stamped (`dirty=False`, diff shown).
- **Recorded provider pair**: `ab-armB-d46-base` (branch base `4c81fdf`) and `ab-armB-d46`
  (implementation commit), 80 ticks, seed 42, `deepseek-flash`, `--capture-rejections`, both
  `dirty=false`; report turns / degraded / multi-attempt / `SPEAK_TO` / replies within 1–2 ticks /
  ambient events per run, with the single-seed caveat.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A9**: **A1** T1 stimulus construction (participants
read, deterministic id, summary, non-speak none, replay once, fallback on read error); **A2** T1
integration (target/witness woken next tick with `"event"`, prompt summary, non-participant
unaffected); **A3** T2 ambient fixture/enum/template/cadence (typed validation, no `PARTICIPATED_IN`,
no actor, replay-idempotent, empty list); **A4** T3 visibility (same-location sees, elsewhere does
not) and rendering `ZDARZ … swiat:`; **A5** S5 boundaries (no narrator-authored beats, no social pull,
`D35-a` untouched, activation weights unchanged); **A6** provider pair numbers + caveat; **A7** no
regression (lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit`); **A8** scope
boundary (only `domain/{enums,ontology,writes,errors?}.py`, `orchestrator/{context_builder,tick_engine,
activation?}.py`, `graph/{writer,queries,repository?}.py`, `graph/cypher/read/{event_participants,
ego_vis_d1,ego_vis_d2,ego_vis_d3}.cypher`, `graph/cypher/write/T16_ambient_beat.cypher`,
`world/demo_v1.json` (beats only), `tests/**`, `benchmarks/results` re-stamp,
`benchmarks/results/external/ab-armB-d46*/summary.json`, `docs/engineering/AUDIT_ANSWERS.md`; no
`automation/**`, `benchmarks/harness/**`, `TASKS.md`, `BACKLOG.md`, `README.md` edit); **A9**
determinism (`tests/e2e/test_determinism.py` + repo-backed determinism incl. stimulus ids and ambient
picks).

## Out of scope

- **D47** narrator-authored plans, **D48** typed effects, **D49** movement realism, **D50**
  evaluation/dialogue quality; **D35-a**; narrator-authored ambient beats (S2/D14's sampled half);
  D18 option 2 social pull; activation-weight or threshold changes; `gold`; task/plan content from
  D44; needs from D45.

## Definition of done

A1–A9 hold; a committed `SPEAK_TO` wakes its target and witnesses on the next tick and their prompt
carries the summary; ambient beats are deterministic, fixture-driven, location-visible, never wake
anyone and never puppet an agent; replay is idempotent; the recorded provider pair and mock re-stamp
show the effect; `make audit` 0 fail; the auditor's PASS is the only thing that closes D46.

---

## D46 acceptance and merge record (architect, Round 89)

**Auditor verdict.** `AUDIT_REPORT.md` Round 89 (`Gate: D46`), audited commit
`d1476a472a1da682600f0c5f2daaeeef19a17203`, branch tip `c3b4969bca695da25d5657b96678bbd5921c9d82`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on `81fa473`; clean; `contains main=yes`.
The only WARN is the documented fresh-worktree DOCX mtime artefact.

**What shipped.** Stimulus loop and ambient world (autonomy roadmap #3; decisions S1–S5; promotes
D36-a and the deterministic half of D14):
- **T1 committed `SPEAK_TO` stimulates (S1)** — `orchestrator/tick_engine.py:462-514`
  `_ingest_speech_stimuli` runs after the turn loop and before `seal_tick` (`:329`); only `SpeakTo`
  actions enqueue; the participants (`listener` + `witness` edges) are read via the new static
  `graph/cypher/read/event_participants.cypher`; one deterministic next-tick `ObservationEvent`
  (content-derived id, `payload={"summary": dialogue[:200]}`), fallback to the named target on read
  failure; replay enqueues once. Real-Neo4j tests `tests/integration/test_d46_stimulus.py:196,237`
  verify the next-tick stimulus, targets `("barris","marta")` from listener+witness edges, the
  `"event"` activation reason, the summary in the target's `ZDARZENIA`, and a non-participant
  unaffected.
- **T2 ambient beats (S2)** — `domain/enums.py:107` `EventKind.AMBIENT`; `domain/ontology.py:189-217`
  `AmbientBeat` (1–120 chars, key validation) + `EventSeed` `"ambient"`; `world/demo_v1.json` beats;
  new `graph/cypher/write/T16_ambient_beat.cypher` + `TEMPLATE_BY_KIND` + typed `_params`; engine
  commit on `tick % 5 == 2` through the gatekeeper (`world`/`world-worker`), deterministic pick by
  `derive_seed`, key `ambient:<tick>`, no `PARTICIPATED_IN`, no agent actor, no wake, replay-idempotent.
- **T3 visibility + world voice (S3)** — `ego_vis_d{1,2,3}.cypher` keep the dialogue
  participant/perceiver gate and admit `kind='ambient'` via `OCCURRED_AT` from the agent's current
  location; `context_builder._event_lines` renders ambient as `ZDARZ t=<tick> swiat: "<summary>"`.
- **T4 evidence (S4)** — mock summaries re-stamped at `2bd1684` (`dirty=false`) and a fresh recorded
  provider pair: base `ab-armB-d46-base` (`4c81fdf`) vs treatment `ab-armB-d46` (`2bd1684`), both
  `dirty=false`, 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`:

| | turns | degraded | multi-attempt | `SPEAK_TO` | `BEGIN_TASK` | `COMPLETE_TASK` | `WAIT` |
|---|---|---|---|---|---|---|---|
| base | 33 | 5 | 11 | 13 | 6 | 2 | 9 |
| **D46** | **60** | **4** | 36 | **22** | 9 | 3 | 23 |

  The stimulus loop nearly doubles turns (33→60) and `SPEAK_TO` (13→22) — speech now wakes its
  audience. The multi-attempt jump (11→36) is more attempts chasing the `dialogue`/schema class;
  degraded stayed flat (5→4). Single seed, single provider — no distribution claim.
- **S5 boundaries** — no narrator-authored beats, no social pull, `D35-a` untouched, `activation.py`
  unchanged.

Source files: `domain/{__init__,enums,ontology,writes}.py`, `graph/cypher/read/{ego_vis_d1,ego_vis_d2,
ego_vis_d3,event_participants}.cypher`, `graph/cypher/write/T16_ambient_beat.cypher`,
`graph/{repository,writer}.py`, `orchestrator/{context_builder,tick_engine}.py`, `world/demo_v1.json`
(beats only). Tests: `tests/unit/test_d46_{stimulus,tick,ambient}.py`,
`tests/integration/test_d46_{stimulus,ambient,visibility}.py`, plus `test_turn_pipeline.py` and
`test_queries.py` updates. Gate numbers: unit/contract/e2e green, integration/concurrency
**`134 passed`** on real Neo4j 5.26, ruff/format/`mypy --strict` clean, `make audit` `0 fail`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxvyjkxb-3636` (`--gate D46`), approved by
**human** under the **standing owner delegation of 2026-12-20 (autonomy roadmap)**, bound to
`feature/d46-stimulus-loop@c3b4969bca695da25d5657b96678bbd5921c9d82`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `f992262c4d308f86589f74220444e64ce38a3634`
(`--no-ff` of `feature/d46-stimulus-loop` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d46-stimulus-loop^{tree}
8f7f140726f3974bf6d4188fcff611e035077dfd  (merge tree == branch tree)
8f7f140726f3974bf6d4188fcff611e035077dfd
$ git diff --name-only d1476a4 c3b4969
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `81fa473..f992262`. **Post-merge CI: BLOCKED on GitHub
Actions billing** (owner action needed; local clean-clone re-run of every CI job is green; the CI
on-demand/cheap rider is planned for D47).

**Post-merge.** `.worktrees/d46-stimulus-loop` removed; branch `feature/d46-stimulus-loop` merged and
deleted; `.worktrees/chore-d46` (branch `chore/d46`) created; **cleanup-D46 opened**. **Owner hold
(2026-12-20):** after cleanup-D46 the autonomy roadmap **pauses** — D47–D50 (and the D47 CI rider) are
**not authorized** until the owner gives an explicit pass.

---

## Gate history index

Full text (D45/cleanup-D45, D44/cleanup-D44, D43/cleanup-D43, D37/cleanup-D37, D39/cleanup-D39, D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D46 stimulus loop + ambient world (autonomy roadmap #3, promotes D36-a/D14) | Round 89 | accepted; merged `f992262` — committed `SPEAK_TO` stimulates target+witnesses next tick (`event_participants.cypher`), deterministic ambient beats (`EventKind.AMBIENT`, `T16_ambient_beat.cypher`, location-visible, no wake); provider pair turns 33→60, `SPEAK_TO` 13→22, degraded 5→4 | this file |
| cleanup-D46 | — | open (cleanup gate) | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

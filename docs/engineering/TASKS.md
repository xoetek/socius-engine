# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 merged; D47 active (owner pass 2026-12-20).** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** merged `d4838f3` (Round 90 PASS, docs-only, benchmark-neutral; TD-050/TD-051/TD-052 candidates); **D47** (narrator-authored plans + D11/D15 riders + CI cost-hygiene rider) merged `4b95ba7` (Round 91 PASS, audited `3e48d3d`, branch tip `3e48d3d`); **cleanup-D47** merged `b0fb8d5` (Round 93 PASS, docs-only, benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit, remediated by conductor sync + Round 93); **D48** (typed world effects — autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) merged `b61f5b0` (Round 94 PASS, audited `142f332`, branch tip `e072d48`); **cleanup-D48** merged `5115742` (Round 95 PASS, docs-only, benchmark-neutral; TD-055..TD-057 candidates); **D49** (movement realism — autonomy roadmap #6, promotes D5) merged `93a2338` (Round 96 PASS, audited `b4af883`, branch tip `e24f5de`); **cleanup-D49** is the active cleanup gate; the autonomy roadmap continues D50 → D51 → D52. Autonomy roadmap so far: D44 ✅, D45 ✅, D46 ✅, D47 ✅, D48 ✅, D49 ✅ (plus cleanups). **Owner direction 2026-12-21:** an **integration roadmap** (external engines, embedding vectors, dual-mode drivers) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Integration roadmap" — ordered gates D53 → D54 → D55 → D56 → D57 → D58 → D59 → D60, **executed after the autonomy roadmap**; nothing in it is authorized until the architect promotes each gate into this file. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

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

Gate: D49
Worktree: .worktrees/chore-d49
Branch: chore/d49
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d49 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
ImplementerWrite: —
Merge commit: 93a2338
Closed: 2026-12-21 — D49 accepted and merged (Round 96 PASS); cleanup-D49 now open
Baseline: main `93a2338` (D49 merged; cleanup-D48 `5115742` merged; D70 provider-run efficiency queued next after cleanup-D49 per owner decision 2026-12-21; integration roadmap D53–D60, post-roadmap queue D61–D64/D68/D69/D67 and product-readiness riders recorded in `BACKLOG.md` — not authorized)

---

---

---

# D49 (active) — Movement realism (autonomy roadmap #6)

**Owner decision (2026-12-20):** autonomy roadmap #6, under the standing owner delegation; promotes
**D5** (adjacency, travel time, arrival tick; `MOVE_TO` takes ticks; co-location and activation
follow). **Decisions (architect):**

- **K1 — adjacency lives in the graph as `CONNECTS` edges.** New edge type `CONNECTS` between two
  `Location` nodes; `EdgeSeed` gains optional `travel_ticks: int | None`. Fixture-load validation (a
  `ValueError`, never a silent seed): a `CONNECTS` edge requires `travel_ticks` as an int in `1..10`
  (bool rejected), both endpoints must be existing location keys, self-loops are rejected; any
  non-`CONNECTS` edge carrying `travel_ticks` is rejected. `CONNECTS` is **symmetric** (one stored
  edge serves both directions). Seeded by `graph/seed.py` (single open edge, `since_tick` 0).
  Fixture (`world/demo_v1.json`): one edge `karczma ↔ rynek`, `travel_ticks: 2`. No other fixture
  change.
- **K2 — `MOVE_TO` becomes a journey.** A `MOVE_TO <dest>` at tick `T` is validated against the
  committed route graph: destination must be a known location (`E_REF_UNKNOWN_NODE`, existing) that
  is **reachable** from the actor's current location through `CONNECTS` edges (otherwise the existing
  typed code **`E_LOCATION_UNREACHABLE`**, now live); moving to one's current location is the new
  repairable **`E_ALREADY_THERE`**. Travel time = total `travel_ticks` along the deterministic
  **minimum-tick path** (Dijkstra over ticks; ties broken by the lexicographically smallest location-key
  sequence). The route is computed from the committed graph through a static read template
  (`graph/cypher/read/routes.cypher`), never from the fixture list. A route that changes between
  snapshot and commit surfaces as `E_STALE_SNAPSHOT` via the Agent version guard.
- **K3 — departure state.** On commit of a move at tick `T` (template `T18_move.cypher`, kind
  `move` — replaces `T1_move`): the actor's open `LOCATED_IN` edge is closed
  (`valid_to_tick = $tick`) and the agent carries the journey state as properties
  `moving_to = <dest>`, `moving_from = <origin>`, `arrival_tick = T + travel_ticks`,
  `travel_ticks = <n>`; one PUBLIC `movement` Event
  (`summary` names actor, origin and destination, `OCCURRED_AT` the origin, `key =
  e_<turn_id>:move`). Agent version guard unchanged. The movement Event records the path keys
  (`moving_path` on the Agent, deterministic) so the arrival event can name the route.
- **K4 — arrival is an engine step, not a model action.** At the start of every tick, **after the
  S2 barrier and before OBSERVE**, `TickEngine` runs a deterministic arrival pass: every agent with
  `arrival_tick == tick` gets a fresh `LOCATED_IN` edge to `moving_to` created and the journey
  properties cleared, through the gatekeeper with a dedicated lease owner/namespace
  (`move-worker` / `move:<agent>:<arrival_tick>`), via a new static template `T19_arrive.cypher`
  (Agent version guard, Event key `e_move:<agent>:<arrival_tick>:arrive`, `kind='movement'`,
  `OCCURRED_AT` the destination). The pass is idempotent on replay (an agent without
  `arrival_tick == tick` is a no-op) and never aborts the tick: a failed arrival is counted in the
  report (`arrival_errors`) and surfaced, not swallowed silently — the agent stays in transit for
  one more tick. Arrival happens before activation, so an arriving agent can act at its arrival
  tick.
- **K5 — in-transit state: no location, no turn.** An in-transit agent has **no open `LOCATED_IN`**
  and is therefore invisible to every location join by construction (context `ego_vis_d*`, witness
  scoping, event participants, co-location preconditions of `GIVE`/`TAKE`/`DROP`/`USE`/`PAY_GOLD`).
  Invariant **C05** is updated to: an alive agent has exactly one open `LOCATED_IN` **or** is in
  transit (`moving_to`, `arrival_tick` both set); a non-alive agent has none. The activation
  scheduler excludes in-transit agents (score 0, reason `transit`) and the anti-starvation floor
  never wakes a travelling agent. A model turn that somehow arises while in transit gets a
  repairable new typed **`E_IN_TRANSIT`** for `MOVE_TO` and any co-location-dependent action
  (`DROP`/`USE`/`GIVE`/`TAKE`/`PAY_GOLD`).
- **K6 — context renders the routes truthfully.** The `MIEJSCE` line in the rendered context lists
  the current location's exits with travel time (deterministic order, e.g.
  `wyjscia=karczma(2)` / `wyjscia=rynek(2)`), and the system prompt / contract hint explains that
  `MOVE_TO` takes ticks and cannot be cancelled mid-journey. Agents in transit get no turn, so no
  in-transit prompt shape is required; the existing `AGENT`/`MIEJSCE` lines for at-location agents
  are unchanged apart from the exit list.
- **K7 — no interruption, no encounters, no coexistence with `MOVE` dispatch.** A journey cannot be
  cancelled or redirected (`E_IN_TRANSIT`); in-transit agents never see or are seen by anything;
  the adapter dispatch `MOVE` command keeps its current shape (`WorldCommand` action type `MOVE`,
  target = destination, payload adds `travel_ticks` and `path`), fired at **departure** — the
  adapter is told the journey started, and the arrival event is emitted by the engine step (a
  second `MOVE` command is not dispatched). No new `EventKind`; `movement` covers departure and
  arrival.
- **K8 — evidence (prompt-affecting).** Mock summaries re-stamped at the implementation commit
  (`dirty=false`) and a fresh recorded provider pair — base = branch base commit `5115742`,
  treatment = the implementation commit, 80 ticks, seed 42, `deepseek-flash`, `--s2
  --capture-rejections`, `dirty=false`, `reset_verified=true`, resolved model id — reporting turns,
  degraded, attempts, **and the movement counts** (`MOVE_TO` committed vs refused by code,
  departures, arrivals within the horizon, agents still in transit at tick 80, `WAIT` count,
  `E_IN_TRANSIT`/`E_LOCATION_UNREACHABLE`/`E_ALREADY_THERE` counts), single-seed caveat stated. A
  2-tick route means fewer same-tick relocations; the deterministic integration tests are the
  mechanism evidence, the recorded numbers are observability.

## Where this gate starts (read from the tree 2026-12-21, `main` @ `5115742`)

- `MOVE_TO` is an instant relocation: gatekeeper maps `MoveTo → move{to_key}` (`gatekeeper.py:138-147`),
  `T1_move.cypher` closes the open `LOCATED_IN` and opens one to `$to_key` in the same tick with an
  Agent version CAS and a `movement` Event. No adjacency exists: `demo_v1.json` edges are only
  `LOCATED_IN`, `KNOWS`, `DEPENDS_ON`; `EdgeSeed` has no `travel_ticks` (`ontology.py:132-141`);
  `graph/seed.py` seeds only `LOCATED_IN`/`KNOWS`/`DEPENDS_ON`/`MA_DŁUG`/`OWNS`/`ASSIGNED_TO`.
- `E_LOCATION_UNREACHABLE` exists in `domain/errors.py` but is unused (no validator or template path
  reaches it).
- `C05_location_cardinality.cypher` requires exactly one open `LOCATED_IN` per alive agent — an
  in-transit agent with no location would violate it unless C05 is updated (K5).
- `ActionExecutor._map_action` maps `MoveTo → MOVE` with payload `{rationale}` (`executor.py:86-87`).
- The activation scheduler's `proximity` score reads co-location (`activation.py:245`); the
  anti-starvation ceiling (`max_silence_ticks = 10` + `crc32(agent) % 10`) wakes silent agents.
- `context_builder.py:445` renders `MIEJSCE l:<key>|<name>|<kind>|d=<depth>` — no exits, no travel
  time.
- `world/demo_v1.json` has two locations (`karczma`, `rynek`) and no route edge between them.

## D49-T1. Routes, validation and the journey action (K1, K2, K6)

`EdgeSeed.travel_ticks` + fixture-load validation + `CONNECTS` seeding; static read
`graph/cypher/read/routes.cypher` + deterministic path/Dijkstra helper (pure, unit-tested, ties by
lexicographic key sequence); `SemanticValidator` reachability (`E_LOCATION_UNREACHABLE`), same-place
refusal (`E_ALREADY_THERE`), in-transit refusal (`E_IN_TRANSIT`); gatekeeper maps `move` with
`to_key`, `travel_ticks`, `path`; context `MIEJSCE` exit list; prompt/hint truthfulness (no new
verbs; `MOVE_TO` takes ticks, cannot be cancelled).

## D49-T2. Departure, transit state, arrival step and C05 (K3, K4, K5)

`T18_move.cypher` (departure: close `LOCATED_IN`, set `moving_to`/`moving_from`/`arrival_tick`/
`travel_ticks`/`moving_path`, Agent CAS, movement Event at origin) replaces `T1_move`;
`T19_arrive.cypher` (arrival: open `LOCATED_IN`, clear journey props, Agent CAS, movement Event at
destination, key `e_move:<agent>:<arrival_tick>:arrive`); `TickEngine` arrival pass after the S2
barrier and before OBSERVE with `move-worker` lease/namespace, `arrival_errors` counter in
`TickReport` (digest-excluded like `system2_*`), never aborting the tick; C05 updated + C05 tests;
scheduler excludes in-transit agents (reason `transit`) and the anti-starvation floor does not wake
them; `E_IN_TRANSIT` for any turn that somehow occurs in transit.

## D49-T3. Fixture and wiring proof (K1, K7)

`world/demo_v1.json`: `CONNECTS karczma↔rynek travel_ticks: 2`; fixture-load validation tests
(dangling endpoint, self-loop, missing/out-of-range `travel_ticks`, non-`CONNECTS` with
`travel_ticks`); executor `MOVE` payload carries `travel_ticks` + `path` at departure only.

## D49-T4. Tests (K1–K7)

Unit: route/path helper (reachable, unreachable, tie-break, min-tick sum), fixture validation,
validator codes (`E_LOCATION_UNREACHABLE`, `E_ALREADY_THERE`, `E_IN_TRANSIT`), C05 text/behaviour
pin, scheduler transit exclusion. Integration (real Neo4j): departure closes `LOCATED_IN` and sets
journey props + Event; arrival at T+2 opens `LOCATED_IN` at destination and clears props; in-transit
agent absent from witness/event visibility and from `GIVE`/`TAKE`/`PAY_GOLD` co-location (refused);
arrival Event visible to co-located agents next tick; replay of departure and arrival ticks is a
no-op (keys/version); a stale Agent version on departure is `E_STALE_SNAPSHOT`; arrival step error
is counted, not fatal.

## D49-T5. Evidence and regression (K8)

Mock re-stamp at the implementation commit (`dirty=false`); fresh recorded provider pair with the K8
counts and single-seed caveat; unit/contract/e2e + integration/concurrency on real Neo4j green;
lint/format/`mypy --strict`; `make audit` 0 fail.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** K1 fixture/edge validation + seeding
(`CONNECTS`, `travel_ticks` 1..10, endpoints, no self-loop, symmetric); **A2** K2 route helper +
validator codes (`E_LOCATION_UNREACHABLE` live, `E_ALREADY_THERE`, `E_IN_TRANSIT`) with deterministic
tie-break; **A3** K3 departure template (close `LOCATED_IN`, journey props, Agent CAS, movement
Event, replay no-op); **A4** K4 arrival step (order after S2 barrier/before OBSERVE, `move-worker`
lease, idempotency key, `arrival_errors` counted not swallowed, arrives before activation); **A5**
K5 C05 update + transit exclusion from activation/anti-starvation/visibility/co-location
preconditions; **A6** K6 context `MIEJSCE` exits + prompt/hint truthfulness; **A7** K8 provider pair
+ re-stamp with movement counts and caveat; **A8** no regression (lint/format/mypy,
unit/contract/e2e, integration/concurrency, `make audit`); **A9** scope boundary (only
`src/socius_engine/{domain/{ontology,errors,models?}.py, orchestrator/{gatekeeper,validators,executor,tick_engine,activation,context_builder,turn}.py, graph/{seed,writer,repository?}.py, graph/cypher/{read,write,checks}/*.cypher}`,
`world/demo_v1.json`, `benchmarks/results` re-stamp,
`benchmarks/results/external/ab-armB-d49*/summary.json`, `tests/**`,
`docs/engineering/AUDIT_ANSWERS.md`; no `automation/**`, `TASKS.md`, `BACKLOG.md`, `README.md`,
`docs/thesis/**`, DOCX edit); **A10** determinism (journey keys/ids content-derived, arrival pass
idempotent, no wall clock in replay state, digest behaviour of `arrival_errors` pinned,
`TickReport.deterministic_digest()` unchanged for a no-move tick).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, trace
excerpt and commit; do not edit generated artefacts or weaken a check.

## Out of scope

**D6** coordinates / 3D transforms / `target_position`; **D52** affordances + intent resolution
(exits are rendered as a plain line, not a general affordance system); multi-hop mechanics beyond
the deterministic min-tick path (no terrain, weights, capacities, tolls, random encounters);
journey cancellation/redirection; agents travelling together or meeting in transit; a travel
`Event` per intermediate hop (one departure + one arrival event, path recorded); economy/tolls;
`CONNECTS` mutation at runtime (routes are fixture data, no write template to edit edges); D50
metrics or recalibration; the integration roadmap (D53–D60) and the post-roadmap queue.

## Definition of done

A1–A10 hold; `CONNECTS` routes are validated fixture data; `MOVE_TO` is a journey with a departure
state, an engine-driven arrival at `T + travel_ticks`, and a deterministic min-tick path; in-transit
agents have no location, no turn and no visibility; C05 and activation follow; the rendered context
tells the truth about exits and travel time; `make audit` 0 fail; the recorded pair and re-stamped
mock summaries are committed; the auditor's PASS is the only thing that closes D49.

---

## D49 acceptance and merge record (architect, Round 96)

**Auditor verdict.** `AUDIT_REPORT.md` Round 96 (`Gate: D49`), audited commit
`b4af883a8b20b08c9bd41e5c03a1751de02a3999`, branch tip
`e24f5debce87ed4a244d48fc7ed8dd6cb208f84d` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.

**What shipped.** Movement realism (autonomy roadmap #6; promotes D5; decisions K1–K8):
- **K1 routes as data** — `CONNECTS` edge with validated `travel_ticks` 1..10 (symmetric, one stored
  edge; fixture `world/demo_v1.json`: `karczma ↔ rynek`, `travel_ticks: 2`).
- **K2 `MOVE_TO` journey** — deterministic min-tick path (Dijkstra by tick sum, lexicographic
  tie-break) read from the committed graph (`routes.cypher`); `E_LOCATION_UNREACHABLE` live,
  `E_ALREADY_THERE`, `E_IN_TRANSIT` added (`domain/errors.py:64-67`).
- **K3 departure** — `T18_move.cypher` replaces `T1_move.cypher`: closes `LOCATED_IN`, sets
  `moving_to`/`moving_from`/`arrival_tick`/`travel_ticks`/`moving_path`, movement Event at origin.
- **K4 arrival step** — `T19_arrive.cypher` + `arrivals.cypher`; engine pass after the S2 barrier and
  before OBSERVE (`tick_engine.py:241-244`), `move-worker` lease/namespace, idempotent key,
  `arrival_errors` counted/surfaced and digest-excluded (`domain/decision.py:303,382-388`).
- **K5 transit state** — C05 accepts "exactly one open `LOCATED_IN` or in transit"
  (`C05_location_cardinality.cypher`); activation score 0 reason `transit` and anti-starvation
  excluded; in-transit agents invisible to location joins/co-location by construction.
- **K6 context** — `MIEJSCE` exit list with travel ticks; prompt/hint states `MOVE_TO` takes ticks
  and cannot be cancelled.
- **K8 evidence** — mock re-stamp at `adb4834` (`dirty=false`, 30/30 `consistency_ok`,
  `degraded=0`; ablations keep the pre-existing 30/10 split); recorded `--s2` pair base `5115742`
  vs treatment `adb4834`, both 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`, `dirty=false`,
  `reset_verified=true`:
  - base: 129 turns, 49 degraded, 52 repairs, 0 `MOVE_TO`; treatment: 73 turns, 30 degraded,
    13 repairs, **8 `MOVE_TO`** (ticks 14, 21, 27×2, 48, 50, 69, 71), 0 `E_IN_TRANSIT` /
    0 `E_LOCATION_UNREACHABLE` / 0 `E_ALREADY_THERE`, `arrival_errors=0` on all 80 ticks,
    8 arrivals at ticks 16, 23, 29×2, 50, 52, 71, 73, 0 agents in transit at tick 80.
  - treatment degraded composition: `E_STALE_SNAPSHOT` 17 (base 41) + `E_TASK_REQUIREMENT_UNMET`
    13 (base 3 — the D48 delivery guard, now reachable because `COMPLETE_TASK` rose 6→20);
    `COMPLETE_TASK` 6→20, `INTERACT_WITH` 54→24, `WAIT` 13→2. Single seed, single provider —
    observability, stated as a caveat. Architect note: the degradation-rate target + per-reason
    breakdown belongs to D50/D70, not a D49 amendment.

**Checks (auditor round).** `make audit` 0 fail / 1 documented DOCX-mtime WARN / 8 info; ruff/format
clean; `mypy --strict` clean (50 files); unit/contract/e2e **1014 passed**; unit coverage **81.25 %**
(floor 60); integration/concurrency **155 passed** on real Neo4j 5.26; prompt consistency PASS.

**Auditor's non-blocking notes.** A9 file allowlist was under-inclusive (eight companion edits
disclosed and minimal — the architect widens future allowlists); arriving agents keep the departure
cooldown unless a signal wakes them; arrival Event `source` defaults to `"llm"` (cosmetic);
`ActionExecutor._move_routes` never cleared (cleanup-D49 candidate); one WAIT-row formatting
ambiguity in `AUDIT_ANSWERS.md`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxxv1mov-8ffb`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D49 Round 96 PASS.
`merge-gate.sh --require-human-approval feature/d49-movement-realism` → `OK`.

**Merge record (no post-merge audit).** Merge commit
`93a2338d4c07e040fb1041efc5fe5ea915d4fada` (`--no-ff` of `feature/d49-movement-realism` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d49-movement-realism^{tree}
97023deeacbb25797dd650591b86eb046d4b22f8  (merge tree == branch tree)
97023deeacbb25797dd650591b86eb046d4b22f8
$ git diff --name-only b4af883..93a2338
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
33
$ git ls-files benchmarks/results/external | grep d49
benchmarks/results/external/ab-armB-d49-base/summary.json
benchmarks/results/external/ab-armB-d49/summary.json
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `5a4eb85..93a2338`.

**Post-merge.** `.worktrees/d49-movement-realism` removed; branch
`feature/d49-movement-realism` deleted; the treatment trace preserved host-locally at
`/private/tmp/d49-armB-d49-trace.jsonl` before removal (not tracked); `.worktrees/chore-d49`
(branch `chore/d49`) created; **cleanup-D49 opened**.

---

## Gate history index

Full text (D48/cleanup-D48, D47/cleanup-D47, D46/cleanup-D46, D45/cleanup-D45, D44/cleanup-D44, D43/cleanup-D43, D37/cleanup-D37, D39/cleanup-D39, D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D49 movement realism (autonomy roadmap #6, promotes D5) | — | active | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

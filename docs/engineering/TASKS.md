# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 merged; D47 active (owner pass 2026-12-20).** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** merged `d4838f3` (Round 90 PASS, docs-only, benchmark-neutral; TD-050/TD-051/TD-052 candidates); **D47** (narrator-authored plans + D11/D15 riders + CI cost-hygiene rider) merged `4b95ba7` (Round 91 PASS, audited `3e48d3d`, branch tip `3e48d3d`); **cleanup-D47** merged `b0fb8d5` (Round 93 PASS, docs-only, benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit, remediated by conductor sync + Round 93); **D48** (typed world effects — autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) merged `b61f5b0` (Round 94 PASS, audited `142f332`, branch tip `e072d48`); **cleanup-D48** is the active cleanup gate; the autonomy roadmap continues D48 → D49 → D50 → D51 → D52. Autonomy roadmap so far: D44 ✅, D45 ✅, D46 ✅, D47 ✅, D48 ✅ (plus cleanups). **Owner direction 2026-12-21:** an **integration roadmap** (external engines, embedding vectors, dual-mode drivers) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Integration roadmap" — ordered gates D53 → D54 → D55 → D56 → D57 → D58 → D59 → D60, **executed after the autonomy roadmap**; nothing in it is authorized until the architect promotes each gate into this file. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

**Owner standing delegation (2026-12-19):** the owner granted the architect standing permission to close the remaining slide-truth roadmap gates (D35 → D38 → D39 → D37, plus each gate's cleanup) autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option. **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL that needs a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded roadmap, a new owner decision not covered by the recorded recommended options, or a missing-evidence situation.

**Owner direction (2026-12-20, recorded — not started):** the **action-channel split** (world-state typed effects vs shared-observation improv events vs private beliefs vs engine-internal state) and two new roadmap gates — **D51** (improvised acts + declarative task conditions) and **D52** (affordances + intent resolution) — are recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" (with the routing rule and open questions). Nothing is authorized or started.

**Owner hold (2026-12-20): LIFTED 2026-12-20** — the owner gave the pass ("Ok, you may now continue") and the delegation below resumes for D47–D52.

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

Gate: D48
Worktree: .worktrees/chore-d48
Branch: chore/d48
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d48 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
ImplementerWrite: —
Merge commit: b61f5b0
Closed: 2026-12-21 — D48 accepted and merged (Round 94 PASS); cleanup-D48 now open
Baseline: main `b61f5b0` (D48 merged; cleanup-D47 `b0fb8d5` merged; integration roadmap + post-roadmap/maintainability queues recorded, not authorized)

---

---

# D48 (active) — Typed world effects (autonomy roadmap #5)

**Owner decision (2026-12-20):** autonomy roadmap #5, under the standing owner delegation; promotes
**D3** (a bounded set of typed world effects), **D18 option 3** (the scenario contract: an actionable
task) and the **D4 slice** (`gold` mutable through a validated transfer; the full ledger stays
parked). **Decisions (architect):**

- **E1 — closed effect set: exactly three new effects.** `INTERACT_WITH` gains the verbs `USE` and
  `DROP` (`SUPPORTED_INTERACT_VERBS = {"TAKE", "GIVE", "USE", "DROP"}`); the S1 action union gains
  **`PAY_GOLD`**. `OPEN`, `READ` and `DESTROY` remain `E_VERB_UNSUPPORTED` (repairable semantic
  rejection, as today). No `CLOSE`, no resource production, no containers, no quantity/durability.
- **E2 — item placement is a `LOCATED_IN` edge.** An `Item` sits either **carried** (active `OWNS`
  edge from an agent, no active `LOCATED_IN`) or **placed** (no active `OWNS`, exactly one active
  `LOCATED_IN` edge to a `Location`). `DROP <item>` (`T18_drop_item.cypher`, kind `drop_item`)
  requires the actor to own the item (active `OWNS`) and requires the actor to be co-located with
  the item (an owned item is carried, so this is the actor's own location); it closes the `OWNS` edge
  (`valid_to_tick = $tick`), clears the item's owner, closes any previous item `LOCATED_IN` and
  creates `(item)-[:LOCATED_IN {since_tick: $tick}]->(actor's location)`, version-guarded on the
  Item. A missing `OWNS` edge is the new typed refusal `E_ITEM_NOT_OWNED` (gatekeeper-level, from
  the snapshot; `E_NOT_CO_LOCATED` is the new co-location refusal code).
- **E3 — `TAKE` learns co-location.** `item_claim` (`T7_item_claim.cypher`) keeps its
  first-valid-claim CAS on the open `OWNS` edge, but an item with an active `LOCATED_IN` can only be
  taken by an actor at that location (checked in the committed graph, not the snapshot); a mismatch
  is `E_NOT_CO_LOCATED`. Unplaced items keep today's behaviour exactly.
- **E4 — `USE <item>` is an observable, bounded effect.** `T19_use_item.cypher` (kind `use_item`):
  precondition — the actor is co-located with the item (placed at the actor's location, or owned and
  carried by the actor; otherwise `E_NOT_CO_LOCATED`); effect — sets `i.last_used_tick = $tick` and
  `i.last_used_by = $actor_key` under the optimistic Item version, and writes one `:Event`
  (`kind='observation'`, plain-text summary naming the actor and the item). It changes nothing else
  (no value, no owner, no location, no fact, no task).
- **E5 — delivery task requirement: one fixed predicate, not the D51 DSL.** `TaskSeed` and the
  `Task` node gain optional `deliver_item: str | None`; the existing `TaskSeed.location` is the
  delivery target. Fixture validation at load (a `ValueError`, never a silent seed): `deliver_item`
  must reference an existing item key, `location` an existing location key, and a task carrying
  `deliver_item` must carry `location`. `COMPLETE_TASK` with `SUCCESS` on a task carrying
  `deliver_item` is guarded by a new read-only `T21_delivery_guard.cypher` — the item must have an
  active `LOCATED_IN` to the task's `location` — and the writer refuses the closure with the new
  typed code **`E_TASK_REQUIREMENT_UNMET`** (same guard/path pattern as `T12_task_settled_guard`,
  including the stale-version precedence rule: an empty guard result with a stale task version is
  still `E_STALE_SNAPSHOT`). No condition language: the general declarative condition DSL stays
  D51's.
- **E6 — `PAY_GOLD` (D4 slice).** New S1 action: `{"type": "PAY_GOLD", "target_agent_id":
  <a:…>, "amount": <int 1..1000>, "rationale": <…>}` (int, non-bool). Semantic preconditions read
  from the snapshot: target ≠ actor (`E_SELF_TARGET`), target is a known agent
  (`E_REF_UNKNOWN_AGENT`), target is co-located with the actor (`E_NOT_CO_LOCATED`), actor's `gold`
  ≥ amount (`E_GOLD_INSUFFICIENT`, new code) — all repairable semantic rejections. `T20_transfer_gold.cypher`
  (kind `transfer_gold`) re-checks co-location and `from.gold >= $amount` in the committed graph,
  debits the payer and credits the recipient with version guards on both agents, and writes one
  `:Event` (`kind='trade'`, actor and recipient `PARTICIPATED_IN`, `OCCURRED_AT` the actor's
  location). **It never touches debt facts or `MA_DŁUG`** — `T11_settle_debt` stays the only
  settlement path.
- **E7 — no new `EventKind`, no new stimulus.** `DROP` and `PAY_GOLD` emit `kind='trade'`; `USE`
  emits `kind='observation'`. Every new Event is `PUBLIC` with the actor `PARTICIPATED_IN` and
  `OCCURRED_AT` the actor's location, so co-located witnesses see it next tick through the existing
  `ego_vis_d*` gates. The D46 stimulus loop stays `SPEAK_TO`-only — the new effects wake nobody.
- **E8 — scenario fix (D18 option 3).** `world/demo_v1.json`: add one item `i_ziola` (name `zioła`,
  kind `food` — the existing `ItemKind`, portable true, value 3, owner `marta`); `t_seed_herbs`
  gains `"location": "rynek"` and `"deliver_item": "i_ziola"`; add a `KNOWS` edge `marta → kael`
  (`trust: 0.2`, `affinity: 0.3`, `since_tick: 0`). No other fixture change.
- **E9 — templates and wiring.** `T17` stays reserved for the parked D51 sketch
  (`T17_improv_event.cypher`). D48 adds static templates `T18_drop_item`, `T19_use_item`,
  `T20_transfer_gold` (`graph/cypher/write`) and `T21_delivery_guard` (`graph/cypher/read`), wires
  `TEMPLATE_BY_KIND`, `_GUARD_BY_KIND` and the writer `_params` per kind, and keeps inline Cypher at
  zero (no new migration unless a constraint/index is proven necessary — then a new `V009` is in
  scope).
- **E11 — the `INTERACT_WITH` verb default is removed (amendment 2026-12-21).** The envelope
  normaliser currently coerces a missing/empty `verb` to `"USE"`
  (`orchestrator/turn.py:673-677`). That default was harmless only while `USE` was rejected as
  `E_VERB_UNSUPPORTED`; once E1 makes `USE` a supported effect it would silently perform an effect
  the model never chose. D48 therefore replaces the coercion: a missing/empty `verb` is a repairable
  **`E_SCHEMA_MISSING_FIELD`** rejection (the normaliser never invents a verb), pinned by a test that
  fails if the `"USE"` default returns. The contract hint may advertise only `TAKE|GIVE|USE|DROP`.
- **E10 — evidence.** The gate is prompt-affecting (new action, two verbs, fixture): re-stamp the
  mock summaries at the implementation commit (`dirty=false`) and record a fresh provider pair —
  base = branch base commit `b0fb8d5`, treatment = the implementation commit, 80 ticks, seed 42,
  `deepseek-flash`, `--s2 --capture-rejections`, `dirty=false`, `reset_verified=true`, resolved
  model id — reporting turns, degraded, attempts, and the effect counts (`DROP`/`USE`/`PAY_GOLD`
  counts, `COMPLETE_TASK` outcomes on `t_seed_herbs`, `gold` totals before/after), single-seed
  caveat stated. A provider 80-tick run may not complete `t_seed_herbs`; the deterministic
  integration tests are the mechanism evidence, the recorded numbers are observability.

## Where this gate starts (read from the tree 2026-12-21, `main` @ `b0fb8d5`)

- `InteractWith.verb` is `Literal["TAKE", "GIVE", "OPEN", "READ", "USE", "DESTROY"]`
  (`domain/actions.py:52-55`), but `SUPPORTED_INTERACT_VERBS = frozenset({"TAKE", "GIVE"})`
  (`orchestrator/validators.py:139-141`) — `USE`/`DROP`/`OPEN`/`READ`/`DESTROY` never reach a write.
- `TAKE` → `item_claim` → `T7_item_claim.cypher` (first-valid-claim CAS on `OWNS`, no co-location
  check); `GIVE` → `transfer_item` (`T10_transfer_item.cypher`) + `settle_debt`
  (`T11_settle_debt.cypher`); `ActionExecutor._ACTION_TYPE_BY_VERB` maps `TAKE/GIVE/DESTROY → TRADE`
  and `OPEN/READ/USE → OBSERVE` (`orchestrator/executor.py:28-35`).
- Items have no location: they carry `owner_key` + an `OWNS` edge only (`T7_item_claim.cypher`,
  `T10_transfer_item.cypher`); `ItemKind` is weapon/tool/food/key/treasure (`domain/enums.py:84-90`).
- `gold` is an Agent property (`domain/ontology.py:107`, seeded at `graph/seed.py:63,180`, rendered
  at `context_builder.py:368`) and **no template writes it after the seed**.
- `TaskSeed` already carries `location: str | None` (`domain/ontology.py:186`); no task carries an
  item requirement; in `world/demo_v1.json` `t_seed_herbs` has neither `location` nor an item, no
  herb item exists, and `edges` has no `KNOWS` from `marta` (only `kael→barris`).
- `COMPLETE_TASK SUCCESS` is guarded only by `requires_settled` → `T12_task_settled_guard.cypher`
  (debt predicate); template/guard maps at `graph/writer.py:36-87`; error codes at
  `domain/errors.py:54-91`.

## D48-T1. Effect actions in the output contract and mapping (E1–E4, E6)

Extend `SUPPORTED_INTERACT_VERBS` to `TAKE|GIVE|USE|DROP`; add `PayGold` to the `AgentAction` union
with `amount: int` (`1..1000`, bool rejected) and `target_agent_id: NonEmpty`; `OPEN`/`READ`/
`DESTROY` stay rejected `E_VERB_UNSUPPORTED`. Map `DROP → drop_item{item_key}`, `USE →
use_item{item_key}`, `PAY_GOLD → transfer_gold{to_key, amount}` in `to_validated_actions`; resolve
the preconditions above against the snapshot with the typed codes (`E_ITEM_NOT_OWNED`,
`E_NOT_CO_LOCATED`, `E_SELF_TARGET`, `E_REF_UNKNOWN_AGENT`, `E_GOLD_INSUFFICIENT`); map `PAY_GOLD` in
`ActionExecutor` (`TRADE`); update the S1 prompt / `S2_CONTRACT_HINT`-style contract hint truthfully
(new action + the two verbs; no promise of `OPEN`/`READ`/`DESTROY`); remove the missing-verb `"USE"`
coercion (`E_SCHEMA_MISSING_FIELD`, E11).

## D48-T2. Templates, writer wiring, replay idempotency (E2, E3, E4, E6, E9)

Four new static templates (`T18_drop_item`, `T19_use_item`, `T20_transfer_gold`,
`T21_delivery_guard`), `TEMPLATE_BY_KIND` / `_GUARD_BY_KIND` / writer `_params` entries, `T7`
co-location precondition for placed items, `T10`/`T11`/`T12` behaviour unchanged. Every new write
carries its version guard and a content-derived Event key (`e_<turn_id>:…`), so replay of the same
turn is a no-op and a stale version surfaces as `E_STALE_SNAPSHOT`. No inline Cypher.

## D48-T3. Delivery requirement and guard (E5)

`TaskSeed.deliver_item` + the `Task` node property; fixture-load validation for `deliver_item` /
`location`; `T21_delivery_guard` wired into the `COMPLETE_TASK SUCCESS` path with the T12 precedence
rule; typed `E_TASK_REQUIREMENT_UNMET`. A `SUCCESS` closure of a delivery task is allowed only when
the item sits at the task's location; FAILED/PARTIAL and tasks without `deliver_item` behave as
today.

## D48-T4. Scenario fix (E8)

`world/demo_v1.json`: `i_ziola`, `t_seed_herbs` (`location: "rynek"`, `deliver_item: "i_ziola"`),
`KNOWS marta → kael`. A regression test pins that every seeded `deliver_item`/`location` reference
exists in the fixture (the `t_seed_herbs` lesson).

## D48-T5. Evidence and regression (E10)

Mock summaries re-stamped at the implementation commit (`dirty=false`); a fresh recorded provider
pair with the numbers and caveat from E10; unit/contract/e2e suites, integration/concurrency on real
Neo4j, lint/format/`mypy --strict`, and `make audit` 0 fail.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** T1 output contract (`PAY_GOLD` shape,
`USE`/`DROP` verb set, hint truthfulness, `OPEN`/`READ`/`DESTROY` still `E_VERB_UNSUPPORTED`, E11:
missing `verb` → `E_SCHEMA_MISSING_FIELD`, no invented verb); **A2**
T1 mapping + all typed refusals (ownership, co-location, self, unknown agent, insufficient gold) with
snapshot-sourced preconditions; **A3** T2 `drop_item` (OWNS closed, `LOCATED_IN` created, version
guard, event, replay no-op) and `TAKE` co-location on placed items; **A4** T2 `use_item`
(preconditions, `last_used_tick`/`last_used_by`, Event only — no value/owner/location/fact/task
change); **A5** T2/T3 `transfer_gold` (both agent versions, graph re-check of co-location and
balance, trade Event, **no** debt/settlement write) + delivery guard (`E_TASK_REQUIREMENT_UNMET`,
stale-version precedence, T12 unchanged); **A6** T4 fixture (`i_ziola`, `t_seed_herbs`, `KNOWS
marta→kael`, reference-validation test) and real-Neo4j delivery flow (DROP at `rynek` → `SUCCESS`
closure commits; wrong location refuses); **A7** T5 provider pair + re-stamp with numbers and the
single-seed caveat; **A8** no regression (lint/format/mypy, unit/contract/e2e,
integration/concurrency, `make audit`); **A9** scope boundary (only
`src/socius_engine/{domain/{actions,errors,ontology,models?}.py,
orchestrator/{gatekeeper,validators,executor,turn,context_builder?}.py, graph/{writer,seed,repository?}.py,
graph/cypher/{read,write}/*.cypher}`, `world/demo_v1.json`,
`benchmarks/results` re-stamp, `benchmarks/results/external/ab-armB-d48*/summary.json`,
`tests/**`, `docs/engineering/AUDIT_ANSWERS.md`; no `automation/**`, `TASKS.md`, `BACKLOG.md`,
`README.md`, `docs/thesis/**`, DOCX edit); **A10** determinism (new templates' keys/ids content-derived
and replay-idempotent, no wall clock in replay state, `TickReport.deterministic_digest()` unchanged
for a no-effect tick, existing A/B traces untouched).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, the trace
excerpt and the commit; do not edit generated artefacts or weaken a check.

## Out of scope

**D49** movement realism (adjacency, travel time, arrival tick); **D51** `IMPROVISE`, `EventKind.ACTION`
and the declarative task-condition DSL; **D52** affordances + intent resolution; the full **D4**
economy/ledger/`TRANSFER`/balances and paying a `MA_DŁUG` fact with `gold`; resource production;
item quantity, durability or containers; `OPEN`/`READ`/`DESTROY`/`CLOSE`; new `EventKind` values;
D46 stimulus-loop wake for any new effect; narrator/S2 changes; the integration roadmap (D53–D60).
`T17` stays reserved for D51.

## Definition of done

A1–A10 hold; `DROP`/`USE`/`PAY_GOLD` are validated, atomic, version-guarded, replay-idempotent,
observable to co-located witnesses next tick, and refuse bad input with the typed codes; `t_seed_herbs`
is completable only after `i_ziola` is at `rynek`; `gold` moves only through `T20_transfer_gold` and
never settles debt; `make audit` 0 fail; the recorded pair and re-stamped mock summaries are
committed; the auditor's PASS is the only thing that closes D48.

---

## D48 acceptance and merge record (architect, Round 94)

**Auditor verdict.** `AUDIT_REPORT.md` Round 94 (`Gate: D48`), audited commit
`142f33246f54c05ef79df4b5e53d10854f85bb63`, branch tip
`e072d4881976d5987344b13f955d73e884bc81eb` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.

**What shipped.** Typed world effects (autonomy roadmap #5; promotes D3 bounded set, D18 option 3,
D4 slice; decisions E1–E10 + E11 amendment):
- **T1 output contract** — `SUPPORTED_INTERACT_VERBS = {"TAKE","GIVE","USE","DROP"}`
  (`validators.py:149`); `PayGold` added to `AgentAction` (`domain/actions.py:60-78,111-114`);
  `OPEN`/`READ`/`DESTROY` remain `E_VERB_UNSUPPORTED`; prompts/hints truthful; **E11** — the
  missing-`verb` `"USE"` coercion removed, missing/empty verb is repairable `E_SCHEMA_MISSING_FIELD`
  (`turn.py:684-692`).
- **T2 templates/writer** — `T18_drop_item` (closes `OWNS`, creates `LOCATED_IN` placement, PUBLIC
  `trade` Event), `T19_use_item` (`last_used_tick`/`last_used_by`, `observation` Event only),
  `T20_transfer_gold` (graph re-check of co-location and balance, version guards on both agents,
  `trade` Event, never touches `MA_DŁUG`), `T7_item_claim` co-location precondition for placed
  items; `T21_delivery_guard` read-only guard → `E_TASK_REQUIREMENT_UNMET` (T12 precedence rule).
- **T3 delivery requirement** — `TaskSeed.deliver_item` + `Task` prop, load-time fixture
  validation (`ontology.py:266-281`).
- **T4 fixture (D18 option 3)** — `world/demo_v1.json`: `i_ziola` (food, value 3, owner marta),
  `t_seed_herbs` (`location: rynek`, `deliver_item: i_ziola`), `KNOWS marta→kael`.
- **T5 evidence** — mock summaries re-stamped at `e43bca0` (`dirty=false`); recorded `--s2` pair base
  `b0fb8d5` vs treatment `e43bca0`, both 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`,
  `dirty=false`, `reset_verified=true`, transport failures 0:
  - base: 82 turns, 4 degraded, 128 attempts; treatment: 90 turns, **24 degraded**, 141 attempts.
  - treatment actions: `PAY_GOLD` **3**, `INTERACT_WITH` 3→12, `COMPLETE_TASK` 4→16, `SPEAK_TO` 48→38, `WAIT` 17→12.
  - treatment degraded: **`E_TASK_REQUIREMENT_UNMET` 10** (the new commit-time delivery guard, T12
    pattern — unrecoverable by repair), `E_SCHEMA_TYPE` 8, `E_STALE_SNAPSHOT` 5,
    `E_REF_UNKNOWN_NODE` 1; `E_GOLD_INSUFFICIENT` 2 errors (1 recovered, 1 degraded).
  - `t_seed_herbs` ended `in_progress` (no committed completion in the sample); S2 committed 0 in
    both arms. Single seed, single provider, one sample — observability only, stated as a caveat.
  - Architect note (post-D48, not a defect): whether `E_TASK_REQUIREMENT_UNMET` should stay
    commit-time (degraded, like T12) or become a repairable semantic rejection is a design question
    for D50/D51 promotion, not a reason to reopen D48.

**Checks (auditor round).** `make audit` 0 fail / 1 documented DOCX-mtime WARN / 8 info; ruff/format
clean (216 formatted); `mypy --strict` clean (50 files); unit/contract/e2e **979 passed**; unit
coverage **81.42 %** (floor 60); integration/concurrency **149 passed** on real Neo4j 5.26; prompt
consistency PASS.

**Auditor's non-blocking notes.** `validators.py:272` (`E_UNKNOWN_ACTION` repair hint) still lists
the pre-D48 six action types and omits `PAY_GOLD` (stale model-facing hint only); `validators.py:384-385`
carries a stale D41 comment ("only TAKE/GIVE have a write mapping") — both suitable for
cleanup-D48.

**Human approval.** `approvals.mjs merge-approve` record `M-mxxsdrmm-57ca`, `--by human`, note:
standing owner delegation 2026-12-20 (autonomy roadmap D44–D50 + each cleanup); D48 Round 94 PASS.
`merge-gate.sh --require-human-approval feature/d48-typed-world-effects` → `OK`.

**Merge record (no post-merge audit).** Merge commit `b61f5b09292ede82bd30b9208b98a870f4f9f45b`
(`--no-ff` of `feature/d48-typed-world-effects` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d48-typed-world-effects^{tree}
d99fa7e6ac2433e02edef80b67ab5c719a266278  (merge tree == branch tree)
d99fa7e6ac2433e02edef80b67ab5c719a266278
$ git diff --name-only 142f332..b61f5b0
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external | grep d48
benchmarks/results/external/ab-armB-d48-base/summary.json
benchmarks/results/external/ab-armB-d48/summary.json
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `b0048af..b61f5b0`.

**Post-merge.** `.worktrees/d48-typed-world-effects` removed; branch
`feature/d48-typed-world-effects` deleted; `.worktrees/chore-d48` (branch `chore/d48`) created;
**cleanup-D48 opened**.

---

## Gate history index

Full text (D47/cleanup-D47, D46/cleanup-D46, D45/cleanup-D45, D44/cleanup-D44, D43/cleanup-D43, D37/cleanup-D37, D39/cleanup-D39, D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D48 typed world effects (autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) | Round 94 | accepted; merged `b61f5b0` — `DROP`/`USE`/`PAY_GOLD`, item placement, `T21_delivery_guard`, E11 verb-default removal, `i_ziola` fixture; provider pair turns 82→90, degraded 4→24 (10 `E_TASK_REQUIREMENT_UNMET`, 8 `E_SCHEMA_TYPE`, 5 stale), `PAY_GOLD` 3, no committed completion of `t_seed_herbs` in sample | this file (pending housekeeping) |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

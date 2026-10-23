# Parked ideas — do not implement yet

**Status: PARKED. Not authorized for implementation.**

The active work contract is [`docs/next-gate.md`](next-gate.md), currently **X2** (S2 wiring, repair
fixes, 80-tick A/B). Nothing in this file is part of X2. Do not write code, migrations, prompts,
tests, thesis text or benchmark rows for these ideas until the auditor promotes an item into
`docs/next-gate.md` with explicit acceptance tests.

This is an idea register, not a work contract. An item being here means “we discussed it and chose
not to do it now” — not “rejected forever” and not “approved”.

Promotion rule: one item at a time, after X2 is accepted; add it to `docs/next-gate.md`, state the
gate, acceptance evidence, tests, scope boundaries and whether it changes the thesis claims.

---

## D1 — Day clock and daily plans (deterministic first)

**Idea:** derive a day/phase from the tick (`day = tick // ticks_per_day + 1`), render
`DZIEN n | faza=...` in the prompt, and generate 0–2 planned tasks per agent at the start of a day so
agents have goals instead of wandering. Plans should include free/social slots.

**Why parked:** it is a new domain concept and would contaminate the X2 repair A/B. It also needs a
decision on whether a day is a derived value or a stored node.

**Prerequisites:** X2 accepted; current tick/task/activation semantics stable.

**Sketch when promoted:** lazy per-agent-day generation, idempotent key
`daily:<day>:<agent>:<slot>`, deterministic RNG seeded by `(session_seed, day, agent)`, plans feed
activation (not only the prompt), deterministic fallback when no planner is available.

**Open questions:** `ticks_per_day`; phase boundaries; whether to store `day` on tasks or derive it;
how plans interact with existing `due_tick`; scale behaviour for 1 000 agents.

---

## D2 — Narrator-generated daily plans

**Idea:** let the System 2 narrator propose a `DayPlanProposal` (slots with kind/title/location/
target/window) instead of using fixed templates. The engine validates feasibility and commits via
the gatekeeper; one repair attempt, then a deterministic fallback.

**Why parked:** S2 is not wired yet (X2-T1); the current `System2Proposal` path commits only a
`reflect` event, and `TASK_CREATION` is not implemented. LLM plans also weaken bit-reproducibility.

**Prerequisites:** D1; X2-T1; a decision on plan persistence/replay.

**Sketch when promoted:** closed-world validation (IDs exist, slots inside the day, no overlaps,
supported action kinds, at least one free slot), idempotent plan keys, accepted plan stored as world
history, replay reads the stored plan rather than calling the narrator again.

**Out of scope even then:** arbitrary `TRUTH_FACT` writes, free-form task effects, payment tasks
before an economy exists.

---

## D3 — World agency: typed effects and consequences

**Idea:** make agents genuinely change the world: `GIVE`, `OPEN`/`CLOSE`, `READ`, `USE`, `DROP`,
`DESTROY`, resource production, ownership transfer, and reactions from affected agents. Every effect
is validated against the snapshot, applied atomically, and emits an event with cause → effect.

**Why parked:** today only `TAKE` has a graph write (`T7_item_claim`); `GIVE`/`OPEN`/`READ`/`USE`/
`DESTROY` raise `NotImplementedError` in `to_validated_actions()`. Adding effects is a larger domain
change than a prompt fix and would make the X2 A/B uninterpretable.

**Prerequisites:** X2 accepted; a decision on object state, ownership and co-location rules.

**Sketch when promoted:** typed pre/postconditions; co-location checks; consequence rules (owner
notices, trust/relationship delta, accusation task); observation feedback on the next tick; tests
for every effect and for replay from the event log.

---

## D4 — Economy and payment (`TRANSFER` / ledger)

**Idea:** balances, payments, debt settlement and `TRANSFER`, so the Kael–Barris debt can actually
close.

**Why parked:** the current thesis deliberately excludes economics (P1-6 option B); a ledger is a
new tamper-safety/replay domain, not a task-list feature.

**Prerequisites:** D3; an explicit thesis decision to add economics.

---

## D5 — Movement realism: adjacency, travel time, pathfinding

**Idea:** `EXIT`/`CONNECTED_TO` edges, travel duration, arrival ticks, and validation that a
destination is reachable from the current location. Today `MOVE_TO` teleports in one tick.

**Why parked:** it would change the meaning of `LOCATED_IN`, activation and every 80-tick trace; it
is independent of the repair A/B.

**Prerequisites:** X2 accepted; a decision on whether the graph or the 3D adapter owns pathing.

---

## D6 — Coordinates and 3D integration

**Idea:** map location IDs to 3D transforms in the game/adapter; optionally add a `target_position`
to movement. The core remains coordinate-free unless distance/line-of-sight reasoning is required.

**Why parked:** the engine currently models places as a semantic graph, not geometry; adding
coordinates without a reconciliation rule creates a second source of truth.

**Prerequisites:** D5; an actual 3D adapter contract.

---

## D7 — Conversation storage beyond `:Event`

**Idea:** choose between: (A) current `:Event {kind:"dialogue"}` only, (B) a `Conversation` node with
`REPLY_TO`, (C) a full `:Message` model, or (D) trace-only storage. Current events are slice-injected;
threads, failed outputs, rationale and private visibility are not stored as first-class conversation.

**Why parked:** P0-2 event injection just stabilized; changing the conversation model now would
invalidate the event-memory evidence and the A/B.

**Prerequisites:** X2 accepted; a concrete interactive/frontend requirement.

---

## D8 — Interactive frontend

**Idea:** `socius chat` (CLI), a FastAPI + WebSocket server, or an external adapter for a game client.

**Why parked:** it is new surface area and needs a stable conversation/memory model (D7); it would
also compete with the 80-tick A/B for time.

**Prerequisites:** D7; a decision on session ownership and write authority.

---

## D9 — Multi-frontend / multi-user

**Idea:** fan-out one writer to many viewers, isolated sessions per user, or a shared graph with
multiple humans. Needs rules for write contention, visibility and who owns an agent.

**Why parked:** all of D7/D8 must be settled first; shared-graph multi-user changes the SSoT model.

---

## D10 — Fine-tuning (3B / 27B / LoRA)

**Idea:** fine-tune a local 3B or 27B on `context → AgentDecision` traces, with constrained decoding,
deterministic identity normalisation and an 80-tick A/B against DeepSeek.

**Why parked:** there is no fine-tuning work package; the current priority is making the S1/S2
inference path correct. A 27B is the credible local candidate; a 3B is a cost experiment. Model
choice also changes hardware/TTFT claims.

**Prerequisites:** X2 accepted; a data-generation and evaluation plan; a GPU/hardware budget;
explicit thesis approval to change the inference claims.

---

## D11 — Stochastic policy and the determinism claim

**Idea:** accept nondeterministic LLM decisions and emergent worlds; keep deterministic
tick/commit/validation and replay from a recorded decision log. Replace “same seed → same run” with
“same event log → same run”.

**Why parked:** it is a thesis-level change, not a code tweak. It affects A/B methodology
(repetitions vs single runs), regression tests (invariants instead of exact snapshots) and the
claims in ch. 1/3/5.

**Prerequisites:** a decision from the project owner; X2 accepted; a replay/log design.

---

## D12 — Expanded narrator powers (`GLOBAL_EVENT`, task creation)

**Idea:** let S2 propose world events, task creation and relationship deltas, not only reflections.
Current `validated_actions_for()` writes only `reflect`.

**Why parked:** needs validation and authority rules; overlaps D2/D3. Do not turn the narrator into
an unrestricted truth writer.

**Prerequisites:** D2/D3; a policy for which proposal kinds may write which graph elements.

---

## D13 — 80-tick plan evaluation (A/B/C/D)

**Idea:** compare no plans vs deterministic plans vs narrator plans vs narrator plans + world
effects, using 80-tick runs and metrics for task completion, action diversity, consequence chains and
social-thread survival.

**Why parked:** depends on D1–D3 and a decision on stochastic evaluation (D11). It is not part of the
X2 A/B.

---

## Promotion checklist

When an item is promoted:

1. Add a gate to `docs/next-gate.md` with scope boundaries and acceptance tests.
2. State whether it changes the thesis claims; if yes, name the chapters.
3. Add tests that fail if the behaviour is removed.
4. Record evidence in `docs/audit-answer.md` with `file:line` + test + command/output.
5. Regenerate affected benchmark artefacts; `make audit` 0 fail.
6. Remove the item from this file or mark it **promoted — see `<gate>`**.
